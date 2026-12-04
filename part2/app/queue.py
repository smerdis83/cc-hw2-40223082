"""Queue stored as one name per line.

The HTTP server must call these functions. Tests call them directly,
with a temporary directory, and do not start Docker.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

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
    """Unprotected read-modify-write used for the concurrency comparison."""
    name = clean_name(name)
    path = Path(path)
    names = _read(path)
    time.sleep(0.03)
    names.append(name)
    _store(path, names)
    return len(names)


def take(path: str | Path) -> str:
    """Unprotected dequeue used for the concurrency comparison."""
    path = Path(path)
    names = _read(path)
    if not names:
        raise LookupError("empty")
    name = names.pop(0)
    _store(path, names)
    return name
