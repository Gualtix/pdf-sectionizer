#!/usr/bin/env python3
"""
split_pdf.py - Extract a range of pages from a PDF and save to a new PDF.

Two ways to run:

  1. Command-line (direct):
       python split_pdf.py <source.pdf> <mode> <page_range>

  2. Interactive menu (no arguments needed):
       python split_pdf.py

Output is saved to:
    modules/<source_name>/<source_name>-<mode>-<range>.pdf

Modes:
    pdf_range    Use the raw sequential page order of the PDF file (1-indexed).
    book_range   Use the printed page numbers found in the book itself.
                 Requires the PDF to have embedded page labels.

Page range examples:
    "1-5"       -> pages 1 through 5
    "1,3,5"     -> pages 1, 3, and 5
    "1-3,5,7-9" -> pages 1-3, 5, and 7-9

Optional flags:
    --show-labels <source.pdf>   Print the page label map for a PDF and exit.
"""

import sys
import os
import argparse
import glob

MODES = ("pdf_range", "book_range")

MODE_LABELS = {
    "pdf_range":  "pdf_range   — raw PDF page order (1 = first page of the file)",
    "book_range": "book_range  — printed page numbers from the book itself",
}


# ---------------------------------------------------------------------------
# PDF discovery
# ---------------------------------------------------------------------------

def find_pdfs(search_dir="."):
    """Return a sorted list of PDF paths found recursively under search_dir."""
    pattern = os.path.join(search_dir, "**", "*.pdf")
    pdfs = sorted(glob.glob(pattern, recursive=True))
    # Exclude files already inside modules/
    pdfs = [p for p in pdfs if not p.startswith(os.path.join(".", "modules")
                                                  .lstrip("./") + os.sep)
            and "modules" + os.sep not in p]
    return pdfs


# ---------------------------------------------------------------------------
# Page range parsers
# ---------------------------------------------------------------------------

def parse_pdf_page_range(range_str, total_pages):
    """
    Parse a page range string into a sorted list of 0-indexed page numbers.
    Input page numbers are 1-indexed physical PDF pages.
    """
    pages = set()
    for part in range_str.split(","):
        part = part.strip()
        if "-" in part:
            bounds = part.split("-", 1)
            start, end = int(bounds[0].strip()), int(bounds[1].strip())
            if start < 1 or end < 1:
                raise ValueError(f"Page numbers must be >= 1, got: '{part}'")
            if start > end:
                raise ValueError(f"Start page must be <= end page in range: '{part}'")
            if end > total_pages:
                raise ValueError(f"Page {end} exceeds total page count ({total_pages})")
            for p in range(start, end + 1):
                pages.add(p - 1)
        else:
            p = int(part)
            if p < 1:
                raise ValueError(f"Page numbers must be >= 1, got: '{part}'")
            if p > total_pages:
                raise ValueError(f"Page {p} exceeds total page count ({total_pages})")
            pages.add(p - 1)
    return sorted(pages)


def build_label_map(reader):
    """
    Build a mapping from page label string -> list of 0-indexed page indices.
    Returns None if the PDF has no page labels.
    """
    try:
        labels = reader.page_labels
    except Exception:
        return None

    if not labels or all(str(label).strip() == "" for label in labels):
        return None

    label_map = {}
    for idx, label in enumerate(labels):
        label = str(label).strip()
        label_map.setdefault(label, []).append(idx)
    return label_map


def parse_book_page_range(range_str, label_map, total_pages):
    """
    Parse a page range using PDF page labels (printed page numbers).
    Supports integer ranges (e.g. "1-5") and non-integer labels (e.g. "i,ii").
    """
    pages = set()

    def resolve_label(label):
        label = label.strip()
        if label not in label_map:
            raise ValueError(
                f"Page label '{label}' not found in this PDF. "
                f"Run with --show-labels to see available labels."
            )
        indices = label_map[label]
        if len(indices) > 1:
            print(
                f"Warning: label '{label}' matches {len(indices)} pages "
                f"(PDF pages {[i + 1 for i in indices]}). Using first match.",
                file=sys.stderr,
            )
        return indices[0]

    for part in range_str.split(","):
        part = part.strip()
        if "-" in part:
            bounds = part.split("-", 1)
            start_label, end_label = bounds[0].strip(), bounds[1].strip()
            try:
                start_int, end_int = int(start_label), int(end_label)
                if start_int > end_int:
                    raise ValueError(
                        f"Start label must be <= end label in range: '{part}'"
                    )
                for n in range(start_int, end_int + 1):
                    pages.add(resolve_label(str(n)))
            except ValueError as e:
                if "not found in this PDF" in str(e) or "Start label" in str(e):
                    raise
                start_idx = resolve_label(start_label)
                end_idx = resolve_label(end_label)
                if start_idx > end_idx:
                    raise ValueError(
                        f"Label '{start_label}' (PDF page {start_idx + 1}) comes "
                        f"after '{end_label}' (PDF page {end_idx + 1})"
                    )
                for idx in range(start_idx, end_idx + 1):
                    pages.add(idx)
        else:
            pages.add(resolve_label(part))

    return sorted(pages)


# ---------------------------------------------------------------------------
# Label display
# ---------------------------------------------------------------------------

def show_labels(reader):
    """Print the page label map for the PDF (only label transitions)."""
    try:
        labels = reader.page_labels
    except Exception:
        print("This PDF has no page labels.")
        return

    if not labels or all(str(label).strip() == "" for label in labels):
        print("This PDF has no page labels.")
        return

    print(f"{'PDF page':>10}  {'Label':>10}")
    print("-" * 24)
    prev = None
    for idx, label in enumerate(labels):
        label = str(label).strip()
        if label != prev:
            print(f"{idx + 1:>10}  {label:>10}")
            prev = label


# ---------------------------------------------------------------------------
# Output path
# ---------------------------------------------------------------------------

def make_output_path(source_path, mode, page_range_str):
    """
    Build the output file path under modules/<stem>/:
        modules/<stem>/<stem>-<mode>-<sanitized_range>.pdf
    Commas in the range are replaced with '_' for filename safety.
    The modules/ folder is relative to the current working directory.
    """
    stem = os.path.splitext(os.path.basename(source_path))[0]
    safe_range = page_range_str.replace(",", "_").replace(" ", "")
    filename = f"{stem}-{mode}-{safe_range}.pdf"
    return os.path.join("modules", stem, filename)


# ---------------------------------------------------------------------------
# Core extraction
# ---------------------------------------------------------------------------

def split_pdf(source_path, mode, page_range_str):
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        try:
            from PyPDF2 import PdfReader, PdfWriter
        except ImportError:
            print(
                "Error: pypdf or PyPDF2 is required. Install it with:\n"
                "    pip install pypdf",
                file=sys.stderr,
            )
            sys.exit(1)

    if not os.path.isfile(source_path):
        print(f"Error: Source file not found: '{source_path}'", file=sys.stderr)
        sys.exit(1)

    output_path = make_output_path(source_path, mode, page_range_str)

    reader = PdfReader(source_path)
    total_pages = len(reader.pages)
    print(f"Source PDF has {total_pages} page(s).")

    try:
        if mode == "pdf_range":
            page_indices = parse_pdf_page_range(page_range_str, total_pages)
        else:  # book_range
            label_map = build_label_map(reader)
            if label_map is None:
                print(
                    "Error: This PDF has no embedded page labels, so "
                    "book_range cannot be used.\n"
                    "Use pdf_range instead.",
                    file=sys.stderr,
                )
                sys.exit(1)
            page_indices = parse_book_page_range(page_range_str, label_map, total_pages)
    except ValueError as e:
        print(f"Error parsing page range: {e}", file=sys.stderr)
        sys.exit(1)

    if not page_indices:
        print("Error: No pages selected.", file=sys.stderr)
        sys.exit(1)

    writer = PdfWriter()
    for idx in page_indices:
        writer.add_page(reader.pages[idx])

    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    with open(output_path, "wb") as f:
        writer.write(f)

    pdf_pages_str = ", ".join(str(i + 1) for i in page_indices)
    print(
        f"Extracted {len(page_indices)} page(s) "
        f"[PDF pages: {pdf_pages_str}] -> '{output_path}'"
    )


# ---------------------------------------------------------------------------
# Interactive menu
# ---------------------------------------------------------------------------

def run_interactive_menu():
    """Launch a guided terminal menu to collect source, mode, and page range."""
    try:
        import inquirer
    except ImportError:
        print(
            "Error: python-inquirer is required for the interactive menu.\n"
            "Install it with:  pip install python-inquirer",
            file=sys.stderr,
        )
        sys.exit(1)

    print("\n── PDF Sectionizer ──────────────────────────────\n")

    # --- Step 1: select source PDF ---
    pdfs = find_pdfs(".")
    if not pdfs:
        print("No PDF files found in the current directory tree.")
        sys.exit(1)

    # Strip leading "./" for cleaner display
    pdf_display = [p.lstrip("./") for p in pdfs]

    source_q = [
        inquirer.List(
            "source",
            message="Select source PDF",
            choices=pdf_display,
        )
    ]
    source_ans = inquirer.prompt(source_q)
    if source_ans is None:
        sys.exit(0)  # user cancelled (Ctrl+C)
    source_path = source_ans["source"]

    # --- Step 2: select mode ---
    mode_choices = [
        ("book_range  — printed page numbers from the book itself", "book_range"),
        ("pdf_range   — raw PDF page order (1 = first page of the file)", "pdf_range"),
    ]
    mode_q = [
        inquirer.List(
            "mode",
            message="Select page numbering mode",
            choices=mode_choices,
        )
    ]
    mode_ans = inquirer.prompt(mode_q)
    if mode_ans is None:
        sys.exit(0)
    mode = mode_ans["mode"]

    # If book_range, warn if PDF has no labels
    if mode == "book_range":
        try:
            from pypdf import PdfReader
        except ImportError:
            from PyPDF2 import PdfReader
        reader = PdfReader(source_path)
        label_map = build_label_map(reader)
        if label_map is None:
            print(
                "\nWarning: This PDF has no embedded page labels.\n"
                "book_range may not work correctly. Consider using pdf_range.\n"
            )
        else:
            # Show a compact label summary
            transitions = []
            prev = None
            for idx, label in enumerate(reader.page_labels):
                label = str(label).strip()
                if label != prev:
                    transitions.append(f"  PDF page {idx + 1:>4} → label '{label}'")
                    prev = label
            print("\nPage label transitions for this PDF:")
            for t in transitions[:8]:
                print(t)
            if len(transitions) > 8:
                print(f"  ... ({len(transitions) - 8} more)")
            print()

    # --- Step 3: enter page range ---
    range_q = [
        inquirer.Text(
            "page_range",
            message='Enter page range (e.g. "1-5", "1,3,5", "1-3,5,7-9")',
        )
    ]
    range_ans = inquirer.prompt(range_q)
    if range_ans is None:
        sys.exit(0)
    page_range_str = range_ans["page_range"].strip()

    if not page_range_str:
        print("Error: No page range entered.", file=sys.stderr)
        sys.exit(1)

    print()
    split_pdf(source_path, mode, page_range_str)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Extract a range of pages from a PDF into a new PDF.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
modes:
  pdf_range    Raw sequential PDF page order (1-indexed).
  book_range   Printed page numbers embedded in the book's PDF labels.

page range examples:
  "1-5"       -> pages 1 through 5
  "1,3,5"     -> pages 1, 3, and 5
  "1-3,5,7-9" -> pages 1-3, 5, and 7-9

examples:
  python split_pdf.py                                        (interactive menu)
  python split_pdf.py book.pdf pdf_range "1-10"
  python split_pdf.py book.pdf book_range "171-185"
  python split_pdf.py book.pdf --show-labels
        """,
    )
    parser.add_argument("source", nargs="?", help="Path to the source PDF file")
    parser.add_argument(
        "mode",
        nargs="?",
        choices=MODES,
        help="Page numbering mode: pdf_range or book_range",
    )
    parser.add_argument(
        "page_range",
        nargs="?",
        help='Page range, e.g. "1-5", "1,3,5", or "1-3,5,7-9"',
    )
    parser.add_argument(
        "--show-labels",
        action="store_true",
        help="Print the PDF page label map and exit (requires source argument).",
    )

    args = parser.parse_args()

    # No arguments at all → interactive menu
    if args.source is None and not args.show_labels:
        run_interactive_menu()
        return

    if args.show_labels:
        try:
            from pypdf import PdfReader
        except ImportError:
            try:
                from PyPDF2 import PdfReader
            except ImportError:
                print(
                    "Error: pypdf or PyPDF2 is required. Install it with:\n"
                    "    pip install pypdf",
                    file=sys.stderr,
                )
                sys.exit(1)
        if args.source is None:
            parser.error("--show-labels requires a source PDF argument.")
        if not os.path.isfile(args.source):
            print(f"Error: Source file not found: '{args.source}'", file=sys.stderr)
            sys.exit(1)
        show_labels(PdfReader(args.source))
        sys.exit(0)

    if args.mode is None or args.page_range is None:
        parser.error(
            "Both mode and page_range are required when running non-interactively.\n"
            f"  mode choices: {', '.join(MODES)}\n"
            "  Or run without arguments to use the interactive menu."
        )

    split_pdf(args.source, args.mode, args.page_range)


if __name__ == "__main__":
    main()
