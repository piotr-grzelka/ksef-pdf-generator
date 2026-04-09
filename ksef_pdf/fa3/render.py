from __future__ import annotations

from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, StyleSheet1, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)
from reportlab.pdfgen import canvas as pdf_canvas

from .models import Invoice, Party, QrCodeBlock
from ..fonts import FontFamily, register_roboto

SECTION_SPACING = 4 * mm
LINE_TO_TITLE_SPACING = 2 * mm
SUBSECTION_SPACING = 3 * mm
COLUMN_GAP_PERCENT = 4
QR_SIZE = 60 * mm
QR_BORDER = 0
COUNTRY_NAMES = {
    "AF": "Afganistan",
    "AX": "Aland Islands",
    "AL": "Albania",
    "DZ": "Algieria",
    "AD": "Andora",
    "AO": "Angola",
    "AI": "Anguilla",
    "AQ": "Antarktyda",
    "AG": "Antigua i Barbuda",
    "AN": "Antyle Holenderskie",
    "SA": "Arabia Saudyjska",
    "AR": "Argentyna",
    "AM": "Armenia",
    "AW": "Aruba",
    "AU": "Australia",
    "AT": "Austria",
    "AZ": "Azerbejdżan",
    "BS": "Bahamy",
    "BH": "Bahrajn",
    "BD": "Bangladesz",
    "BB": "Barbados",
    "BE": "Belgia",
    "BZ": "Belize",
    "BJ": "Benin",
    "BM": "Bermudy",
    "BT": "Bhutan",
    "BY": "Białoruś",
    "BO": "Boliwia",
    "BQ": "Bonaire, Sint Eustatius i Saba",
    "BA": "Bośnia i Hercegowina",
    "BW": "Botswana",
    "BR": "Brazylia",
    "BN": "Brunei Darussalam",
    "IO": "Brytyjskie Terytorium Oceanu Indyjskiego",
    "BG": "Bułgaria",
    "BF": "Burkina faso",
    "BI": "Burundi",
    "XC": "Ceuta",
    "CL": "Chile",
    "CN": "Chiny",
    "HR": "Chorwacja",
    "CW": "Curaçao",
    "CY": "Cypr",
    "TD": "Czad",
    "ME": "Czarnogóra",
    "DK": "Dania",
    "DM": "Dominika",
    "DO": "Dominikana",
    "DJ": "Dżibuti",
    "EG": "Egipt",
    "EC": "Ekwador",
    "ER": "Erytrea",
    "EE": "Estonia",
    "ET": "Etiopia",
    "FK": "Falklandy",
    "FJ": "Fidżi Republika",
    "PH": "Filipiny",
    "FI": "Finlandia",
    "FR": "Francja",
    "TF": "Francuskie Terytorium Południowe",
    "GA": "Gabon",
    "GM": "Gambia",
    "GH": "Ghana",
    "GI": "Gibraltar",
    "GR": "Grecja",
    "GD": "Grenada",
    "GL": "Grenlandia",
    "GE": "Gruzja",
    "GU": "Guam",
    "GG": "Guernsey",
    "GY": "Gujana",
    "GF": "Gujana Francuska",
    "GP": "Gwadelupa",
    "GT": "Gwatemala",
    "GN": "Gwinea",
    "GQ": "Gwinea Równikowa",
    "GW": "Gwinea Bissau",
    "HT": "Haiti",
    "ES": "Hiszpania",
    "HN": "Honduras",
    "HK": "Hongkong",
    "IN": "Indie",
    "ID": "Indonezja",
    "IQ": "Irak",
    "IR": "Iran",
    "IE": "Irlandia",
    "IS": "Islandia",
    "IL": "Izrael",
    "JM": "Jamajka",
    "JP": "Japonia",
    "YE": "Jemen",
    "JE": "Jersey",
    "JO": "Jordania",
    "KY": "Kajmany",
    "KH": "Kambodża",
    "CM": "Kamerun",
    "CA": "Kanada",
    "QA": "Katar",
    "KZ": "Kazachstan",
    "KE": "Kenia",
    "KG": "Kirgistan",
    "KI": "Kiribati",
    "CO": "Kolumbia",
    "KM": "Komory",
    "CG": "Kongo",
    "CD": "Kongo, Republika Demokratyczna",
    "KP": "Koreańska Republika Ludowo-Demokratyczna",
    "XK": "Kosowo",
    "CR": "Kostaryka",
    "CU": "Kuba",
    "KW": "Kuwejt",
    "LA": "Laos",
    "LS": "Lesotho",
    "LB": "Liban",
    "LR": "Liberia",
    "LY": "Libia",
    "LI": "Liechtenstein",
    "LT": "Litwa",
    "LV": "Łotwa",
    "LU": "Luksemburg",
    "MK": "Macedonia",
    "MG": "Madagaskar",
    "YT": "Majotta",
    "MO": "Makau",
    "MW": "Malawi",
    "MV": "Malediwy",
    "MY": "Malezja",
    "ML": "Mali",
    "MT": "Malta",
    "MP": "Mariany Północne",
    "MA": "Maroko",
    "MQ": "Martynika",
    "MR": "Mauretania",
    "MU": "Mauritius",
    "MX": "Meksyk",
    "XL": "Melilla",
    "FM": "Mikronezja",
    "UM": "Minor",
    "MD": "Mołdowa",
    "MC": "Monako",
    "MN": "Mongolia",
    "MS": "Montserrat",
    "MZ": "Mozambik",
    "MM": "Myanmar (Burma)",
    "NA": "Namibia",
    "NR": "Nauru",
    "NP": "Nepal",
    "NL": "Niderlandy (Holandia)",
    "DE": "Niemcy",
    "NE": "Niger",
    "NG": "Nigeria",
    "NI": "Nikaragua",
    "NU": "Niue",
    "NF": "Norfolk",
    "NO": "Norwegia",
    "NC": "Nowa Kaledonia",
    "NZ": "Nowa Zelandia",
    "PS": "Okupowane Terytorium Palestyny",
    "OM": "Oman",
    "PK": "Pakistan",
    "PW": "Palau",
    "PA": "Panama",
    "PG": "Papua Nowa Gwinea",
    "PY": "Paragwaj",
    "PE": "Peru",
    "PN": "Pitcairn",
    "PF": "Polinezja Francuska",
    "PL": "Polska",
    "GS": "Południowa Georgia i Połud.Wyspy Sandwich",
    "PT": "Portugalia",
    "PR": "Portoryko",
    "CF": "Rep.środkowoafrykańska",
    "CZ": "Republika Czeska",
    "KR": "Republika Korei",
    "ZA": "Republika Południowej Afryki",
    "RE": "Reunion",
    "RU": "Rosja",
    "RO": "Rumunia",
    "RW": "Rwanda",
    "EH": "Sahara Zachodnia",
    "BL": "Saint Barthelemy",
    "KN": "Saint Kitts i Nevis",
    "LC": "Saint Lucia",
    "MF": "Saint Martin",
    "VC": "Saint Vincent i Grenadyny",
    "SV": "Salwador",
    "WS": "Samoa",
    "AS": "Samoa Amerykańskie",
    "SM": "San Marino",
    "SN": "Senegal",
    "RS": "Serbia",
    "SC": "Seszele",
    "SL": "Sierra Leone",
    "SG": "Singapur",
    "SK": "Słowacja",
    "SI": "Słowenia",
    "SO": "Somalia",
    "LK": "Sri Lanka",
    "PM": "Saint Pierre i Miquelon",
    "US": "Stany Zjednoczone Ameryki",
    "SZ": "Suazi",
    "SD": "Sudan",
    "SS": "Sudan Południowy",
    "SR": "Surinam",
    "SJ": "Svalbard i Jan Mayen",
    "SH": "Święta Helena",
    "SY": "Syria",
    "CH": "Szwajcaria",
    "SE": "Szwecja",
    "TJ": "Tadżykistan",
    "TH": "Tajlandia",
    "TW": "Tajwan",
    "TZ": "Tanzania",
    "TG": "Togo",
    "TK": "Tokelau",
    "TO": "Tonga",
    "TT": "Trynidad i Tobago",
    "TN": "Tunezja",
    "TR": "Turcja",
    "TM": "Turkmenistan",
    "TV": "Tuvalu",
    "UG": "Uganda",
    "UA": "Ukraina",
    "UY": "Urugwaj",
    "UZ": "Uzbekistan",
    "VU": "Vanuatu",
    "WF": "Wallis i Futuna",
    "VA": "Watykan",
    "HU": "Węgry",
    "VE": "Wenezuela",
    "GB": "Wielka Brytania",
    "VN": "Wietnam",
    "IT": "Włochy",
    "TL": "Wschodni Timor",
    "CI": "Wybrzeże Kości Słoniowej",
    "BV": "Wyspa Bouveta",
    "CX": "Wyspa Bożego Narodzenia",
    "IM": "Wyspa Man",
    "SX": "Wyspa Sint Maarten (część holenderska wyspy)",
    "CK": "Wyspy Cooka",
    "VI": "Wyspy Dziewicze-USA",
    "VG": "Wyspy Dziewicze-W.B.",
    "HM": "Wyspy Heard i Mcdonald",
    "CC": "Wyspy Kokosowe (Keelinga)",
    "MH": "Wyspy Marshalla",
    "FO": "Wyspy Owcze",
    "SB": "Wyspy Salomona",
    "ST": "Wyspy Świętego Tomasza i Książęca",
    "TC": "Wyspy Turks i Caicos",
    "ZM": "Zambia",
    "CV": "Zielony Przylądek",
    "ZW": "Zimbabwe",
    "AE": "Zjednoczone Emiraty Arabskie",
    "XI": "Zjednoczone Królestwo (Irlandia Północna)",
}


def render_fa3_pdf(invoice: Invoice) -> bytes:
    fonts = register_roboto()
    styles = _build_styles(fonts)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=invoice.details.invoice_number or "Faktura",
        author="ksef_pdf",
    )
    story = [
        _header_table(invoice, styles),
        Spacer(1, SECTION_SPACING),
    ]

    correction = _correction_section(invoice, styles)
    if correction:
        story.extend(
            [
                *correction,
                Spacer(1, SECTION_SPACING),
                HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#d9e2ec"), spaceBefore=0, spaceAfter=0),
                Spacer(1, SECTION_SPACING),
            ]
        )

    story.append(_party_table(invoice.seller, invoice.buyer, styles))

    additional_parties = _additional_parties_section(invoice, styles)
    if additional_parties:
        story.extend([Spacer(1, SECTION_SPACING), *additional_parties])

    story.extend(
        [
            Spacer(1, SECTION_SPACING),
            *_details_section(invoice, styles),
            Spacer(1, SECTION_SPACING),
            *_lines_section(invoice, styles),
            Spacer(1, SECTION_SPACING),
            *_tax_summary_section(invoice, styles),
        ]
    )

    additional_info = _additional_info_section(invoice, styles)
    if additional_info:
        story.extend([Spacer(1, SECTION_SPACING), *additional_info])

    settlement = _settlement_section(invoice, styles)
    if settlement:
        story.extend([Spacer(1, SECTION_SPACING), *settlement])

    if invoice.payment is not None:
        story.extend([Spacer(1, SECTION_SPACING), *_payment_section(invoice, styles)])

    registers = _registers_section(invoice, styles)
    if registers:
        if invoice.payment is not None:
            story.extend([
                Spacer(1, SECTION_SPACING),
                HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#d9e2ec"), spaceBefore=0, spaceAfter=0),
            ])
        story.extend([Spacer(1, SECTION_SPACING), *registers])

    footer_information = _footer_information_section(invoice, styles)
    if footer_information:
        story.extend([Spacer(1, SECTION_SPACING), *footer_information])

    qr_blocks = _qr_blocks(invoice, styles)
    if qr_blocks:
        if registers or footer_information:
            story.extend([
                Spacer(1, SECTION_SPACING),
                HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#d9e2ec"), spaceBefore=0, spaceAfter=0),
            ])
        story.extend([Spacer(1, SECTION_SPACING), *qr_blocks])

    if invoice.system_info:
        story.extend([Spacer(1, SECTION_SPACING), Paragraph(_text(f"Wytworzona w: {invoice.system_info}"), styles["Small"])])

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(*args, fonts=fonts, **kwargs),
    )
    return buffer.getvalue()


def _build_styles(fonts: FontFamily) -> StyleSheet1:
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="KsefTitle",
            parent=styles["Normal"],
            fontName=fonts.bold,
            fontSize=16,
            leading=19,
            textColor=colors.HexColor("#1f2933"),
            spaceAfter=2,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionTitle",
            parent=styles["Normal"],
            fontName=fonts.bold,
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#1f2933"),
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionTitleSpaced",
            parent=styles["SectionTitle"],
            spaceAfter=7,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionTitleRight",
            parent=styles["SectionTitle"],
            alignment=TA_RIGHT,
        )
    )
    styles.add(
        ParagraphStyle(
            name="InvoiceNumberRight",
            parent=styles["SectionTitleRight"],
            fontSize=14,
            leading=16,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Label",
            parent=styles["Normal"],
            fontName=fonts.bold,
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#1f2933"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="LabelRight",
            parent=styles["Label"],
            alignment=TA_RIGHT,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Value",
            parent=styles["Normal"],
            fontName=fonts.regular,
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#1f2933"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="ValueRight",
            parent=styles["Value"],
            alignment=TA_RIGHT,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ValueCenter",
            parent=styles["Value"],
            alignment=TA_CENTER,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ValueStrongRight",
            parent=styles["ValueRight"],
            fontName=fonts.bold,
            fontSize=10,
            leading=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Small",
            parent=styles["Value"],
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#52606d"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="Link",
            parent=styles["Value"],
            textColor=colors.HexColor("#0b69ff"),
        )
    )
    return styles


def _header_table(invoice: Invoice, styles: StyleSheet1) -> Table:
    invoice_number = invoice.details.invoice_number or "-"
    invoice_kind = invoice.details.invoice_kind or "Faktura"
    nr_ksef = invoice.nr_ksef or "-"

    left = [Paragraph('Krajowy System <font color="#d64545">e</font>-Faktur', styles["KsefTitle"])]
    if invoice.header_subtitle:
        left.extend(
            [
                Spacer(1, 1.5 * mm),
                Paragraph(_text(invoice.header_subtitle), styles["Value"]),
            ]
        )
    right = [
        Paragraph("Numer faktury:", styles["LabelRight"]),
        Paragraph(_text(invoice_number), styles["InvoiceNumberRight"]),
        Paragraph(_text(invoice_kind), styles["ValueRight"]),
        *(
            [Paragraph(_text(f"Numer KSeF: {nr_ksef}"), styles["ValueRight"])]
            if invoice.nr_ksef
            else []
        ),
    ]
    table = Table(
        [
            [left, ""],
            ["", right],
        ],
        colWidths=["50%", "50%"],
    )
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("SPAN", (0, 0), (-1, 0)),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
                ("ALIGN", (1, 1), (1, 1), "RIGHT"),
                ("LINEBELOW", (0, 1), (-1, 1), 0.75, colors.HexColor("#d9e2ec")),
            ]
        )
    )
    return table


def _party_table(seller: Party | None, buyer: Party | None, styles: StyleSheet1) -> Table:
    seller_block = _party_block(seller, styles)
    buyer_block = _party_block(buyer, styles)

    table = _two_column_layout(seller_block, buyer_block)
    table.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def _correction_section(invoice: Invoice, styles: StyleSheet1) -> list:
    if invoice.correction_data is None:
        return []

    left = [Paragraph("Dane faktury korygowanej", styles["SectionTitleSpaced"])]
    if invoice.correction_data.reason:
        left.append(
            _labeled_paragraph(
                "Przyczyna korekty dla faktur korygujących",
                invoice.correction_data.reason,
                styles,
            )
        )
    if invoice.correction_data.correction_type:
        left.append(
            _labeled_paragraph(
                "Typ skutku korekty",
                invoice.correction_data.correction_type,
                styles,
            )
        )

    right: list = []
    for index, reference in enumerate(invoice.correction_data.corrected_invoice_references, start=1):
        title = "Dane identyfikacyjne faktury korygowanej"
        if len(invoice.correction_data.corrected_invoice_references) > 1:
            title = f"{title} {index}"
        right.append(Paragraph(title, styles["SectionTitleSpaced"]))
        if reference.issue_date:
            right.append(
                _labeled_paragraph(
                    "Data wystawienia faktury, której dotyczy faktura korygująca",
                    _format_date(reference.issue_date),
                    styles,
                )
            )
        if reference.invoice_number:
            right.append(_labeled_paragraph("Numer faktury korygowanej", reference.invoice_number, styles))
        if reference.ksef_number:
            right.append(_labeled_paragraph("Numer KSeF faktury korygowanej", reference.ksef_number, styles))

    columns = _two_column_layout(left or "", right or "")
    columns.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return [columns]


def _party_block(party: Party | None, styles: StyleSheet1) -> list[Paragraph]:
    if party is None:
        return [Paragraph("Brak danych", styles["Value"])]

    lines = [Paragraph(party.role_label, styles["SectionTitleSpaced"])]
    for value in [
        party.name,
        f"NIP: {party.tax_id}" if party.tax_id else None,
    ]:
        if value:
            lines.append(Paragraph(_text(value), styles["Value"]))

    address_values = [
        party.address_line_1,
        party.address_line_2,
        _country_name(party.country_code) if party.country_code else None,
    ]
    if any(address_values):
        lines.append(Spacer(1, 2 * mm))
        lines.append(Paragraph("Adres", styles["Label"]))
        for value in address_values:
            if value:
                lines.append(Paragraph(_text(value), styles["Value"]))

    contact_values = [
        f"E-mail: {party.email}" if party.email else None,
        f"Telefon: {party.phone}" if party.phone else None,
        f"Numer klienta: {party.customer_number}" if party.customer_number else None,
    ]
    if any(contact_values):
        lines.append(Spacer(1, 2 * mm))
        lines.append(Paragraph("Dane kontaktowe", styles["Label"]))
        for value in contact_values:
            if value:
                lines.append(Paragraph(_text(value), styles["Value"]))

    if party.jst_member is not None:
        lines.append(Spacer(1, 2 * mm))
        lines.append(
            Paragraph(
                _text(f"Faktura dotyczy jednostki podrzędnej JST: {'TAK' if party.jst_member else 'NIE'}"),
                styles["Value"],
            )
        )

    if party.gv_member is not None:
        lines.append(
            Paragraph(
                _text(f"Faktura dotyczy członka grupy GV: {'TAK' if party.gv_member else 'NIE'}"),
                styles["Value"],
            )
        )
    return lines


def _additional_parties_section(invoice: Invoice, styles: StyleSheet1) -> list:
    if not invoice.additional_parties:
        return []

    content: list = []
    for index, party in enumerate(invoice.additional_parties):
        if index:
            content.append(Spacer(1, SUBSECTION_SPACING))
        content.append(_additional_party_table(party, styles))
    return content


def _additional_party_table(party, styles: StyleSheet1) -> Table:
    left = [Paragraph(party.title, styles["SectionTitleSpaced"])]
    for value in [
        f"NIP: {party.tax_id}" if party.tax_id else None,
        "Brak identyfikatora" if party.no_identifier else None,
        party.name,
        f"Numer EORI: {party.eori}" if party.eori else None,
        f"Rola: {party.role}" if party.role else None,
        f"Rola inna: {party.role_other}" if party.role_other else None,
        f"Udział: {party.share}" if party.share else None,
    ]:
        if value:
            left.append(Paragraph(_text(value), styles["Value"]))

    right = []
    for value in [
        "Adres" if party.address_line_1 or party.address_line_2 or party.country_code else None,
        party.address_line_1,
        party.address_line_2,
        _country_name(party.country_code) if party.country_code else None,
        f"E-mail: {party.email}" if party.email else None,
        f"Telefon: {party.phone}" if party.phone else None,
        f"Nr klienta: {party.customer_number}" if party.customer_number else None,
    ]:
        if value:
            style = styles["Label"] if value == "Adres" else styles["Value"]
            right.append(Paragraph(_text(value), style))

    table = Table([[left, right]], colWidths=["50%", "50%"], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 0.75, colors.HexColor("#d9e2ec")),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def _details_section(invoice: Invoice, styles: StyleSheet1) -> list:
    sale_date_label = (
        "Data otrzymania zapłaty"
        if invoice.details.invoice_kind_code in {"ZAL", "KOR_ZAL"}
        else "Data dokonania lub zakończenia dostawy towarów lub wykonania usługi"
    )
    primary_rows = [
        (
            "Data wystawienia, z zastrzeżeniem art. 106na ust. 1 ustawy",
            _format_date(invoice.details.issue_date),
        ),
        ("Miejsce wystawienia", _safe_value(invoice.details.issue_place)),
        ("Okres, którego dotyczy rabat", _safe_value(invoice.details.correction_period)),
        (sale_date_label, _format_date(invoice.details.sale_date)),
        ("Kod waluty", _safe_value(invoice.details.currency)),
        ("Procedura One Stop Shop", "Tak" if invoice.details.has_oss_procedure else "-"),
    ]
    secondary_rows = [
        (
            "Data dokonania lub zakończenia dostawy towarów lub wykonania usługi: od",
            _format_date(invoice.details.sale_date_from),
        ),
        (
            "Data dokonania lub zakończenia dostawy towarów lub wykonania usługi: do",
            _format_date(invoice.details.sale_date_to),
        ),
        (
            "Kurs waluty wspólny dla wszystkich wierszy faktury",
            _format_rate(invoice.details.common_exchange_rate),
        ),
    ]
    left_column = []
    right_column = []

    visible_primary = [(label, value) for label, value in primary_rows if value not in {"-", "", None}]
    for index, (label, value) in enumerate(visible_primary):
        target = left_column if index % 2 == 0 else right_column
        target.append(_labeled_paragraph(label, value, styles))

    visible_secondary = [(label, value) for label, value in secondary_rows if value not in {"-", "", None}]
    for index, (label, value) in enumerate(visible_secondary):
        target = left_column if index % 2 == 0 else right_column
        target.append(_labeled_paragraph(label, value, styles))

    columns = _two_column_layout(left_column, right_column)
    columns.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    content = [
        *_section_header("Szczegóły", styles),
        columns,
    ]
    advance_tables = _details_advance_tables(invoice, styles)
    if advance_tables:
        content.extend([Spacer(1, SUBSECTION_SPACING), *advance_tables])
    return content


def _lines_section(invoice: Invoice, styles: StyleSheet1) -> list:
    return [
        HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#d9e2ec"), spaceBefore=0, spaceAfter=0),
        Spacer(1, LINE_TO_TITLE_SPACING),
        Paragraph("Pozycje", styles["SectionTitleSpaced"]),
        Paragraph(_text(f"Faktura wystawiona w walucie {_safe_value(invoice.details.currency)}"), styles["Value"]),
        Spacer(1, 2 * mm),
        _lines_table(invoice, styles),
        *_line_indexes_section(invoice, styles),
        Spacer(1, 3 * mm),
        Paragraph(_text(_total_due_text(invoice)), styles["ValueStrongRight"]),
    ]


def _lines_table(invoice: Invoice, styles: StyleSheet1) -> Table:
    column_defs = [
        ("Lp.", "number", "text", 6),
        ("Nazwa towaru lub usługi", "name", "text", 28),
        ("Cena jedn. netto", "unit_price_net", "money", 12),
        ("Cena jedn. brutto", "unit_price_gross", "money", 12),
        ("Ilość", "quantity", "decimal", 8),
        ("Miara", "unit", "text", 8),
        ("Rabat", "discount", "money", 10),
        ("Stawka podatku", "tax_rate", "text", 10),
        ("Wartość sprzedaży netto", "net_value", "money", 12),
        ("Wartość sprzedaży brutto", "gross_value", "money", 12),
        ("Wartość sprzedaży vat", "vat_value", "money", 12),
        ("Data dostawy / wykonania", "delivery_date", "date", 14),
        ("Stan przed", "state_before", "boolean", 10),
    ]
    visible_defs = [
        column_def
        for column_def in column_defs
        if column_def[1] in {"number", "name", "quantity", "unit", "tax_rate"}
        or any(getattr(line, column_def[1]) is not None and getattr(line, column_def[1]) != "" for line in invoice.lines)
    ]

    data = [[Paragraph(label, styles["Label"]) for label, _, _, _ in visible_defs]]

    for line in invoice.lines:
        row = []
        for _, field_name, field_type, _ in visible_defs:
            value = getattr(line, field_name)
            if field_type == "money":
                row.append(Paragraph(_text(_format_decimal(value)), styles["ValueRight"]))
            elif field_type == "decimal":
                row.append(Paragraph(_text(_format_decimal(value)), styles["ValueRight"]))
            elif field_type == "date":
                row.append(Paragraph(_text(_format_date(value)), styles["Value"]))
            elif field_type == "boolean":
                row.append(Paragraph(_text("TAK" if value else ""), styles["Value"]))
            else:
                row.append(Paragraph(_text(_safe_value(value)), styles["Value"]))
        data.append(row)

    table = Table(
        data,
        colWidths=_percent_widths([width for _, _, _, width in visible_defs]),
        repeatRows=1,
        hAlign="LEFT",
    )
    table.setStyle(_box_table_style(with_header=False, dense=True))
    return table


def _line_indexes_section(invoice: Invoice, styles: StyleSheet1) -> list:
    indexed_lines = [line for line in invoice.lines if line.index_code]
    if not indexed_lines:
        return []

    data = [[
        Paragraph("Lp.", styles["Label"]),
        Paragraph("Indeks", styles["Label"]),
    ]]
    for line in indexed_lines:
        data.append(
            [
                Paragraph(_text(_safe_value(line.number)), styles["Value"]),
                Paragraph(_text(_safe_value(line.index_code)), styles["Value"]),
            ]
        )

    table = Table(
        data,
        colWidths=["8%", "24%"],
        repeatRows=1,
        hAlign="LEFT",
    )
    table.setStyle(_box_table_style(with_header=False, dense=True))
    return [Spacer(1, SUBSECTION_SPACING), table]


def _tax_summary_section(invoice: Invoice, styles: StyleSheet1) -> list:
    if not invoice.tax_summary:
        return []

    has_net = any(row.net is not None for row in invoice.tax_summary)
    has_tax = any(row.tax is not None for row in invoice.tax_summary)
    has_gross = any(row.gross is not None for row in invoice.tax_summary)
    has_tax_pln = any(row.tax_pln is not None for row in invoice.tax_summary)

    headers = [
        Paragraph("Lp.", styles["Label"]),
        Paragraph("Stawka podatku", styles["Label"]),
    ]
    width_ratios = [7, 31]

    if has_net:
        headers.append(Paragraph("Kwota netto", styles["Label"]))
        width_ratios.append(16)
    if has_tax:
        headers.append(Paragraph("Kwota podatku", styles["Label"]))
        width_ratios.append(16)
    if has_gross:
        headers.append(Paragraph("Kwota brutto", styles["Label"]))
        width_ratios.append(16)
    if has_tax_pln:
        headers.append(Paragraph("Kwota podatku PLN", styles["Label"]))
        width_ratios.append(14)

    data = [headers]
    for row in invoice.tax_summary:
        table_row = [
            Paragraph(_text(str(row.no)), styles["Value"]),
            Paragraph(_text(row.tax_rate_label), styles["Value"]),
        ]
        if has_net:
            table_row.append(Paragraph(_text(_format_money(row.net, invoice.details.currency)), styles["ValueRight"]))
        if has_tax:
            table_row.append(Paragraph(_text(_format_money(row.tax, invoice.details.currency)), styles["ValueRight"]))
        if has_gross:
            table_row.append(Paragraph(_text(_format_money(row.gross, invoice.details.currency)), styles["ValueRight"]))
        if has_tax_pln:
            table_row.append(Paragraph(_text(_format_money(row.tax_pln, "PLN")), styles["ValueRight"]))
        data.append(table_row)

    table = Table(data, colWidths=_percent_widths(width_ratios), repeatRows=1, hAlign="LEFT")
    table.setStyle(_box_table_style(with_header=False, dense=True))

    return [
        Paragraph("Podsumowanie stawek podatku", styles["SectionTitleSpaced"]),
        table,
    ]


def _settlement_section(invoice: Invoice, styles: StyleSheet1) -> list:
    if invoice.settlement is None:
        return []

    content: list = [*_section_header("Rozliczenie", styles)]

    if invoice.settlement.charges:
        data = [[
            Paragraph("Powód obciążenia", styles["Label"]),
            Paragraph("Kwota", styles["Label"]),
        ]]
        for charge in invoice.settlement.charges:
            data.append(
                [
                    Paragraph(_text(_safe_value(charge.reason)), styles["Value"]),
                    Paragraph(
                        _text(_format_money(charge.amount, invoice.details.currency)),
                        styles["ValueRight"],
                    ),
                ]
            )

        table = Table(
            data,
            colWidths=["78%", "22%"],
            repeatRows=1,
            hAlign="LEFT",
        )
        table.setStyle(_box_table_style(with_header=False, dense=True))
        content.extend(
            [
                Paragraph("Obciążenia", styles["Label"]),
                table,
            ]
        )
        if invoice.settlement.charges_total is not None:
            content.extend(
                [
                    Spacer(1, 2 * mm),
                    Paragraph(
                        _text(f"Suma kwot obciążenia: {_format_money(invoice.settlement.charges_total, invoice.details.currency)}"),
                        styles["ValueRight"],
                    ),
                ]
            )

    if invoice.settlement.amount_due is not None:
        content.extend(
            [
                Spacer(1, 3 * mm),
                Paragraph(
                    _text(f"Do zapłaty: {_format_money(invoice.settlement.amount_due, invoice.details.currency)}"),
                    styles["ValueStrongRight"],
                ),
            ]
        )

    return content


def _payment_section(invoice: Invoice, styles: StyleSheet1) -> list:
    assert invoice.payment is not None
    payment = invoice.payment
    rows: list[tuple[str, str]] = [
        ["Informacja o płatności", payment.status],
    ]
    if payment.status_detail:
        rows.append(["Informacja o płatności (kontynuacja)", payment.status_detail])
    if payment.paid_date:
        rows.append(["Data zapłaty", _format_date(payment.paid_date)])
    if payment.payment_method:
        rows.append(["Forma płatności", payment.payment_method])
    if payment.payment_description and payment.payment_method == "Płatność inna":
        rows.append(["Opis płatności innej", payment.payment_description])
    if payment.ip_ksef:
        rows.append(["Identyfikator płatności Krajowego Systemu e-Faktur", payment.ip_ksef])

    content: list = [*_section_header("Płatność", styles)]
    for label, value in rows:
        content.append(_labeled_paragraph(label, value, styles))

    side_by_side = _payment_auxiliary_tables(payment, invoice, styles)
    if side_by_side:
        content.extend([Spacer(1, SUBSECTION_SPACING), side_by_side])

    if payment.payment_link:
        content.extend(
            [
                Spacer(1, SUBSECTION_SPACING),
                Paragraph(_text("Link do płatności bezgotówkowej:"), styles["Label"]),
                Paragraph(f'<link href="{_text(payment.payment_link)}">{_text(payment.payment_link)}</link>', styles["Link"]),
            ]
        )

    if payment.bank_accounts:
        for row in _chunked(payment.bank_accounts, 2):
            left = _bank_account_table(row[0], styles)
            right = _bank_account_table(row[1], styles) if len(row) > 1 else []
            row_table = _two_column_layout(left, right)
            row_table.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ]
                )
            )
            content.extend([Spacer(1, SUBSECTION_SPACING), row_table])

    if payment.discount:
        content.extend(
            [
                Spacer(1, SUBSECTION_SPACING),
                Paragraph("Skonto", styles["SectionTitle"]),
                *(
                    [Paragraph(f"<b>Warunki skonta:</b> {_text(payment.discount.terms)}", styles["Value"])]
                    if payment.discount.terms
                    else []
                ),
                *(
                    [Paragraph(f"<b>Wysokość skonta:</b> {_text(payment.discount.value)}", styles["Value"])]
                    if payment.discount.value
                    else []
                ),
            ]
        )

    return content


def _additional_info_section(invoice: Invoice, styles: StyleSheet1) -> list:
    descriptions = invoice.details.additional_descriptions
    if not descriptions:
        return []

    data = [[
        Paragraph("Lp.", styles["Label"]),
        Paragraph("Rodzaj informacji", styles["Label"]),
        Paragraph("Treść informacji", styles["Label"]),
    ]]

    for index, item in enumerate(descriptions, start=1):
        data.append(
            [
                Paragraph(str(index), styles["Value"]),
                Paragraph(_text(_safe_value(item.key)), styles["Value"]),
                Paragraph(_text(_safe_value(item.value)), styles["Value"]),
            ]
        )

    table = Table(
        data,
        colWidths=["8%", "24%", "68%"],
        repeatRows=1,
        hAlign="LEFT",
    )
    table.setStyle(_box_table_style(with_header=False, dense=True))

    return [
        Paragraph("Dodatkowe informacje", styles["SectionTitleSpaced"]),
        Paragraph("Dodatkowy opis", styles["Label"]),
        table,
    ]


def _registers_section(invoice: Invoice, styles: StyleSheet1) -> list:
    if not invoice.registers:
        return []

    columns = [
        ("Pełna nazwa", "full_name", 34),
        ("KRS", "krs", 18),
        ("REGON", "regon", 24),
        ("BDO", "bdo", 24),
    ]
    visible_columns = [
        (label, attr, width)
        for label, attr, width in columns
        if any(getattr(record, attr) for record in invoice.registers)
    ]
    if not visible_columns:
        return []

    data = [[Paragraph(label, styles["Label"]) for label, _, _ in visible_columns]]
    for record in invoice.registers:
        data.append(
            [
                Paragraph(_text(_safe_value(getattr(record, attr))), styles["Value"])
                for _, attr, _ in visible_columns
            ]
        )

    table = Table(
        data,
        colWidths=_percent_widths([width for _, _, width in visible_columns]),
        repeatRows=1,
        hAlign="LEFT",
    )
    table.setStyle(_box_table_style(with_header=False, dense=True))

    return [
        Paragraph("Rejestry", styles["SectionTitle"]),
        table,
    ]


def _footer_information_section(invoice: Invoice, styles: StyleSheet1) -> list:
    rows = [item for item in invoice.footer_information if item.invoice_footer]
    if not rows:
        return []

    data = [[Paragraph("Stopka faktury", styles["Label"])]]
    for item in rows:
        data.append([Paragraph(_text(_safe_value(item.invoice_footer)), styles["Value"])])

    table = Table(
        data,
        colWidths=["100%"],
        repeatRows=1,
        hAlign="LEFT",
    )
    table.setStyle(_box_table_style(with_header=False, dense=True))

    return [
        Paragraph("Pozostałe informacje", styles["SectionTitle"]),
        table,
    ]


def _payment_auxiliary_tables(payment, invoice: Invoice, styles: StyleSheet1):
    partial_table = _partial_payments_table(payment, invoice, styles)
    terms_table = _payment_terms_table(payment, styles)
    if partial_table and terms_table:
        table = _two_column_layout(partial_table, terms_table)
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        return table
    return partial_table or terms_table


def _payment_terms_table(payment, styles: StyleSheet1):
    if not payment.payment_terms:
        return None
    data = [[Paragraph("Termin płatności", styles["Label"]), Paragraph("Opis płatności", styles["Label"])]]
    for item in payment.payment_terms:
        data.append(
            [
                Paragraph(_text(_format_date(item.due_date)), styles["Value"]),
                Paragraph(_text(_safe_value(item.description)), styles["Value"]),
            ]
        )
    table = Table(data, colWidths=["40%", "60%"], repeatRows=1, hAlign="LEFT")
    table.setStyle(_box_table_style(with_header=False, dense=True))
    return table


def _partial_payments_table(payment, invoice: Invoice, styles: StyleSheet1):
    if not payment.partial_payments:
        return None
    data = [[
        Paragraph("Data zapłaty częściowej", styles["Label"]),
        Paragraph("Kwota zapłaty częściowej", styles["Label"]),
        Paragraph("Forma płatności", styles["Label"]),
    ]]
    for item in payment.partial_payments:
        method_or_description = item.payment_description if item.payment_method == "Płatność inna" else item.payment_method
        data.append(
            [
                Paragraph(_text(_format_date(item.paid_date)), styles["Value"]),
                Paragraph(_text(_format_money(item.amount, invoice.details.currency)), styles["ValueRight"]),
                Paragraph(_text(_safe_value(method_or_description)), styles["Value"]),
            ]
        )
    table = Table(data, colWidths=["31%", "31%", "38%"], repeatRows=1, hAlign="LEFT")
    table.setStyle(_box_table_style(with_header=False, dense=True))
    return table


def _bank_account_table(account, styles: StyleSheet1) -> Table:
    data = []
    rows = [
        ("Pełny numer rachunku", account.number),
        ("Kod SWIFT", account.swift),
        ("Rachunek własny banku", account.own_bank_account_type),
        ("Nazwa banku", account.bank_name),
        ("Opis rachunku", account.description),
    ]
    for label, value in rows:
        if value:
            data.append([Paragraph(_text(label), styles["Label"]), Paragraph(_text(value), styles["Value"])])
    table = Table(data, colWidths=["34%", "66%"], hAlign="LEFT")
    table.setStyle(_box_table_style(with_header=False, dense=True, header_background=False))
    return [Paragraph(_text(account.title), styles["SectionTitle"]), table]


def _details_advance_tables(invoice: Invoice, styles: StyleSheet1) -> list:
    content: list = []
    if invoice.details.advance_payments:
        content.append(Paragraph("Zaliczki częściowe", styles["SectionTitle"]))
        data = [[
            Paragraph("Data otrzymania płatności", styles["Label"]),
            Paragraph("Kwota płatności", styles["Label"]),
            Paragraph("Kurs waluty", styles["Label"]),
        ]]
        for item in invoice.details.advance_payments:
            data.append(
                [
                    Paragraph(_text(_format_date(item.received_date)), styles["Value"]),
                    Paragraph(_text(_format_money(item.amount, invoice.details.currency)), styles["ValueRight"]),
                    Paragraph(_text(_format_rate(item.exchange_rate)), styles["ValueRight"]),
                ]
            )
        table = Table(data, colWidths=["34%", "33%", "33%"], repeatRows=1, hAlign="LEFT")
        table.setStyle(_box_table_style(with_header=False, dense=True))
        content.append(table)

    if invoice.details.advance_invoice_references:
        if content:
            content.append(Spacer(1, SUBSECTION_SPACING))
        content.append(Paragraph("Wcześniejsze faktury zaliczkowe", styles["SectionTitle"]))
        data = [[Paragraph("Numery wcześniejszych faktur zaliczkowych", styles["Label"])]]
        for item in invoice.details.advance_invoice_references:
            if item.number:
                data.append([Paragraph(_text(item.number), styles["Value"])])
        table = Table(data, colWidths=["100%"], repeatRows=1, hAlign="LEFT")
        table.setStyle(_box_table_style(with_header=False, dense=True))
        content.append(table)

    return content


def _qr_blocks(invoice: Invoice, styles: StyleSheet1) -> list:
    if not invoice.qr_blocks:
        return []

    content: list = []
    for index, qr_block in enumerate(invoice.qr_blocks):
        if index:
            content.append(Spacer(1, SECTION_SPACING))
        content.append(KeepTogether(_qr_block(qr_block, styles)))
    return content


def _qr_block(block: QrCodeBlock, styles: StyleSheet1) -> list:
    left = [_build_qr_drawing(block.payload)]
    if block.label:
        left.append(Spacer(1, 2 * mm))
        left.append(Paragraph(_text(block.label), styles["ValueCenter"]))

    right = []
    if block.info_text:
        right.append(Paragraph(_text(block.info_text), styles["Value"]))
    if block.info_link:
        if right:
            right.append(Spacer(1, 2 * mm))
        safe_link = escape(_text(block.info_link))
        right.append(Paragraph(f'<link href="{safe_link}">{safe_link}</link>', styles["Link"]))

    columns = _two_column_layout(left, right or "", left_width=180)
    columns.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return [
        Paragraph(_text(block.title), styles["SectionTitle"]),
        Spacer(1, 2 * mm),
        columns,
    ]


def _build_qr_drawing(payload: str) -> Drawing:
    qr = QrCodeWidget(payload)
    qr.barBorder = QR_BORDER
    x1, y1, x2, y2 = qr.getBounds()
    width = x2 - x1
    height = y2 - y1
    drawing = Drawing(QR_SIZE, QR_SIZE, transform=[QR_SIZE / width, 0, 0, QR_SIZE / height, 0, 0])
    drawing.hAlign = "CENTER"
    drawing.add(qr)
    return drawing


def _box_table_style(with_header: bool, dense: bool = False, header_background: bool = True) -> TableStyle:
    top_padding = 5 if dense else 6
    bottom_padding = 4 if dense else 6
    commands = [
        ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#d9e2ec")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d9e2ec")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), top_padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), bottom_padding),
    ]
    if with_header:
        commands.extend(
            [
                ("SPAN", (0, 0), (-1, 0)),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8fafc")),
            ]
        )
    elif header_background:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8fafc")))
    return TableStyle(commands)


class _NumberedCanvas(pdf_canvas.Canvas):
    def __init__(self, *args, fonts: FontFamily, **kwargs):
        super().__init__(*args, **kwargs)
        self._fonts = fonts
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        page_count = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            _draw_page_footer(self, self._fonts, page_count)
            super().showPage()
        super().save()


def _draw_page_footer(canvas, fonts: FontFamily, page_count: int) -> None:
    canvas.saveState()
    canvas.setFont(fonts.regular, 7)
    canvas.setFillColor(colors.HexColor("#52606d"))
    canvas.drawRightString(A4[0] - 12 * mm, 10 * mm, f"{canvas.getPageNumber()} z {page_count}")
    canvas.restoreState()


def _safe_value(value: str | None) -> str:
    return value or "-"


def _country_name(value: str | None) -> str:
    if not value:
        return "-"
    return COUNTRY_NAMES.get(value, value)


def _total_due_text(invoice: Invoice) -> str:
    total_due = next((row.value for row in invoice.summary if row.label == "Kwota należności ogółem"), None)
    return f"Kwota należności ogółem: {_format_money(total_due, invoice.details.currency)}"


def _format_decimal(value: Decimal | None) -> str:
    if value is None:
        return "-"
    normalized = format(value.normalize(), "f")
    if "." in normalized:
        normalized = normalized.rstrip("0").rstrip(".")
    return normalized.replace(".", ",")


def _format_money(value: Decimal | None, currency: str | None) -> str:
    if value is None:
        return "-"
    amount = f"{value:.2f}".replace(".", ",")
    return f"{amount} {currency}".strip()


def _format_rate(value: Decimal | None) -> str:
    if value is None:
        return "-"
    return f"{value:.6f}".replace(".", ",")


def _format_date(value: str | None) -> str:
    if not value:
        return "-"
    try:
        text = value.strip()
        if "T" in text:
            date_part = text.split("T", 1)[0]
        else:
            date_part = text
        year, month, day = date_part.split("-")
        return f"{day}.{month}.{year}"
    except ValueError:
        return value


def _labeled_paragraph(label: str, value: str, styles: StyleSheet1) -> Paragraph:
    text = f"<b>{_text(label)}:</b> {_text(value)}"
    return Paragraph(text, styles["Value"])


def _section_header(title: str, styles: StyleSheet1) -> list:
    return [
        HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#d9e2ec"), spaceBefore=8, spaceAfter=0),
        Spacer(1, LINE_TO_TITLE_SPACING),
        Paragraph(title, styles["SectionTitleSpaced"]),
    ]


def _text(value: str) -> str:
    return escape(value)


def _percent_widths(width_ratios: list[int]) -> list[str]:
    total = sum(width_ratios)
    widths = [f"{(ratio / total) * 100:.4f}%" for ratio in width_ratios]
    return widths


def _chunked(items: list, size: int) -> list[list]:
    return [items[index:index + size] for index in range(0, len(items), size)]


def _two_column_layout(left, right, left_width=None, right_width=None) -> Table:

    if left_width is not None:
        right_width = '*'
    elif right_width is not None:
        left_width = '*'
    else:
        side_width = (100 - COLUMN_GAP_PERCENT) / 2
        left_width, right_width = f"{side_width}%", f"{side_width}%"

    return Table(
        [[left, "", right]],
        colWidths=[left_width, f"{COLUMN_GAP_PERCENT}%", right_width],
        hAlign="LEFT",
    )
