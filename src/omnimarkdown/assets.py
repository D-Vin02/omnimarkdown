"""Asset extraction and deterministic naming."""

from __future__ import annotations

import hashlib
from pathlib import Path


class AssetManager:
    def __init__(self, directory: Path):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def write(self, data: bytes, suffix: str, stem: str = "image") -> Path:
        suffix = suffix.lower().lstrip(".") or "bin"
        digest = hashlib.sha256(data).hexdigest()[:12]
        path = self.directory / f"{stem}-{digest}.{suffix}"
        if not path.exists():
            path.write_bytes(data)
        return path

    def copy(self, source: Path, stem: str = "image") -> Path:
        data = source.read_bytes()
        return self.write(data, source.suffix, stem)
