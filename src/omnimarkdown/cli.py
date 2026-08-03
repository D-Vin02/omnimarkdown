"""Command-line interface."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from omnimarkdown import __version__
from omnimarkdown.converter import Converter

app = typer.Typer(
    no_args_is_help=True, help="Convert documents and images into structured Markdown."
)


def _version(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.command()
def convert(
    source: Annotated[Path, typer.Argument(help="A supported file or a directory.")],
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Output file or directory.")
    ] = None,
    recursive: Annotated[
        bool, typer.Option("--recursive", "-r", help="Walk directories recursively.")
    ] = False,
    ocr: Annotated[bool, typer.Option("--ocr/--no-ocr", help="Run OCR for image inputs.")] = True,
    ocr_language: Annotated[
        str, typer.Option("--ocr-language", help="Tesseract language code.")
    ] = "eng",
    page_breaks: Annotated[bool, typer.Option("--page-breaks/--no-page-breaks")] = True,
) -> None:
    """Convert one file or all supported files in a directory."""
    converter = Converter()
    source = source.expanduser().resolve()
    if source.is_file():
        result = converter.convert(
            source, output, ocr=ocr, ocr_language=ocr_language, page_breaks=page_breaks
        )
        typer.echo(result.markdown_path)
        return
    if not source.is_dir():
        raise typer.BadParameter(f"Input does not exist: {source}")

    destination = (output or source / "markdown_output").expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    iterator = source.rglob("*") if recursive else source.glob("*")
    files = sorted(
        path
        for path in iterator
        if path.is_file() and path.suffix.lower() in converter.supported_suffixes
    )
    if not files:
        typer.echo("No supported files found.", err=True)
        raise typer.Exit(1)
    failures = 0
    for path in files:
        relative_parent = path.parent.relative_to(source) if recursive else Path()
        target = destination / relative_parent / f"{path.stem}.md"
        try:
            result = converter.convert(
                path, target, ocr=ocr, ocr_language=ocr_language, page_breaks=page_breaks
            )
            typer.echo(f"OK  {path} -> {result.markdown_path}")
        except Exception as exc:
            failures += 1
            typer.echo(f"ERR {path}: {exc}", err=True)
    if failures:
        raise typer.Exit(1)


@app.callback()
def main(
    version: Annotated[bool, typer.Option("--version", callback=_version, is_eager=True)] = False,
) -> None:
    """OmniMarkdown command line."""


if __name__ == "__main__":
    app()
