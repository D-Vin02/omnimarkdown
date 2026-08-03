"""Microsoft PowerPoint parser."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import (
    Document,
    Heading,
    ImageBlock,
    ListBlock,
    PageBreak,
    Paragraph,
    Table,
)
from omnimarkdown.parsers.base import ParseOptions


class PptxParser:
    suffixes = frozenset({".pptx"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        deck = Presentation(source)
        document = Document(title=deck.core_properties.title or source.stem, source=source)
        for slide_number, slide in enumerate(deck.slides, start=1):
            title_shape = slide.shapes.title
            title = title_shape.text.strip() if title_shape and title_shape.has_text_frame else ""
            document.add(Heading(title or f"Slide {slide_number}", 2))
            shapes = sorted(slide.shapes, key=lambda shape: (shape.top, shape.left))
            for index, shape in enumerate(shapes, start=1):
                if shape is title_shape:
                    continue
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    image = shape.image
                    path = assets.write(
                        image.blob, image.ext, f"slide-{slide_number}-image-{index}"
                    )
                    document.add(ImageBlock(path, alt=shape.name or f"Slide {slide_number} image"))
                elif shape.has_table:
                    rows = [[cell.text.strip() for cell in row.cells] for row in shape.table.rows]
                    document.add(Table(rows))
                elif shape.has_text_frame:
                    paragraphs = [
                        p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip()
                    ]
                    if not paragraphs:
                        continue
                    if len(paragraphs) > 1 and any(
                        p.level > 0 for p in shape.text_frame.paragraphs
                    ):
                        document.add(ListBlock(paragraphs))
                    else:
                        document.add(Paragraph("\n".join(paragraphs)))
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    document.add(Heading("Speaker notes", 3))
                    document.add(Paragraph(notes))
            if options.page_breaks and slide_number < len(deck.slides):
                document.add(PageBreak(f"end of slide {slide_number}"))
        return document
