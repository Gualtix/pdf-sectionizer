# Changelog

## [1.0.0] - 2026-06-16

### Added
- Extract a range of pages from a PDF into a new PDF file
- Two page-numbering modes: `pdf_range` (raw PDF page order) and `book_range` (printed page labels)
- Page range syntax: single pages (`5`), ranges (`1-10`), and mixed (`1-3,5,7-9`)
- Interactive terminal menu (requires `python-inquirer`) for guided PDF selection, mode, and range input
- `--show-labels` flag to inspect embedded page label transitions in a PDF
- Automatic output naming and folder structure under `modules/<stem>/`
- Fallback support for both `pypdf` and `PyPDF2` libraries
