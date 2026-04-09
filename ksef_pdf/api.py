from __future__ import annotations

from .exceptions import UnsupportedDocumentError
from .fa3.models import QrCodeBlock
from .fa3 import parse_fa3_invoice, render_fa3_pdf
from .xml_parser import XmlInput, child_text, find_child, parse_xml


def xml_to_pdf(
    xml: XmlInput,
    *,
    nr_ksef: str | None = None,
    header_subtitle: str | None = None,
    qr_blocks: list[QrCodeBlock] | None = None,
) -> bytes:
    root = parse_xml(xml)
    header = find_child(root, "Naglowek")
    form_code = find_child(header, "KodFormularza")
    schema_code = form_code.attrib.get("kodSystemowy", "") if form_code is not None else child_text(header, "KodFormularza")

    if schema_code == "FA (3)":
        invoice = parse_fa3_invoice(
            root,
            nr_ksef=nr_ksef,
            header_subtitle=header_subtitle,
            qr_blocks=qr_blocks,
        )
        return render_fa3_pdf(invoice)

    raise UnsupportedDocumentError(f"Unsupported document type: {schema_code or 'unknown'}")
