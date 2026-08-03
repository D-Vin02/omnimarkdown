# OmniMarkdown

Convert PDF, Word, Excel, PowerPoint, and image files into clean, structured Markdown through one CLI and one Python API.

OmniMarkdown first maps every input format into a shared document model—headings, paragraphs, lists, tables, images, and page boundaries—then renders that model as Markdown. This keeps parsers independent from output formatting and makes new formats easier to add.

## Supported formats

| Input | Extension | Preserved content |
| --- | --- | --- |
| PDF | `.pdf` | Text blocks, inferred headings, detected tables, embedded images, page boundaries |
| Word | `.docx` | Headings, paragraphs, lists, tables, inline images |
| Excel | `.xlsx`, `.xlsm` | Worksheets, formulas, table regions, embedded images |
| PowerPoint | `.pptx` | Slide titles, text, tables, pictures, speaker notes |
| Images | `.png`, `.jpg`, `.webp`, `.tiff`, `.bmp` | Original image and optional Tesseract OCR text |

> [!NOTE]
> Legacy binary formats such as `.doc`, `.xls`, and `.ppt` are not parsed directly. Convert them to their modern Open XML equivalents first.

## Install

OmniMarkdown is not published on PyPI yet. Install the current release directly from GitHub:

```bash
pip install "omnimarkdown @ git+https://github.com/D-Vin02/omnimarkdown.git"
```

For image OCR support, install the Tesseract executable for your operating system, then install the OCR extra:

```bash
pip install "omnimarkdown[ocr]"
```

For local development:

```bash
git clone https://github.com/D-Vin02/omnimarkdown.git
cd omnimarkdown
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev,ocr]"
```

## CLI usage

Convert one file:

```bash
omnimarkdown convert report.pdf -o report.md
omnimarkdown convert slides.pptx -o output/slides.md
omnimarkdown convert scan.png --ocr --ocr-language eng
```

Convert a directory:

```bash
omnimarkdown convert ./documents -o ./markdown_output
omnimarkdown convert ./documents -o ./markdown_output --recursive
```

Extracted images are written beside the Markdown file in a `<name>_assets` directory and referenced with relative paths.
The asset directory is created only when the source actually contains an extracted image. For a single file, an output path without an extension is treated as a directory; explicit output files must end in `.md`.

## Python API

```python
from omnimarkdown import Converter

converter = Converter()
result = converter.convert(
    "report.pdf",
    "output/report.md",
    ocr=True,
    ocr_language="eng",
)

print(result.markdown_path)
print(result.document.warnings)
```

## Architecture

```text
Input file
   │
   ├── PDF parser
   ├── DOCX parser
   ├── XLSX parser
   ├── PPTX parser
   └── Image/OCR parser
           │
           ▼
   Shared document model
   Heading / Paragraph / List / Table / Image / PageBreak
           │
           ▼
     Markdown renderer
           │
           ├── document.md
           └── document_assets/
```

The shared model is defined in `src/omnimarkdown/models.py`. Add another parser by implementing the parser protocol and registering its suffixes with `Converter`.

## Current limitations

- PDF heading recognition is heuristic because PDFs usually contain visual coordinates rather than semantic structure.
- OCR quality depends on image resolution, selected language data, and the local Tesseract installation.
- Complex spreadsheet layouts, charts, macros, equations, SmartArt, and multi-column reading order may need format-specific post-processing.
- Password-protected or corrupted documents are not supported.

The converter records recoverable problems in `result.document.warnings` and places important warnings in the generated Markdown.

## What changed in 0.2.0

- Preserve inline Word images in document order instead of appending them at the end.
- Place detected PDF tables and images according to page position and remove duplicate table text blocks.
- Treat a new suffixless output path as a directory and reject ambiguous non-Markdown output files.
- Write Markdown atomically and close PDF and Excel resources even when parsing fails.
- Avoid empty asset directories for text-only documents.
- Expand regression coverage from 7 to 31 tests, including CLI and layout edge cases.

See [CHANGELOG.md](CHANGELOG.md) for release notes.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

## License

MIT
