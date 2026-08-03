"""PDF parser with layout-aware heading detection and image extraction."""

from __future__ import annotations

import io
from pathlib import Path
from statistics import median

import fitz
from PIL import Image

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import (
    Block,
    Document,
    Heading,
    ImageBlock,
    PageBreak,
    Paragraph,
    Table,
    WarningBlock,
)
from omnimarkdown.parsers.base import ParseOptions
from omnimarkdown.parsers.image import extract_ocr_text


def _overlaps_table(
    block_box: tuple[float, float, float, float],
    table_boxes: list[tuple[float, float, float, float]],
    threshold: float = 0.5,
) -> bool:
    """Return whether a text block substantially overlaps a detected table."""
    left, top, right, bottom = block_box
    block_area = max(0.0, right - left) * max(0.0, bottom - top)
    if not block_area:
        return False
    for table_left, table_top, table_right, table_bottom in table_boxes:
        overlap_width = max(0.0, min(right, table_right) - max(left, table_left))
        overlap_height = max(0.0, min(bottom, table_bottom) - max(top, table_top))
        if (overlap_width * overlap_height) / block_area >= threshold:
            return True
    return False


class PdfParser:
    suffixes = frozenset({".pdf"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        pdf = fitz.open(source)
        try:
            document = Document(title=pdf.metadata.get("title") or source.stem, source=source)
            for page_number, page in enumerate(pdf, start=1):
                data = page.get_text("dict", sort=True)
                spans = [
                    span
                    for block in data.get("blocks", [])
                    if block.get("type") == 0
                    for line in block.get("lines", [])
                    for span in line.get("spans", [])
                    if span.get("text", "").strip()
                ]
                body_size = median([span.get("size", 11) for span in spans]) if spans else 11
                page_items: list[tuple[float, float, int, Block]] = []
                table_boxes: list[tuple[float, float, float, float]] = []
                try:
                    finder = page.find_tables()
                    for found in finder.tables:
                        rows = [[str(cell or "") for cell in row] for row in found.extract()]
                        if not rows:
                            continue
                        box = tuple(float(value) for value in found.bbox)
                        table_boxes.append(box)
                        page_items.append((box[1], box[0], 1, Table(rows)))
                except (AttributeError, ValueError):
                    pass

                for block in data.get("blocks", []):
                    if block.get("type") != 0:
                        continue
                    box = tuple(float(value) for value in block.get("bbox", (0, 0, 0, 0)))
                    if _overlaps_table(box, table_boxes):
                        continue
                    lines = []
                    sizes = []
                    for line in block.get("lines", []):
                        text = "".join(
                            span.get("text", "") for span in line.get("spans", [])
                        ).strip()
                        if text:
                            lines.append(text)
                            sizes.extend(
                                span.get("size", body_size) for span in line.get("spans", [])
                            )
                    text = "\n".join(lines).strip()
                    if not text:
                        continue
                    largest = max(sizes, default=body_size)
                    if len(text) <= 160 and largest >= body_size * 1.45:
                        ratio = largest / max(body_size, 1)
                        level = 1 if ratio >= 2 else 2 if ratio >= 1.7 else 3
                        parsed_block = Heading(text.replace("\n", " "), level)
                    else:
                        parsed_block = Paragraph(text)
                    page_items.append((box[1], box[0], 0, parsed_block))

                for image_number, image in enumerate(page.get_images(full=True), start=1):
                    try:
                        extracted = pdf.extract_image(image[0])
                        path = assets.write(
                            extracted["image"],
                            extracted.get("ext", "png"),
                            f"page-{page_number}-image-{image_number}",
                        )
                        rectangles = page.get_image_rects(image)
                        top = rectangles[0].y0 if rectangles else float("inf")
                        left = rectangles[0].x0 if rectangles else float("inf")
                        page_items.append(
                            (
                                top,
                                left,
                                2,
                                ImageBlock(path, alt=f"Page {page_number} image {image_number}"),
                            )
                        )
                    except (ValueError, RuntimeError) as exc:
                        document.warnings.append(
                            f"Could not extract an image on page {page_number}: {exc}"
                        )

                for _, _, _, parsed_block in sorted(page_items, key=lambda item: item[:3]):
                    document.add(parsed_block)

                if not spans:
                    if options.ocr:
                        try:
                            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                            with Image.open(io.BytesIO(pixmap.tobytes("png"))) as rendered:
                                text = extract_ocr_text(rendered, options.ocr_language)
                            if text:
                                document.add(Paragraph(text))
                            else:
                                message = f"OCR found no text on page {page_number}."
                                document.add(WarningBlock(message))
                                document.warnings.append(message)
                        except Exception as exc:
                            message = f"OCR failed on page {page_number}: {exc}"
                            document.add(WarningBlock(message))
                            document.warnings.append(message)
                    else:
                        message = f"Page {page_number} has no extractable text; OCR was disabled."
                        document.add(WarningBlock(message))
                        document.warnings.append(message)
                if options.page_breaks and page_number < len(pdf):
                    document.add(PageBreak(f"end of page {page_number}"))
            return document
        finally:
            pdf.close()
