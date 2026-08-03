from pathlib import Path

import fitz
from docx import Document as WordDocument
from docx.shared import Inches
from openpyxl import Workbook
from PIL import Image
from pptx import Presentation

from omnimarkdown.converter import Converter
from omnimarkdown.models import ImageBlock, ListBlock, Paragraph
from omnimarkdown.parsers.pdf import _overlaps_table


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


def test_docx_preserves_inline_image_order(tmp_path: Path) -> None:
    image_path = tmp_path / "inline.png"
    Image.new("RGB", (20, 20), "red").save(image_path)
    source = tmp_path / "inline.docx"
    word = WordDocument()
    paragraph = word.add_paragraph()
    paragraph.add_run("Before")
    paragraph.add_run().add_picture(str(image_path), width=Inches(0.2))
    paragraph.add_run("After")
    word.save(source)

    result = Converter().convert(source, tmp_path / "inline.md")
    blocks = result.document.blocks
    assert isinstance(blocks[0], Paragraph) and blocks[0].text == "Before"
    assert isinstance(blocks[1], ImageBlock)
    assert isinstance(blocks[2], Paragraph) and blocks[2].text == "After"


def test_docx_numbered_list(tmp_path: Path) -> None:
    source = tmp_path / "list.docx"
    word = WordDocument()
    word.add_paragraph("One", style="List Number")
    word.add_paragraph("Two", style="List Number")
    word.save(source)
    result = Converter().convert(source, tmp_path / "list.md")
    lists = [block for block in result.document.blocks if isinstance(block, ListBlock)]
    assert len(lists) == 1
    assert lists[0].ordered is True
    assert lists[0].items == ["One", "Two"]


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


def test_xlsx_separates_regions_and_preserves_formula(tmp_path: Path) -> None:
    source = tmp_path / "regions.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Value", "Formula"])
    sheet.append([2, "=A2*2"])
    sheet.append([])
    sheet.append(["Other"])
    sheet.append(["Row"])
    workbook.save(source)
    result = Converter().convert(source, tmp_path / "regions.md")
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "=A2*2" in text
    assert sum(line.startswith("| ---") for line in text.splitlines()) == 2


def test_xlsx_empty_sheet(tmp_path: Path) -> None:
    source = tmp_path / "empty.xlsx"
    Workbook().save(source)
    result = Converter().convert(source, tmp_path / "empty.md")
    assert "_Empty worksheet._" in result.markdown_path.read_text(encoding="utf-8")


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


def test_pdf_page_breaks(tmp_path: Path) -> None:
    source = tmp_path / "pages.pdf"
    pdf = fitz.open()
    pdf.new_page().insert_text((72, 72), "Page one")
    pdf.new_page().insert_text((72, 72), "Page two")
    pdf.save(source)
    pdf.close()
    result = Converter().convert(source, tmp_path / "pages.md", ocr=False)
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "<!-- end of page 1 -->" in text


def test_pdf_table_overlap_detection() -> None:
    tables = [(10.0, 10.0, 100.0, 100.0)]
    assert _overlaps_table((20.0, 20.0, 80.0, 40.0), tables)
    assert not _overlaps_table((110.0, 20.0, 180.0, 40.0), tables)
    assert not _overlaps_table((0.0, 0.0, 0.0, 0.0), tables)


def test_pdf_table_text_is_not_duplicated(tmp_path: Path) -> None:
    source = tmp_path / "table.pdf"
    pdf = fitz.open()
    page = pdf.new_page()
    for y in (100, 130, 160):
        page.draw_line((72, y), (300, y))
    for x in (72, 186, 300):
        page.draw_line((x, 100), (x, 160))
    page.insert_text((82, 120), "Name")
    page.insert_text((196, 120), "Value")
    page.insert_text((82, 150), "Alpha")
    page.insert_text((196, 150), "1")
    pdf.save(source)
    pdf.close()

    result = Converter().convert(source, tmp_path / "table.md", ocr=False)
    text = result.markdown_path.read_text(encoding="utf-8")
    assert "| Name | Value |" in text
    assert text.count("Name") == 1
    assert text.count("Alpha") == 1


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
