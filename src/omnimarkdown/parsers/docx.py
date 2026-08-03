"""Microsoft Word parser."""

from __future__ import annotations

from pathlib import Path

from docx import Document as WordDocument
from docx.document import Document as WordDocumentType
from docx.table import Table as WordTable
from docx.text.paragraph import Paragraph as WordParagraph

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import Document, Heading, ImageBlock, ListBlock, Paragraph, Table
from omnimarkdown.parsers.base import ParseOptions


def _iter_blocks(parent: WordDocumentType):
    for child in parent.element.body.iterchildren():
        if child.tag.endswith("}p"):
            yield WordParagraph(child, parent)
        elif child.tag.endswith("}tbl"):
            yield WordTable(child, parent)


class DocxParser:
    suffixes = frozenset({".docx"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        word = WordDocument(source)
        document = Document(title=word.core_properties.title or source.stem, source=source)
        pending_list: list[str] = []
        pending_ordered = False

        def flush_list() -> None:
            nonlocal pending_list
            if pending_list:
                document.add(ListBlock(pending_list, ordered=pending_ordered))
                pending_list = []

        for item in _iter_blocks(word):
            if isinstance(item, WordTable):
                flush_list()
                document.add(
                    Table([[cell.text.strip() for cell in row.cells] for row in item.rows])
                )
                continue
            text = item.text.strip()
            style = item.style.name if item.style else ""
            if style.startswith("List") and text:
                ordered = "Number" in style
                if pending_list and ordered != pending_ordered:
                    flush_list()
                pending_ordered = ordered
                pending_list.append(text)
                continue
            flush_list()
            if text:
                if style.startswith("Heading"):
                    try:
                        level = int(style.rsplit(" ", 1)[-1])
                    except ValueError:
                        level = 2
                    document.add(Heading(text, level))
                elif style == "Title":
                    document.title = text
                    document.add(Heading(text, 1))
                else:
                    document.add(Paragraph(text))
        flush_list()

        for index, shape in enumerate(word.inline_shapes, start=1):
            blip = shape._inline.graphic.graphicData.pic.blipFill.blip
            part = word.part.related_parts[blip.embed]
            suffix = Path(part.partname).suffix or ".png"
            path = assets.write(part.blob, suffix, f"word-image-{index}")
            document.add(ImageBlock(path, alt=f"Word image {index}"))
        return document
