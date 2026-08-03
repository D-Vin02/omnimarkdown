"""Format-neutral document model used by all parsers and renderers."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TypeAlias


@dataclass(slots=True)
class Heading:
    text: str
    level: int = 1


@dataclass(slots=True)
class Paragraph:
    text: str


@dataclass(slots=True)
class ListBlock:
    items: list[str]
    ordered: bool = False


@dataclass(slots=True)
class Table:
    rows: list[list[str]]
    has_header: bool = True


@dataclass(slots=True)
class ImageBlock:
    path: Path
    alt: str = ""
    caption: str | None = None


@dataclass(slots=True)
class PageBreak:
    label: str | None = None


@dataclass(slots=True)
class WarningBlock:
    message: str


Block: TypeAlias = Heading | Paragraph | ListBlock | Table | ImageBlock | PageBreak | WarningBlock


@dataclass(slots=True)
class Document:
    title: str | None = None
    source: Path | None = None
    blocks: list[Block] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def add(self, block: Block) -> None:
        self.blocks.append(block)
