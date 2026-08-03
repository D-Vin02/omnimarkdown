from pathlib import Path

from omnimarkdown.models import (
    Document,
    Heading,
    ImageBlock,
    ListBlock,
    PageBreak,
    Paragraph,
    Table,
    WarningBlock,
)
from omnimarkdown.render import render_markdown


def test_render_all_core_blocks(tmp_path: Path) -> None:
    image = tmp_path / "assets" / "chart.png"
    image.parent.mkdir()
    image.write_bytes(b"png")
    document = Document(
        title="Demo",
        blocks=[
            Heading("Section", 2),
            Paragraph("Hello"),
            ListBlock(["one", "two"]),
            Table([["Name", "Value"], ["A|B", "1"]]),
            ImageBlock(image, "chart"),
        ],
    )

    result = render_markdown(document, tmp_path)

    assert "# Demo" in result
    assert "## Section" in result
    assert "- one" in result
    assert "A\\|B" in result
    assert "![chart](assets/chart.png)" in result


def test_title_is_not_duplicated_when_first_heading_matches(tmp_path: Path) -> None:
    document = Document(title="Same", blocks=[Heading("Same", 1)])
    assert render_markdown(document, tmp_path).count("# Same") == 1


def test_ordered_list(tmp_path: Path) -> None:
    document = Document(blocks=[ListBlock(["first", "second"], ordered=True)])
    result = render_markdown(document, tmp_path)
    assert result == "1. first\n1. second\n"


def test_table_without_header_and_ragged_rows(tmp_path: Path) -> None:
    document = Document(blocks=[Table([["A"], ["B", "C"]], has_header=False)])
    result = render_markdown(document, tmp_path)
    assert "| Column 1 | Column 2 |" in result
    assert "| A |  |" in result


def test_table_escapes_newlines_and_pipes(tmp_path: Path) -> None:
    document = Document(blocks=[Table([["Header"], ["A|B\nC"]])])
    assert "A\\|B<br>C" in render_markdown(document, tmp_path)


def test_warning_and_page_break(tmp_path: Path) -> None:
    document = Document(blocks=[WarningBlock("Be careful"), PageBreak("end of page 1")])
    result = render_markdown(document, tmp_path)
    assert "> [!WARNING]" in result
    assert "<!-- end of page 1 -->" in result


def test_blank_paragraph_is_omitted(tmp_path: Path) -> None:
    document = Document(blocks=[Paragraph("   "), Paragraph("visible")])
    assert render_markdown(document, tmp_path) == "visible\n"
