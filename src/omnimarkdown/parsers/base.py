"""Parser protocol and options."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import Document


@dataclass(slots=True)
class ParseOptions:
    ocr: bool = True
    ocr_language: str = "eng"
    page_breaks: bool = True


class Parser(Protocol):
    suffixes: frozenset[str]

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document: ...
