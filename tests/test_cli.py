from pathlib import Path

from PIL import Image
from typer.testing import CliRunner

from omnimarkdown.cli import app

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == "0.2.0"


def test_empty_directory_returns_error(tmp_path: Path) -> None:
    result = runner.invoke(app, ["convert", str(tmp_path), "--no-ocr"])
    assert result.exit_code == 1
    assert "No supported files found" in result.output


def test_directory_conversion(tmp_path: Path) -> None:
    source = tmp_path / "inputs"
    output = tmp_path / "output"
    source.mkdir()
    Image.new("RGB", (10, 10), "white").save(source / "sample.png")
    result = runner.invoke(app, ["convert", str(source), "--output", str(output), "--no-ocr"])
    assert result.exit_code == 0
    assert (output / "sample.md").is_file()
    assert "OK" in result.stdout
