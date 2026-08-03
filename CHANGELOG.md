# Changelog

All notable changes to OmniMarkdown are documented here.

## [0.2.0] - 2026-08-03

### Added

- Position-aware PDF block ordering for detected tables and embedded images.
- Inline Word image extraction in original document order.
- CLI, output-path, rendering, parser, and failure-path regression tests.
- Atomic Markdown writes that preserve an existing output when parsing fails.

### Changed

- A nonexistent output path without a suffix is now treated as a directory.
- Explicit output files must use the `.md` extension.
- Asset directories are created lazily only when an asset is written.
- PDF and Excel documents are always closed through `finally` blocks.

### Fixed

- Duplicate PDF text emitted from inside detected table boundaries.
- Word images being appended after all document text.

## [0.1.0] - 2026-08-03

- Initial release with PDF, DOCX, XLSX, PPTX, image, OCR, CLI, and Python API support.
