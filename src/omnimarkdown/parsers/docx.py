"""Microsoft Word parser."""

from __future__ import annotations

from pathlib import Path

from docx import Document as WordDocument
from docx.document import Document as WordDocumentType
from docx.oxml.ns import qn
from docx.table import Table as WordTable
from docx.text.paragraph import Paragraph as WordParagraph
from docx.text.run import Run

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import Document, Heading, ImageBlock, ListBlock, Paragraph, Table
from omnimarkdown.parsers.base import ParseOptions


def _iter_blocks(parent: WordDocumentType):
    for child in parent.element.body.iterchildren():
        if child.tag.endswith("}p"):
            yield WordParagraph(child, parent)
        elif child.tag.endswith("}tbl"):
            yield WordTable(child, parent)


def _paragraph_segments(
    paragraph: WordParagraph,
    word: WordDocumentType,
    assets: AssetManager,
    image_number: int,
) -> tuple[list[str | ImageBlock], int]:
    """Return paragraph text and inline images in their XML document order."""
    segments: list[str | ImageBlock] = []
    text: list[str] = []

    def flush_text() -> None:
        combined = "".join(text).strip()
        if combined:
            segments.append(combined)
        text.clear()

    for run_element in paragraph._p.xpath(".//w:r"):
        run = Run(run_element, paragraph)
        blips = run_element.xpath(".//a:blip")
        if not blips:
            text.append(run.text)
            continue
        if run.text:
            text.append(run.text)
        flush_text()
        properties = run_element.xpath(".//wp:docPr")
        for blip in blips:
            relationship_id = blip.get(qn("r:embed"))
            if not relationship_id:
                continue
            part = word.part.related_parts[relationship_id]
            image_number += 1
            suffix = Path(part.partname).suffix or ".png"
            path = assets.write(part.blob, suffix, f"word-image-{image_number}")
            description = properties[0].get("descr") if properties else None
            name = properties[0].get("name") if properties else None
            segments.append(
                ImageBlock(path, alt=description or name or f"Word image {image_number}")
            )
    flush_text()
    return segments, image_number


class DocxParser:
    suffixes = frozenset({".docx"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        word = WordDocument(source)
        document = Document(title=word.core_properties.title or source.stem, source=source)
        pending_list: list[str] = []
        pending_ordered = False
        image_number = 0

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
            segments, image_number = _paragraph_segments(item, word, assets, image_number)
            text_segments = [segment for segment in segments if isinstance(segment, str)]
            text = " ".join(text_segments).strip()
            has_images = any(isinstance(segment, ImageBlock) for segment in segments)
            style = item.style.name if item.style else ""
            if style.startswith("List") and text and not has_images:
                ordered = "Number" in style
                if pending_list and ordered != pending_ordered:
                    flush_list()
                pending_ordered = ordered
                pending_list.append(text)
                continue
            flush_list()
            if not segments:
                continue
            if style.startswith("Heading"):
                try:
                    level = int(style.rsplit(" ", 1)[-1])
                except ValueError:
                    level = 2
                for segment in segments:
                    if isinstance(segment, str):
                        document.add(Heading(segment, level))
                    else:
                        document.add(segment)
            elif style == "Title":
                if text:
                    document.title = text
                for segment in segments:
                    if isinstance(segment, str):
                        document.add(Heading(segment, 1))
                    else:
                        document.add(segment)
            else:
                for segment in segments:
                    if isinstance(segment, str):
                        document.add(Paragraph(segment))
                    else:
                        document.add(segment)
        flush_list()
        return document
