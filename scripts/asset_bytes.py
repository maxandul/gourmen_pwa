"""Canonical bytes for the explicitly supported text-asset suffixes."""
from pathlib import Path

TEXT_SUFFIXES = frozenset({'.css', '.js', '.html', '.svg'})


def canonical_bytes(path: Path, data: bytes) -> bytes:
    """Normalize CRLF pairs only; preserve source files and all other bytes."""
    return data.replace(b'\r\n', b'\n') if path.suffix.lower() in TEXT_SUFFIXES else data
