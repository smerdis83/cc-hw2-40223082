"""Queue stored as one name per line.

The HTTP server must call these functions. Tests call them directly,
with a temporary directory, and do not start Docker.
"""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

if os.name == "nt":
    import msvcrt
else:
    import fcntl


def clean_name(name: str) -> str:
    if not isinstance(name, str) or name.splitlines() != [name]:
        raise ValueError("invalid name")
    stripped = name.strip()
    if not 1 <= len(stripped) <= 40:
        raise ValueError("invalid name")
    try:
        stripped.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("invalid name") from error
    return stripped


def _lock(file) -> None:
    if os.name == "nt":
        msvcrt.locking(file.fileno(), msvcrt.LK_LOCK, 1)
    else:
        fcntl.flock(file, fcntl.LOCK_EX)


def _read(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []


def _store(path: Path, names: list[str]) -> None:
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    ) as file:
        temporary = Path(file.name)
        try:
            file.writelines(name + "\n" for name in names)
            file.close()
            os.replace(temporary, path)
        finally:
            file.close()
            temporary.unlink(missing_ok=True)


def join(path: str | Path, name: str) -> int:
    """Append one person and return the ticket number.

    The ticket number is how many names are in the file after this join.
    Strip spaces around the name before storing it.
    Raise ValueError, and do not create or change the file, when the
    stripped name is empty, longer than 40 characters, or the original
    name contains a newline.
    """
    name = clean_name(name)
    path = Path(path)
    with path.with_suffix(".lock").open("a+b") as lock:
        _lock(lock)
        names = _read(path)
        names.append(name)
        _store(path, names)
        return len(names)


def take(path: str | Path) -> str:
    """Remove and return the first name.

    Raise LookupError when the file is missing or has no names.
    """
    path = Path(path)
    if not path.parent.is_dir():
        raise LookupError("empty")
    with path.with_suffix(".lock").open("a+b") as lock:
        _lock(lock)
        names = _read(path)
        if not names:
            raise LookupError("empty")
        name = names.pop(0)
        _store(path, names)
        return name
