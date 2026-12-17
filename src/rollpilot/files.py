"""Small, bounded local inputs. Recognition never opens a URL or a device."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from stat import S_ISREG

MAX_IMAGE = 8 * 1024 * 1024
MAX_METADATA = 1024 * 1024


def read_file(path: Path, *, limit: int = MAX_IMAGE) -> bytes:
    # Check before opening so an accidental FIFO doesn't wait for a writer.
    if not path.is_file():
        raise ValueError("A regular file is required.")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        stat = os.fstat(stream.fileno())
        if not S_ISREG(stat.st_mode) or stat.st_size > limit:
            raise ValueError("Not a regular file within the size limit.")
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("File grew beyond the size limit.")
    return data


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON object key.")
    return result


def read_json(path: Path) -> dict:
    doc = json.loads(read_file(path, limit=MAX_METADATA).decode("utf-8"),
                     object_pairs_hook=unique_object)
    if not isinstance(doc, dict):
        raise ValueError("Expected a JSON object.")
    return doc


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_new(path: Path, data: bytes) -> None:
    """Create only. Never clobber a screenshot, another report, or a symlink."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
