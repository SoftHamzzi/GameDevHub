/* Keeps no copy of anything, so an installed app can never show an old page. Its one job is to say what to do when
   the PC does not answer. The server fills in the words. */
const words = __WORDS__;
const WAIT = 12000;

const page = running => `<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>GameDevHub</title><style>
:root {color-scheme:light dark;background:light-dark(#f0f2f7,#0d0e12);color:light-dark(#24283a,#ededf3);font:16px/1.6 "Segoe UI",system-ui,sans-serif}
:root[data-theme=dark] {color-scheme:dark} :root[data-theme=light] {color-scheme:light}
:root[data-theme=christmas] {color-scheme:dark;background:#0a1913;color:#f6faf8}
body {min-height:100dvh;margin:0;display:grid;place-items:center;padding:24px;box-sizing:border-box}
main {max-width:420px} main:lang(ko) {word-break:keep-all} h1 {font-size:21px;margin:18px 0 8px} ol {padding-left:22px} li {margin:6px 0}
button {min-height:48px;padding:0 22px;border:0;border-radius:10px;background:#5059d5;color:#fff;font:inherit;font-weight:700} p {margin:0 0 14px}
</style></head><body><main><h1></h1><p></p><ol></ol><button type="button" onclick="location.reload()"></button></main><script>
const words = ${JSON.stringify(words).replaceAll('<', '\\u003c')};
let saved = null;
try {
  saved = localStorage.getItem('project-map-language');
  document.documentElement.dataset.theme = localStorage.getItem('project-map-theme') || '';
} catch {}
const language = [saved, ...navigator.languages.map(name => name.toLowerCase().split('-')[0])].find(name => Object.hasOwn(words, name)) || 'en';
const say = words[language], here = ['127.0.0.1', 'localhost'].includes(location.hostname);
document.documentElement.lang = language === 'zh' ? 'zh-Hans' : language;
document.querySelector('h1').textContent = here ? say.off_title : ${running} ? say.running_title : say.title;
document.querySelector('p').textContent = here ? say.off_text : ${running} ? say.running_text : say.text;
if (!here && !${running}) for (const step of [say.step_pc, say.step_hub, say.step_tailscale]) {
  document.querySelector('ol').append(Object.assign(document.createElement('li'), {textContent: step}));
}
document.querySelector('button').textContent = say.again;
const again = async () => { try { if (!document.hidden && (await fetch('/api/health', {cache: 'no-store'})).ok) location.reload(); } catch {} };
setInterval(again, 5000);
addEventListener('online', again);
document.addEventListener('visibilitychange', again);
</script></body></html>`;
const answer = running => new Response(page(running), { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } });

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', event => {
  if (event.request.mode !== 'navigate') return;
  const late = new Promise((_, reject) => { setTimeout(reject, WAIT); });
  // Tailscale itself answers 502 when the PC is on and the program is not.
  event.respondWith(Promise.race([fetch(event.request), late]).then(response => [502, 504].includes(response.status) ? answer(true) : response, () => answer(false)));
});
