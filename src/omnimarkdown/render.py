"""Markdown renderer for the common document model."""

from __future__ import annotations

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


def _cell(value: str) -> str:
    return str(value).replace("|", r"\|").replace("\n", "<br>").strip()


def _relative(path: Path, output_dir: Path) -> str:
    try:
        return path.resolve().relative_to(output_dir.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def render_markdown(document: Document, output_dir: Path) -> str:
    chunks: list[str] = []
    if document.title and not (
        document.blocks
        and isinstance(document.blocks[0], Heading)
        and document.blocks[0].text == document.title
    ):
        chunks.append(f"# {document.title}")

    for block in document.blocks:
        if isinstance(block, Heading):
            chunks.append(f"{'#' * max(1, min(6, block.level))} {block.text.strip()}")
        elif isinstance(block, Paragraph):
            if block.text.strip():
                chunks.append(block.text.strip())
        elif isinstance(block, ListBlock):
            marker = "1." if block.ordered else "-"
            chunks.append(
                "\n".join(f"{marker} {item.strip()}" for item in block.items if item.strip())
            )
        elif isinstance(block, Table) and block.rows:
            width = max(len(row) for row in block.rows)
            rows = [row + [""] * (width - len(row)) for row in block.rows]
            if block.has_header:
                header, body = rows[0], rows[1:]
            else:
                header, body = [f"Column {i + 1}" for i in range(width)], rows
            lines = ["| " + " | ".join(map(_cell, header)) + " |"]
            lines.append("| " + " | ".join(["---"] * width) + " |")
            lines.extend("| " + " | ".join(map(_cell, row)) + " |" for row in body)
            chunks.append("\n".join(lines))
        elif isinstance(block, ImageBlock):
            alt = block.alt.replace("]", r"\]") or "image"
            chunks.append(f"![{alt}]({_relative(block.path, output_dir)})")
            if block.caption:
                chunks.append(f"*{block.caption.strip()}*")
        elif isinstance(block, PageBreak):
            chunks.append(f"<!-- {block.label or 'page break'} -->")
        elif isinstance(block, WarningBlock):
            chunks.append(f"> [!WARNING]\n> {block.message}")

    return "\n\n".join(chunk for chunk in chunks if chunk).rstrip() + "\n"
