from __future__ import annotations

import argparse
from pathlib import Path

from .api import xml_to_pdf
from .exceptions import KSeFPdfError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert KSeF XML to PDF.")
    parser.add_argument("input", type=Path, help="Path to the input XML file.")
    parser.add_argument("-o", "--output", type=Path, help="Path to the output PDF file.")
    parser.add_argument("--nr-ksef", dest="nr_ksef", help="Optional KSeF number displayed in the PDF header.")
    args = parser.parse_args(argv)

    input_path: Path = args.input
    output_path: Path = args.output or input_path.with_suffix(".pdf")

    try:
        pdf_bytes = xml_to_pdf(
            input_path.read_bytes(),
            nr_ksef=args.nr_ksef,
        )
    except KSeFPdfError as exc:
        parser.exit(1, f"Error: {exc}\n")

    output_path.write_bytes(pdf_bytes)
    parser.exit(0, f"Saved PDF to {output_path}\n")
