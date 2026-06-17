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
    classDef blue  fill:#1e3a5f,stroke:#3b82f6,stroke-width:2px,color:#ffffff,filter:none
    classDef green fill:#14352c,stroke:#10b981,stroke-width:2px,color:#ffffff,filter:none
    classDef red   fill:#3b1a1a,stroke:#ef4444,stroke-width:2px,color:#ffffff,filter:none
    classDef teal  fill:#0f2d2d,stroke:#14b8a6,stroke-width:2px,color:#ffffff,filter:none
    classDef gray  fill:#1f1f1f,stroke:#6b7280,stroke-width:2px,color:#ffffff,filter:none

    ENTRY(["python split_pdf.py"])
    ARGS{Arguments<br>provided?}
    MENU["run_interactive_menu"]
    LABELS{--show-labels?}
    SHOW["show_labels<br>print label transitions"]
    MODECHECK{mode + range<br>given?}
    ERR["argparse error"]
    SPLIT["split_pdf"]
    PARSE["parse page range"]
    READER["PdfReader"]
    WRITER["PdfWriter<br>add selected pages"]
    OUT["Write output PDF<br>modules/&lt;stem&gt;/..."]

    ENTRY --> ARGS
    ARGS -- No --> MENU
    ARGS -- Yes --> LABELS
    LABELS -- Yes --> SHOW
    LABELS -- No --> MODECHECK
    MODECHECK -- No --> ERR
    MODECHECK -- Yes --> SPLIT
    MENU --> SPLIT
    SPLIT --> PARSE
    PARSE --> READER
    READER --> WRITER
    WRITER --> OUT

    class ENTRY,MENU,SPLIT,PARSE,READER,WRITER blue
    class OUT green
    class SHOW teal
    class ERR red
    class ARGS,LABELS,MODECHECK gray
```

### Page-numbering modes

```mermaid
flowchart LR
    classDef blue  fill:#1e3a5f,stroke:#3b82f6,stroke-width:2px,color:#ffffff,filter:none
    classDef green fill:#14352c,stroke:#10b981,stroke-width:2px,color:#ffffff,filter:none
    classDef red   fill:#3b1a1a,stroke:#ef4444,stroke-width:2px,color:#ffffff,filter:none
    classDef teal  fill:#0f2d2d,stroke:#14b8a6,stroke-width:2px,color:#ffffff,filter:none
    classDef gray  fill:#1f1f1f,stroke:#6b7280,stroke-width:2px,color:#ffffff,filter:none

    subgraph PDF["pdf_range mode"]
        P1["range string<br>e.g. 1-10"]
        P2["parse_pdf_page_range"]
        P3["0-indexed page list"]
        P1 --> P2 --> P3
    end

    subgraph BOOK["book_range mode"]
        B1["range string<br>e.g. 171-185"]
        B2["build_label_map<br>reader.page_labels"]
        B3{labels found?}
        B4["exit with error"]
        B5["parse_book_page_range<br>label → PDF index"]
        B6["0-indexed page list"]
        B1 --> B2 --> B3
        B3 -- No --> B4
        B3 -- Yes --> B5 --> B6
    end

    OUT["PdfWriter<br>extract pages"]
    P3 --> OUT
    B6 --> OUT

    style PDF  fill:#1e1e38,stroke:#3b82f6,stroke-width:2px,color:#ffffff,filter:none
    style BOOK fill:#1e1e38,stroke:#3b82f6,stroke-width:2px,color:#ffffff,filter:none

    class P1,P2,B1,B2,B5 blue
    class P3,B6 teal
    class OUT green
    class B4 red
    class B3 gray
```

### Output path structure

```mermaid
flowchart LR
    classDef blue  fill:#1e3a5f,stroke:#3b82f6,stroke-width:2px,color:#ffffff,filter:none
    classDef green fill:#14352c,stroke:#10b981,stroke-width:2px,color:#ffffff,filter:none
    classDef gray  fill:#1f1f1f,stroke:#6b7280,stroke-width:2px,color:#ffffff,filter:none

    subgraph Inputs["Inputs"]
        SRC["source PDF<br>book.pdf"]
        MODE["mode<br>pdf_range"]
        RANGE["page range<br>1-10"]
    end

    subgraph Output["Output"]
        STEM["stem<br>book"]
        FNAME["filename<br>book-pdf_range-1-10.pdf"]
        OUT["output path<br>modules/book/book-pdf_range-1-10.pdf"]
    end

    SRC --> STEM
    MODE --> FNAME
    RANGE --> FNAME
    STEM --> FNAME
    FNAME --> OUT

    style Inputs fill:#1e1e38,stroke:#3b82f6,stroke-width:2px,color:#ffffff,filter:none
    style Output fill:#142824,stroke:#10b981,stroke-width:2px,color:#ffffff,filter:none

    class SRC,MODE,RANGE blue
    class STEM,FNAME gray
    class OUT green
```
