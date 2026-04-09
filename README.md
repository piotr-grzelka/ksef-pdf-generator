# ksef-pdf-generator

Biblioteka Python do generowania PDF z XML KSeF.

Aktualnie obsługiwany format:
- `FA (3)`

Publiczne API:
- `xml_to_pdf(xml: str | bytes | file-like, *, nr_ksef: str | None = None, header_subtitle: str | None = None, qr_blocks: list[QrCodeBlock] | None = None) -> bytes`

## Instalacja

W innej aplikacji, np. Django, najprościej dodać bibliotekę jako zależność z lokalnej ścieżki albo z repo.

Przykład z publicznego repo GitHub:

```bash
pip install git+https://github.com/piotr-grzelka/ksef-pdf-generator.git
```

Przykład lokalnie:

```bash
pip install /sciezka/do/ksef-pdf-generator
```

Przykład z `requirements.txt`:

```txt
git+https://github.com/piotr-grzelka/ksef-pdf-generator.git
```

Przykład z `requirements.txt` dla lokalnej ścieżki:

```txt
ksef-pdf-generator @ file:///sciezka/do/ksef-pdf-generator
```

## Użycie w Django

Przykładowy widok, który bierze XML z dysku i zwraca wygenerowany PDF:

```python
from pathlib import Path

from django.http import HttpResponse

from ksef_pdf import xml_to_pdf


def invoice_pdf_view(request):
    xml_bytes = Path("/path/to/invoice.xml").read_bytes()
    pdf_bytes = xml_to_pdf(
        xml_bytes,
        nr_ksef="7792467259-20260405-A298CDC00003-F4",
        header_subtitle="DUPLIKAT / egzemplarz testowy",
    )

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = 'inline; filename="invoice.pdf"'
    return response
```

Jeśli XML masz już w bazie albo w `FileField`, wystarczy przekazać `bytes`:

```python
pdf_bytes = xml_to_pdf(instance.invoice_xml)
```

## QR

Jeśli chcesz dołożyć kody QR do renderu, przekaż listę `QrCodeBlock`:

```python
from ksef_pdf import QrCodeBlock, xml_to_pdf


pdf_bytes = xml_to_pdf(
    xml_bytes,
    nr_ksef="7792467259-20260405-A298CDC00003-F4",
    header_subtitle="DUPLIKAT / egzemplarz testowy",
    qr_blocks=[
        QrCodeBlock(
            title="Sprawdź, czy Twoja faktura znajduje się w KSeF!",
            payload="https://example.com/verify",
            label="7792467259-20260405-A298CDC00003-F4",
            info_text="Nie możesz zeskanować kodu z obrazka? Kliknij w link weryfikacyjny i przejdź do weryfikacji faktury!",
            info_link="https://example.com/verify",
        ),
    ],
)
```

`header_subtitle` pozwala wstawić dowolny tekst pod nagłówkiem `Krajowy System e-Faktur`, np. `DUPLIKAT`, `WERSJA TESTOWA` albo własny opis biznesowy.

## CLI

Bibliotekę można też uruchamiać z linii poleceń:

```bash
ksef-pdf input.xml -o output.pdf
```
