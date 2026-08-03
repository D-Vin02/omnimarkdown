from pathlib import Path

import fitz
from docx import Document as WordDocument
from openpyxl import Workbook
from PIL import Image
from pptx import Presentation

from omnimarkdown.converter import Converter


def test_docx_conversion(tmp_path: Path) -> None:
    source = tmp_path / "sample.docx"
    word = WordDocument()
    word.add_heading("Project", level=1)
    word.add_paragraph("A structured paragraph.")
    table = word.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Name"
    table.cell(0, 1).text = "Value"
    table.cell(1, 0).text = "Alpha"
    table.cell(1, 1).text = "1"
    word.save(source)

    result = Converter().convert(source, tmp_path / "doc.md")
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "# Project" in text
    assert "A structured paragraph." in text
    assert "| Name | Value |" in text


def test_xlsx_conversion(tmp_path: Path) -> None:
    source = tmp_path / "sample.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Metrics"
    sheet.append(["Name", "Score"])
    sheet.append(["Ada", 10])
    workbook.save(source)

    result = Converter().convert(source, tmp_path / "sheet.md")
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "## Metrics" in text
    assert "| Ada | 10 |" in text


def test_pptx_conversion(tmp_path: Path) -> None:
    source = tmp_path / "sample.pptx"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text = "Roadmap"
    slide.placeholders[1].text = "Build the parser"
    deck.save(source)

    result = Converter().convert(source, tmp_path / "slides.md")
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "## Roadmap" in text
    assert "Build the parser" in text


def test_pdf_conversion(tmp_path: Path) -> None:
    source = tmp_path / "sample.pdf"
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "PDF Heading", fontsize=20)
    page.insert_text((72, 110), "A PDF paragraph.", fontsize=11)
    pdf.save(source)
    pdf.close()

    result = Converter().convert(source, tmp_path / "pdf.md")
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "PDF Heading" in text
    assert "A PDF paragraph." in text


def test_image_conversion_without_ocr(tmp_path: Path) -> None:
    source = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), "white").save(source)

    result = Converter().convert(source, tmp_path / "image.md", ocr=False)
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "![sample](image_assets/sample-" in text


def test_unsupported_file(tmp_path: Path) -> None:
    source = tmp_path / "sample.txt"
    source.write_text("hello", encoding="utf-8")
    try:
        Converter().convert(source)
    except ValueError as exc:
        assert "Unsupported input type" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
