from pathlib import Path

from omnimarkdown.models import Document, Heading, ImageBlock, ListBlock, Paragraph, Table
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
