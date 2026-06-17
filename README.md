# pdf-sectionizer

A simple Python script to extract a range of pages from a PDF and save them as a new PDF file.

---

## Requirements

- Python 3.6+
- [pypdf](https://pypi.org/project/pypdf/)
- [inquirer](https://pypi.org/project/inquirer/) *(for the interactive menu)*

Install dependencies with:

```bash
pip install pypdf inquirer
```

---

## Usage

There are two ways to run the script:

### 1. Interactive menu (no arguments needed)

```bash
python split_pdf.py
```

Launches a guided terminal menu where you navigate with **arrow keys**:
- Select the source PDF from a list of all PDFs found in the current directory
- Choose the page numbering mode
- Type the page range

### 2. Command-line (direct)

```bash
python split_pdf.py <source.pdf> <mode> <page_range>
```

---

The output file is **automatically named** and organized into a folder structure:

```
modules/
  <source_name>/
    <source_name>-<mode>-<range>.pdf
```

The `modules/` folder is created in the directory where you run the script.

---

## Modes

| Mode | Description |
|---|---|
| `pdf_range` | Uses the raw sequential page order of the PDF file (counting from page 1 of the file itself) |
| `book_range` | Uses the **printed page numbers** found in the book (e.g. what's shown at the bottom of each page) |

> **Note:** `book_range` requires the PDF to have embedded page labels. Use `--show-labels` to check if your PDF supports this.

---

## Page Range Format

| Format | Result |
|---|---|
| `"1-5"` | Pages 1 through 5 |
| `"1,3,5"` | Pages 1, 3, and 5 |
| `"1-3,5,7-9"` | Pages 1–3, page 5, and pages 7–9 |

Page numbers are **1-indexed**.

---

## Examples

### Extract by raw PDF page order

```bash
python split_pdf.py "book.pdf" pdf_range "1-10"
```

Output: `modules/book/book-pdf_range-1-10.pdf`

---

### Extract by printed book page numbers

```bash
python split_pdf.py "book.pdf" book_range "171-185"
```

Output: `modules/book/book-book_range-171-185.pdf`

This is useful when a book has front matter (cover, table of contents, etc.) before the main content starts, so the printed page numbers don't match the PDF's page order.

---

### Extract specific pages (mixed range)

```bash
python split_pdf.py "book.pdf" pdf_range "1,5,10-15"
```

Output: `modules/book/book-pdf_range-1_5_10-15.pdf`

---

### Inspect a PDF's page labels

Before using `book_range`, you can check what page labels your PDF has:

```bash
python split_pdf.py "book.pdf" --show-labels
```

Example output:

```
  PDF page       Label
------------------------
         1          C1
         3           i    ← roman numerals (front matter)
        27           1    ← Arabic numbers (book content starts here)
       307          C2
```

This tells you that the book's printed page 1 corresponds to PDF page 27.

---

## Real-world Example

Using the included sample PDF (`Data Structures the Fun Way.pdf`):

```bash
# Extract PDF pages 1–5 (cover and front matter)
python split_pdf.py "pdf/Data Structures the Fun Way.pdf" pdf_range "1-5"
# → modules/Data Structures the Fun Way/Data Structures the Fun Way-pdf_range-1-5.pdf

# Extract book pages 171–185 (by printed page number)
python split_pdf.py "pdf/Data Structures the Fun Way.pdf" book_range "171-185"
# → modules/Data Structures the Fun Way/Data Structures the Fun Way-book_range-171-185.pdf
```

---

## How `book_range` Works

Many PDFs embed **page labels** — metadata that maps each physical PDF page to the label printed on it. This script reads those labels to let you specify pages the same way you would reference them in the book.

For example, if a book has 26 pages of front matter before chapter 1:

| You type | PDF page opened |
|---|---|
| `book_range "1-5"` | PDF pages 27–31 |
| `book_range "100"` | PDF page 126 |

If the PDF has no embedded labels, use `pdf_range` with a manual offset calculation, or check the page numbers in your PDF viewer.

---

## Architecture

### CLI Flow

```mermaid
flowchart TD
    A([python split_pdf.py]) --> B{Arguments provided?}
    B -- No --> C[run_interactive_menu]
    B -- Yes --> D{--show-labels?}
    D -- Yes --> E[show_labels\nprint label transitions]
    D -- No --> F{mode + range given?}
    F -- No --> G[argparse error]
    F -- Yes --> H[split_pdf]
    C --> H
    H --> I[parse page range]
    I --> J[PdfReader]
    J --> K[PdfWriter\nadd selected pages]
    K --> L[Write output PDF\nmodules/<stem>/...]
```

### page-numbering modes

```mermaid
flowchart LR
    subgraph pdf_range["pdf_range mode"]
        P1[range string\ne.g. 1-10] --> P2[parse_pdf_page_range]
        P2 --> P3[0-indexed page list]
    end

    subgraph book_range["book_range mode"]
        B1[range string\ne.g. 171-185] --> B2[build_label_map\nreader.page_labels]
        B2 --> B3{labels found?}
        B3 -- No --> B4[exit with error]
        B3 -- Yes --> B5[parse_book_page_range\nlabel → PDF index]
        B5 --> B6[0-indexed page list]
    end

    P3 --> OUT[PdfWriter\nextract pages]
    B6 --> OUT
```

### Output path structure

```mermaid
flowchart LR
    SRC["source PDF\nbook.pdf"] --> STEM["stem\nbook"]
    MODE["mode\npdf_range"] --> FNAME
    RANGE["page range\n1-10"] --> FNAME
    STEM --> FNAME["filename\nbook-pdf_range-1-10.pdf"]
    FNAME --> OUT["output path\nmodules/book/book-pdf_range-1-10.pdf"]
```
