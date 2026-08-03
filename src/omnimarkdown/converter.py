"""High-level conversion orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import Document
from omnimarkdown.parsers import DocxParser, ImageParser, PdfParser, PptxParser, XlsxParser
from omnimarkdown.parsers.base import ParseOptions, Parser
from omnimarkdown.render import render_markdown


@dataclass(slots=True)
class ConversionResult:
    source: Path
    markdown_path: Path
    assets_dir: Path
    document: Document


class Converter:
    def __init__(self, parsers: list[Parser] | None = None):
        parser_list = parsers or [
            PdfParser(),
            DocxParser(),
            XlsxParser(),
            PptxParser(),
            ImageParser(),
        ]
        self.parsers = {suffix: parser for parser in parser_list for suffix in parser.suffixes}

    @property
    def supported_suffixes(self) -> frozenset[str]:
        return frozenset(self.parsers)

    def convert(
        self,
        source: str | Path,
        output: str | Path | None = None,
        *,
        ocr: bool = True,
        ocr_language: str = "eng",
        page_breaks: bool = True,
    ) -> ConversionResult:
        source_path = Path(source).expanduser().resolve()
        if not source_path.is_file():
            raise FileNotFoundError(f"Input file does not exist: {source_path}")
        parser = self.parsers.get(source_path.suffix.lower())
        if parser is None:
            supported = ", ".join(sorted(self.supported_suffixes))
            raise ValueError(
                f"Unsupported input type '{source_path.suffix}'. Supported: {supported}"
            )

        if output is None:
            markdown_path = source_path.with_suffix(".md")
        else:
            requested = Path(output).expanduser()
            markdown_path = (
                requested / f"{source_path.stem}.md" if requested.is_dir() else requested
            )
            markdown_path = markdown_path.resolve()
        markdown_path.parent.mkdir(parents=True, exist_ok=True)
        assets_dir = markdown_path.parent / f"{markdown_path.stem}_assets"
        manager = AssetManager(assets_dir)
        options = ParseOptions(ocr=ocr, ocr_language=ocr_language, page_breaks=page_breaks)
        document = parser.parse(source_path, manager, options)
        markdown_path.write_text(render_markdown(document, markdown_path.parent), encoding="utf-8")
        return ConversionResult(source_path, markdown_path, assets_dir, document)
