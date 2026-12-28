"""What the owner of this computer allowed a project to name: programs, addresses and places outside its folder.

A project's files can come from anybody. The answer is kept in the owner's own folder, and a program is remembered
with its real path and its content, so another program, or a changed one, is a new question.
"""
from hashlib import sha256
import os
from pathlib import Path
import stat
import sys

from hub_i18n import Told, msg

# In a program's folder: Git's own data, and what Python keeps there while it runs. A plugin can name one more folder of its own.
NOT_THE_PROGRAM = {'.git', '__pycache__'}
PROGRAM_FILES = 5000
NETWORK_DRIVE = 4  # GetDriveTypeW


class TrustError(Told, RuntimeError):
    """Nothing was allowed or started."""


def leads_away(info):
    """Whether this is a link, or a junction of Windows."""
    return stat.S_ISLNK(info.st_mode) or getattr(info, 'st_reparse_tag', 0) == getattr(stat, 'IO_REPARSE_TAG_MOUNT_POINT', None)


def is_link(path):
    """It is not followed to find out: it could lead to another computer."""
    try:
        return leads_away(os.lstat(path))
    except (OSError, ValueError):
        return False


def leads_through_link(path):
    """Looked at from the outermost folder in, so that nothing behind a link is asked for."""
    return any(map(is_link, (*reversed(path.parents), path)))


def is_file(path):
    """A file that is where it says. One behind a link is none, wherever the link leads."""
    return not leads_through_link(path) and path.is_file()


def walk(folder, skip=(), top=None):
    """Every file and link below a folder, and whether it is a link. What one leads to is not looked for.
    `skip` is left out everywhere, `top` only directly in `folder`."""
    waiting = [folder]
    while waiting:
        try:
            at = waiting.pop()
            with os.scandir(at) as entries:
                for entry in entries:
                    if entry.name in skip or at is folder and entry.name == top:
                        continue
                    info = entry.stat(follow_symlinks=False)
                    if leads_away(info):
                        yield Path(entry.path), True
                    elif stat.S_ISDIR(info.st_mode):
                        waiting.append(entry.path)
                    elif stat.S_ISREG(info.st_mode):
                        yield Path(entry.path), False
        except OSError:  # Not there, or gone while it was being read.
            continue


def files(folder):
    """Every file below a folder of the project that is where it says."""
    if not leads_through_link(folder):
        yield from (path for path, link in walk(folder) if not link)


def within(root, value):
    """Where a name leads inside `root`, or None when it leads out of it or through a link."""
    path = Path(os.path.normpath(root / value))
    if not path.is_relative_to(root) or sys.platform == 'win32' and any(':' in part for part in path.parts[1:]):
        return None
    at = root
    for part in path.relative_to(root).parts:
        at /= part
        if is_link(at):
            return None
    return path.resolve()


def network_drive(drive):
    if sys.platform != 'win32':
        return False
    import ctypes
    return ctypes.windll.kernel32.GetDriveTypeW(drive + '\\') == NETWORK_DRIVE


def on_this_pc(root, value):
    """Where a name leads on this computer, worked out without looking there. None for another computer's folder."""
    path = Path(os.path.normpath(root / value))
    if path.is_relative_to(root):
        return within(root, value)
    if not path.is_absolute() or sys.platform == 'win32' and (len(path.drive) != 2 or any(':' in part for part in path.parts[1:]) or network_drive(path.drive)):
        return None
    return path


def there_now(root, name, outside=False):
    """The file a name leads to at this moment, or None. A path that was found earlier is asked for here again each time
    before anything opens it: since then it, or a folder above it, can have become a link to somewhere else.
    `outside` is for what may lie elsewhere on this computer."""
    path = (on_this_pc if outside else within)(root, name)
    return path if path and is_file(path) else None


def seal(folder, keeps=None):
    """One mark for all files of a program's folder, so that any change to one shows. `keeps` is the folder it writes in while it runs."""
    marks = []
    for path, link in walk(folder, NOT_THE_PROGRAM, keeps):
        if link:
            raise TrustError(msg('program_folder_link', path=str(path)))  # What it leads to could change without this mark.
        marks.append(path.relative_to(folder).as_posix().encode('utf-8', 'surrogatepass') + b'\0' + content(path))
        if len(marks) > PROGRAM_FILES:
            raise TrustError(msg('program_folder_big', path=str(folder)))
    return sha256(b'\0'.join(sorted(marks))).hexdigest()


def content(path):
    return sha256(path.read_bytes().replace(b'\r\n', b'\n')).digest()


def mark(program, keeps=None):
    """What tells this program from any other. None when it is not there."""
    if leads_through_link(program):
        raise TrustError(msg('program_folder_link', path=str(program)))
    real = program.resolve()
    return {'path': str(real), 'seal': seal(real.parent, keeps)} if real.is_file() else None


def mark_file(path):
    """What tells a file from a changed one. None when it is not there."""
    return {'seal': content(path).hex()} if is_file(path) else None
