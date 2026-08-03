from pathlib import Path

import pytest

from omnimarkdown.assets import AssetManager
from omnimarkdown.converter import Converter
from omnimarkdown.models import Document, Paragraph
from omnimarkdown.parsers.base import ParseOptions


class DemoParser:
    suffixes = frozenset({".demo"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        return Document(title=source.stem, source=source, blocks=[Paragraph("converted")])


class FailingParser:
    suffixes = frozenset({".fail"})

    def parse(self, source: Path, assets: AssetManager, options: ParseOptions) -> Document:
        raise RuntimeError("parser failed")


def _source(tmp_path: Path, suffix: str = ".demo") -> Path:
    source = tmp_path / f"sample{suffix}"
    source.write_text("input", encoding="utf-8")
    return source


def test_nonexistent_output_without_suffix_is_directory(tmp_path: Path) -> None:
    source = _source(tmp_path)
    result = Converter([DemoParser()]).convert(source, tmp_path / "new-output")
    assert result.markdown_path == (tmp_path / "new-output" / "sample.md").resolve()
    assert result.markdown_path.is_file()


def test_existing_output_directory(tmp_path: Path) -> None:
    source = _source(tmp_path)
    output = tmp_path / "existing"
    output.mkdir()
    result = Converter([DemoParser()]).convert(source, output)
    assert result.markdown_path == output / "sample.md"


def test_explicit_markdown_output_file(tmp_path: Path) -> None:
    source = _source(tmp_path)
    result = Converter([DemoParser()]).convert(source, tmp_path / "renamed.md")
    assert result.markdown_path.name == "renamed.md"


def test_invalid_output_file_extension(tmp_path: Path) -> None:
    source = _source(tmp_path)
    with pytest.raises(ValueError, match="'.md' extension"):
        Converter([DemoParser()]).convert(source, tmp_path / "result.txt")


def test_default_output_is_next_to_source(tmp_path: Path) -> None:
    source = _source(tmp_path)
    result = Converter([DemoParser()]).convert(source)
    assert result.markdown_path == tmp_path / "sample.md"


def test_text_only_conversion_does_not_create_empty_assets(tmp_path: Path) -> None:
    source = _source(tmp_path)
    result = Converter([DemoParser()]).convert(source, tmp_path / "result.md")
    assert not result.assets_dir.exists()


def test_parser_failure_preserves_existing_output(tmp_path: Path) -> None:
    source = _source(tmp_path, ".fail")
    output = tmp_path / "result.md"
    output.write_text("keep me", encoding="utf-8")
    with pytest.raises(RuntimeError, match="parser failed"):
        Converter([FailingParser()]).convert(source, output)
    assert output.read_text(encoding="utf-8") == "keep me"


def test_missing_input_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="does not exist"):
        Converter([DemoParser()]).convert(tmp_path / "missing.demo")
