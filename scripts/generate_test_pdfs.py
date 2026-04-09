from __future__ import annotations

from pathlib import Path
import sys
import uuid


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ksef_pdf import QrCodeBlock, xml_to_pdf

TEST_DIR = ROOT_DIR / "test"


def main() -> int:
    xml_files = sorted(TEST_DIR.glob("*.xml"))
    if not xml_files:
        print(f"No XML files found in {TEST_DIR}")
        return 1

    generated = 0
    for xml_path in xml_files:
        xml_bytes = xml_path.read_bytes()
        base_name = xml_path.stem
        nr_ksef = base_name

        variants = [
            (
                "qr-in-ksef",
                nr_ksef,
                [
                    QrCodeBlock(
                        title="Sprawdź, czy Twoja faktura znajduje się w KSeF!",
                        payload=_online_payload(base_name),
                        label=str(uuid.uuid4()),
                        info_text=(
                            "Nie możesz zeskanować kodu z obrazka? Kliknij w link weryfikacyjny "
                            "i przejdź do weryfikacji faktury!"
                        ),
                        info_link=_online_payload(base_name),
                    ),
                ],
            ),
            (
                "qr-pending-offline",
                None,
                [
                    QrCodeBlock(
                        title="Sprawdź, czy Twoja faktura znajduje się w KSeF!",
                        payload=_offline_payload(base_name, 1),
                        label="OFFLINE",
                        info_text=(
                            "Nie możesz zeskanować kodu z obrazka? Kliknij w link weryfikacyjny "
                            "i przejdź do weryfikacji faktury!"
                        ),
                        info_link=_offline_payload(base_name, 1),
                    ),
                    QrCodeBlock(
                        title="Zweryfikuj wystawcę faktury",
                        payload=_offline_payload(base_name, 2),
                        label="CERTYFIKAT",
                    ),
                ],
            ),
        ]

        for suffix, variant_nr_ksef, qr_blocks in variants:
            output_path = TEST_DIR / f"{base_name}.{suffix}.pdf"
            pdf_bytes = xml_to_pdf(xml_bytes, nr_ksef=variant_nr_ksef, qr_blocks=qr_blocks)
            output_path.write_bytes(pdf_bytes)
            generated += 1
            print(output_path.relative_to(ROOT_DIR))

    print(f"Generated {generated} PDF files.")
    return 0


def _online_payload(base_name: str) -> str:
    return f"https://qr.ksef.mf.gov.pl/invoice/7792467259/05-04-2026/{base_name}"


def _offline_payload(base_name: str, index: int) -> str:
    return f"offline:{base_name}:{index}"


if __name__ == "__main__":
    raise SystemExit(main())
