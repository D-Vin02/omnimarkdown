"""Microsoft Excel parser."""

from __future__ import annotations

from datetime import date, datetime, time
from pathlib import Path

from openpyxl import load_workbook

from omnimarkdown.assets import AssetManager
from omnimarkdown.models import Document, Heading, ImageBlock, Paragraph, Table
from omnimarkdown.parsers.base import ParseOptions


def _value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, date | datetime | time):
        return value.isoformat()
    return str(value)


def _regions(rows: list[list[str]]) -> list[list[list[str]]]:
    regions: list[list[list[str]]] = []
    current: list[list[str]] = []
    for row in rows:
        if any(cell.strip() for cell in row):
            current.append(row)
        elif current:
            regions.append(current)
            current = []
    if current:
        regions.append(current)
    return regions


class XlsxParser:
    suffixes = frozenset({".xlsx", ".xlsm"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        workbook = load_workbook(source, data_only=False, read_only=False)
        try:
            document = Document(title=source.stem, source=source)
            for sheet in workbook.worksheets:
                document.add(Heading(sheet.title, 2))
                rows = [[_value(cell.value) for cell in row] for row in sheet.iter_rows()]
                while rows and not any(cell for cell in rows[-1]):
                    rows.pop()
                if not rows:
                    document.add(Paragraph("_Empty worksheet._"))
                    continue
                width = (
                    max(
                        (
                            max((i for i, value in enumerate(row) if value), default=-1)
                            for row in rows
                        ),
                        default=-1,
                    )
                    + 1
                )
                trimmed = [row[:width] for row in rows]
                for region in _regions(trimmed):
                    document.add(Table(region, has_header=True))
                for index, image in enumerate(getattr(sheet, "_images", []), start=1):
                    data = image._data()
                    suffix = getattr(image, "format", "png") or "png"
                    path = assets.write(data, suffix, f"{sheet.title}-image-{index}")
                    document.add(ImageBlock(path, alt=f"{sheet.title} image {index}"))
            return document
        finally:
            workbook.close()
