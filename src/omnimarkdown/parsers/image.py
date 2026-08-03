"""Image parser with optional Tesseract OCR."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import Document, ImageBlock, Paragraph, WarningBlock
from omnimarkdown.parsers.base import ParseOptions


def extract_ocr_text(image: Image.Image, language: str) -> str:
    """Run Tesseract against a Pillow image.

    Importing pytesseract lazily keeps OCR optional for users who only process
    documents with embedded text.
    """
    import pytesseract

    return pytesseract.image_to_string(image, lang=language).strip()


class ImageParser:
    suffixes = frozenset({".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        document = Document(title=source.stem, source=source)
        copied = assets.copy(source, source.stem)
        document.add(ImageBlock(copied, alt=source.stem))
        if not options.ocr:
            return document
        try:
            with Image.open(source) as image:
                text = extract_ocr_text(image, options.ocr_language)
            if text:
                document.add(Paragraph(text))
            else:
                document.add(WarningBlock("OCR completed but no text was detected."))
        except ImportError:
            message = "OCR skipped: install the 'ocr' extra and the Tesseract executable."
            document.warnings.append(message)
            document.add(WarningBlock(message))
        except Exception as exc:
            message = f"OCR failed: {exc}"
            document.warnings.append(message)
            document.add(WarningBlock(message))
        return document
