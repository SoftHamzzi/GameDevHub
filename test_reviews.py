"""The pages' pictures and short names: review cards, document covers, the schedule and what a piece of work is called."""
from datetime import date
import json
import shutil
import struct
import subprocess
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
import wave

from project import load_project
import reviews
import server
from server import MapServer
from snapshot import fact_lines, find_picture, schedule_state, subject, work_name
from test_dashboard import ServerCase, serving

PNG = b'\x89PNG\r\n\x1a\n'
# An asset hub that lets no other device in.
SHUT = {'asset-hub': (server.running_asset_hub, server.asset_hub_state, lambda *_: {'address': None})}


def nothing(*, running=False):
    return {'inboxes': [{'id': name, 'running': running, 'items': []} for name in ('questions', 'asset-hub')]}


def words_js(call, *values):
    """What the page's own words.js answers."""
    script = f'const words = await import(process.argv[1]); console.log(JSON.stringify(JSON.parse(process.argv[2]).map({call})));'
    done = subprocess.run(['node', '--input-type=module', '-e', script, (server.STATIC / 'words.js').as_uri(), json.dumps(values)],
                          capture_output=True, text=True, encoding='utf-8', timeout=20)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


class PictureCase(ServerCase):
    def picture(self, name, data=PNG):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def item(self, asset='Art/Bot', state='waiting', **values):
        return dict(asset_id=asset, name=asset.rsplit('/', 1)[-1], inbox_state=state, **{'request_files': [], **values})

    def question(self, name, title, state='waiting', group=None, *, deliverable=False, draft=False, **values):
        """A question as the asset hub lists it. `group` is (id, title, index, count) for one asked with others."""
        asked = dict(id=name, category='Shop', multiple=False, cases=[], asker='Shop lead', requester_id='21', withdrawn_at=None, withdrawn_reason=None,
                     group=group and dict(zip(('id', 'title', 'index', 'count'), group)))
        return dict(self.item(f'question:{name}', state, question=asked, has_draft=draft, round_state={'deliverable': deliverable},
                              choice={'question': title, 'options': [{'key': key, 'label': key} for key in 'ABC']}, **values), name=title)


class ReviewTests(PictureCase):
    def cards(self, *items):
        return reviews.cards(self.folder, 'http://127.0.0.1:1', items)

    def test_a_card_shows_what_the_request_named_and_nothing_outside_the_project(self):
        first, second = self.picture('Art/bot_a.png'), self.picture('Art/bot_b.png')
        (self.home / 'secret.png').write_bytes(PNG)
        names = ['Art/bot_a.png', '../secret.png', 'Art/bot_b.png', 'Art/gone.png', str(self.home / 'secret.png')]
        [card], files = self.cards(self.item(request_files=[{'path': name} for name in names], preview_file='../secret.png',
                                             choice={'question': 'Which colour?'}, request_summary='Two takes.'))
        self.assertEqual([files[name] for name in card['pictures']], [first, second])
        self.assertEqual((card['id'], card['question'], card['summary']), ('Art/Bot', 'Which colour?', 'Two takes.'))

    def test_a_sound_is_drawn_as_its_loudness(self):
        path = self.folder / 'horn.wav'
        with wave.open(str(path), 'wb') as sound:
            sound.setnchannels(1), sound.setsampwidth(2), sound.setframerate(8000)
            sound.writeframes(b''.join(struct.pack('<h', 20000 if index >= 4000 else 0) for index in range(8000)))
        [card], files = self.cards(self.item(request_files=[{'path': 'horn.wav'}]))
        self.assertEqual((card['kind'], card['sounds'], card['pictures'], files), ('sound', 1, [], {}))
        [bars] = card['waves']
        self.assertEqual((max(bars[:len(bars) // 2]), min(bars[len(bars) // 2:])), (0, 100))
        self.put('broken.wav', 'not a sound')
        self.assertEqual([list(bars) for bars in self.cards(self.item(request_files=[{'path': 'broken.wav'}]))[0][0]['waves']], [[]])

    def test_only_waiting_reviews_come_through_and_only_their_pictures_are_served(self):
        self.put('hub_config.json', {})
        picture = self.picture('Art/bot.png', PNG + b'bot')
        queue = {'items': [self.item(request_files=[{'path': 'Art/bot.png'}]), self.item('Art/Old', 'answered')]}
        project = self.trusted()
        self.settings.add(self.folder)
        look = lambda running: self.request(running, 'POST', f'/api/look?project={project.key}', {'at': 'reviews'})
        with self.hub(self.folder / 'hub_config.json', queue=queue), serving(MapServer(0, self.settings)) as running:
            get = lambda route, headers={}, **values: self.request(running, 'GET', f'{route}?{urlencode({"project": project.key, **values})}', **headers)
            status, view = look(running)
            questions, assets = view['inboxes']
            self.assertEqual((status, assets['running'], [card['id'] for card in assets['items']], questions), (200, True, ['Art/Bot'], nothing(running=True)['inboxes'][0]))
            self.assertEqual(get('/api/reviews/picture', file=assets['items'][0]['pictures'][0]), (200, picture.read_bytes()))
            self.assertEqual(get('/api/reviews/picture', file='Art/bot.png')[0], 404)
            # A phone that the hub does not let in does not see the hub's reviews here either.
            with patch.dict(server.HUBS, SHUT):
                self.assertEqual(running.review_view(project, True), nothing())
        with serving(MapServer(0, self.settings)) as running, patch.object(server, 'ASSET_PORTS', []):
            self.assertEqual(look(running), (200, server.NO_REVIEWS))

    def test_an_older_hub_is_asked_by_its_first_address(self):
        with self.hub(inbox={'items': [self.item()]}) as url:
            self.assertEqual([item['asset_id'] for item in reviews.listed(url, server.fetch)], ['Art/Bot'])

    def view(self, queue, **hub):
        """What the first page is told, on this PC and on a phone that the asset hub does not let in."""
        self.put('hub_config.json', {})
        project = self.trusted()
        self.settings.add(self.folder)
        with self.hub(self.folder / 'hub_config.json', queue=queue and {'items': queue}, **hub), serving(MapServer(0, self.settings)) as running:
            status, here = self.request(running, 'POST', f'/api/look?project={project.key}', {'at': 'reviews'})
            self.assertEqual(status, 200)
            with patch.dict(server.HUBS, SHUT):
                return here, running.review_view(project, True)

    def test_questions_and_pictures_have_a_section_each_and_questions_asked_together_count_as_one(self):
        self.picture('Art/bot.png')
        rules = ('g1', 'Lobby odds and ends', 0, 3)
        queue = [self.question('door', 'Which door opens first?', group=(*rules[:2], 2, 3), draft=True),
                 self.item(request_files=[{'path': 'Art/bot.png'}]),
                 self.question('cart', 'Can a broken cart be repaired?', draft=True),
                 self.question('lamp', 'Does the lamp flicker?', group=(*rules[:2], 1, 3)),
                 self.question('sign', 'Where does the sign hang?', 'reviewed', group=(*rules[:2], 3, 3), deliverable=True),
                 self.question('horn', 'Should boats answer?', 'withdrawn', draft=True)]
        here, phone = self.view(queue)
        questions, assets = here['inboxes']
        self.assertEqual([(part['id'], part['running'], part.get('unsent')) for part in here['inboxes']],
                         [('questions', True, {'count': 1, 'id': 'question:sign'}), ('asset-hub', True, None)])
        (group, cart, horn), [picture] = questions['items'], assets['items']
        self.assertEqual(group, dict(id='question:lamp', kind='question', category='Shop', title='Lobby odds and ends',
                                     group={'count': 3, 'left': 2}, draft=True, withdrawn=False))
        self.assertEqual((picture['id'], len(picture['pictures']), picture['draft']), ('Art/Bot', 1, False))
        self.assertEqual(cart, dict(id='question:cart', kind='question', category='Shop', title='Can a broken cart be repaired?',
                                    options=3, draft=True, withdrawn=False))
        self.assertEqual((horn['id'], horn['withdrawn'], horn['draft']), ('question:horn', True, True))
        self.assertEqual(phone, nothing())

    def test_another_hub_is_one_more_entry(self):
        other = reviews.Inbox('sounds', {'id': 'asset_hub'}, 'wave', 'asset-hub', lambda item: item['asset_id'].startswith('Sound/'))
        with patch.object(reviews, 'INBOXES', (*reviews.INBOXES, other)):
            here, _ = self.view([self.item('Sound/Horn')])
        self.assertEqual([(part['id'], len(part['items'])) for part in here['inboxes']], [('questions', 0), ('asset-hub', 1), ('sounds', 1)])

    def test_a_group_without_a_title_is_called_by_its_first_question(self):
        files = {}
        [card], files = self.cards(self.question('door', 'Which door?', group=('g', '', 2, 2)), self.question('lamp', 'Which lamp?', group=('g', '', 1, 2)))
        self.assertEqual((card['title'], card['id'], files), ('Which lamp?', 'question:lamp', {}))

    def test_an_answer_is_reported_only_when_it_was_not_delivered(self):
        answered = lambda name, deliverable, group=None: self.question(name, name, 'reviewed', group, deliverable=deliverable)
        sent = [answered('sent', False), self.question('open', 'Open?')]
        self.assertIsNone(reviews.unsent(sent))
        # Saved, while the rest of its group still waits.
        held = [answered('first', True, ('g', 'Two', 1, 2)), self.question('second', 'Second?', group=('g', 'Two', 2, 2))]
        self.assertEqual(reviews.unsent(held), {'count': 1, 'id': 'question:first'})
        complete = [answered('first', True, ('g', 'Two', 1, 2)), answered('second', True, ('g', 'Two', 2, 2))]
        self.assertEqual(reviews.unsent(complete), {'count': 2, 'id': 'question:first'})
        picture = dict(self.item(state='reviewed'), round_state={'deliverable': True})
        here, phone = self.view([picture, *held, *sent])
        questions, assets = here['inboxes']
        self.assertEqual((questions['unsent']['id'], assets['unsent'], assets['items']), ('question:first', {'count': 1, 'id': 'Art/Bot'}, []))
        self.assertEqual(phone, nothing())

    def test_the_list_of_an_older_hub_shows_as_before(self):
        self.picture('Art/bot.png')
        # It has no `question` or `has_draft`, and its first list also holds what was answered long ago.
        inbox = [self.item(request_files=[{'path': 'Art/bot.png'}], choice={'question': 'Which colour?'}, request_summary='Two takes.'),
                 self.item('Art/Old', 'reviewed')]
        here, _ = self.view(None, inbox={'items': inbox})
        questions, assets = here['inboxes']
        self.assertEqual((questions, 'unsent' in assets), (nothing(running=True)['inboxes'][0], False))
        [card] = assets['items']
        self.assertEqual((card['id'], card['name'], card['question'], card['summary'], len(card['pictures']), card['draft']),
                         ('Art/Bot', 'Bot', 'Which colour?', 'Two takes.', 1, False))


class DocumentPictureTests(PictureCase):
    def test_a_document_has_the_first_picture_that_is_there_as_its_cover(self):
        self.picture('DOCS/art/lamp.png')
        self.put('DOCS/plan/F1_Lamp.md', '# F1 Lamp\n\n[gone](../art/gone.png)\n\n![lamp](../art/lamp.png)\n')
        self.put('DOCS/plan/F2_Boat.md', '# F2 Boat\n\nNo picture yet.\n')
        lamp, boat = self.read()['design_plan']['plans']
        self.assertEqual((lamp['cover']['name'], boat['cover']), ('../art/lamp.png', None))

    def test_only_the_pictures_a_document_names_are_served(self):
        lamp = self.picture('DOCS/art/lamp.png', PNG + b'lamp')
        self.picture('DOCS/art/other.png')
        self.picture('.hidden/key.png')
        (self.home / 'secret.png').write_bytes(PNG)
        names = ['../art/lamp.png', '../../../secret.png', '../../.hidden/key.png']
        self.put('DOCS/plan/F1_Lamp.md', '# F1 Lamp\n\n' + '\n'.join(f'![x]({name})' for name in names))
        project = load_project(self.folder)
        self.settings.add(self.folder)
        with serving(MapServer(0, self.settings)) as running:
            get = lambda name, path='DOCS/plan/F1_Lamp.md': self.request(running, 'GET', '/api/doc/picture?' + urlencode({'project': project.key, 'path': path, 'name': name}))
            self.assertEqual(get('../art/lamp.png'), (200, lamp.read_bytes()))
            for name in (*names[1:], '../art/other.png', 'F1_Lamp.md', 'C:/Windows/win.ini'):
                self.assertEqual(get(name)[0], 404, name)
            self.assertNotEqual(get('../art/lamp.png', '../secret.md')[0], 200)
            self.assertEqual(list(self.request(running, 'GET', f'/api/doc?project={project.key}&path=DOCS/plan/F1_Lamp.md')[1]['pictures']), names[:1])

    def test_a_picture_may_be_written_from_the_project_or_from_the_document(self):
        lamp = self.picture('DOCS/art/lamp.png')
        project = load_project(self.folder)
        for name in ('../art/lamp.png', 'DOCS/art/lamp.png', 'art/lamp.png', '../art/%6camp.png'):
            self.assertEqual(find_picture(project, 'DOCS/plan/F1_Lamp.md', name), lamp, name)

    def test_status_lines_are_told_apart_from_the_text(self):
        self.assertEqual(fact_lines('# F1 Lamp\n\nStatus: Done\nTier: full\n\nThe lamp glows.\nIt stays warm: always.\n'), ['Status: Done', 'Tier: full'])

    def test_a_subject_comes_from_the_name_before_its_explanation(self):
        self.assertEqual(subject('Boats: sounds of the rain'), subject('Boats'))
        self.assertNotEqual(subject('Boats'), subject('Sounds'))
        self.assertEqual(subject('Zzz'), '')


class ScheduleTests(unittest.TestCase):
    def when(self, today, *periods):
        rows = [{'period': period} for period in periods]
        schedule_state(rows, today)
        return [row.get('when') for row in rows]

    def test_a_plan_that_crosses_the_new_year_knows_what_is_now(self):
        periods = ('12/1 ~ 12/20', '12/21 ~ 1/15', '1/16 ~ 2/28')
        self.assertEqual(self.when(date(2026, 12, 27), *periods), ['past', 'now', 'later'])
        self.assertEqual(self.when(date(2027, 1, 10), *periods), ['past', 'now', 'later'])
        self.assertEqual(self.when(date(2027, 3, 5), *periods), ['past'] * 3)

    def test_written_years_and_rows_without_a_date(self):
        self.assertEqual(self.when(date(2027, 1, 10), '2026-12-01 ~ 2026-12-20', 'some day', '2027-01-05'), ['past', '', 'past'])
        self.assertEqual(self.when(date(2027, 1, 10), 'soon', 'later'), [None, None])


class NameTests(unittest.TestCase):
    def test_work_is_named_by_what_its_plan_says(self):
        for text, name in (('Lamps light in the order the player passes them. The rest waits.', 'Lamps light in the order the player passes them'),
                           ('Boat horns: they answer the lantern (F2)', 'Boat horns'), ('Ramming R7~R12, damage R13~R16', 'Ramming, damage'), ('R1~R6', '')):
            self.assertEqual(work_name(text), name)

    @unittest.skipUnless(shutil.which('node'), 'needs Node')
    def test_a_long_title_is_shortened_to_its_name(self):
        docs = [{'id': 'F1', 'title': 'F1 Lantern glow (draft): a calmer light'}, {'id': 'M2', 'title': 'Boats'}, {'id': 'F3', 'title': 'F3'}]
        self.assertEqual(words_js('words.docName', *docs), ['Lantern glow', 'Boats', 'F3'])
        self.assertEqual(words_js('words.docTail', *docs), ['a calmer light', '', ''])

    @unittest.skipUnless(shutil.which('node'), 'needs Node')
    def test_a_status_line_leaves_its_paths_and_date_for_later(self):
        [entry] = words_js('words.entryParts', 'Boat names: over the water or not? → design/02_Boats.md (2026-12-20)')
        self.assertEqual(entry, {'text': 'Boat names: over the water or not?', 'name': 'Boat names', 'day': '12/20'})

    @unittest.skipUnless(shutil.which('node'), 'needs Node')
    def test_a_stretch_that_only_gives_a_number_borrows_its_goals_name(self):
        self.assertEqual(words_js("title => words.stretchName(title, new Map([['M2', 'Night harbour']]))", 'M2', 'M2 Night harbour, sound', 'Playtests. And fixes', 'M9'),
                         ['Night harbour', 'Night harbour', 'Playtests', 'M9'])

    @unittest.skipUnless(shutil.which('node'), 'needs Node')
    def test_a_review_is_called_by_its_question_first(self):
        self.assertEqual(words_js('words.reviewName', {'question': 'Which colour? (pick one)', 'summary': 'Two takes.', 'name': 'Bot'},
                                  {'question': '', 'summary': 'The bracket is ready. Please look.', 'name': 'Lantern'}, {'question': '', 'summary': '', 'name': 'Crate'}),
                         ['Which colour?', 'The bracket is ready.', 'Crate'])


if __name__ == '__main__':
    unittest.main()
