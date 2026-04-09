from __future__ import annotations

from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree as ET

from .models import (
    AdditionalParty,
    AdditionalDescription,
    AdvanceInvoiceReference,
    AdvancePayment,
    BankAccount,
    CorrectedInvoiceReference,
    CorrectionData,
    Discount,
    FooterInformation,
    Invoice,
    InvoiceDetails,
    InvoiceLine,
    PartialPayment,
    Party,
    Payment,
    PaymentTerm,
    QrCodeBlock,
    RegistryRecord,
    Settlement,
    SettlementCharge,
    SummaryRow,
    TaxSummaryRow,
)
from ..exceptions import UnsupportedDocumentError
from ..xml_parser import child_text, find_child, find_children

PAYMENT_METHODS = {
    "1": "Gotówka",
    "2": "Karta",
    "3": "Bon",
    "4": "Czek",
    "5": "Kredyt",
    "6": "Przelew",
    "7": "Mobilna",
}

OWN_BANK_ACCOUNT_TYPES = {
    "1": "Rachunek banku lub rachunek SKOK do rozliczeń nabywanych wierzytelności pieniężnych",
    "2": "Rachunek banku lub rachunek SKOK do pobrania należności i przekazania ich dostawcy",
    "3": "Rachunek banku lub rachunek SKOK prowadzony w ramach gospodarki własnej",
}

INVOICE_KIND_LABELS = {
    "VAT": "Faktura podstawowa",
    "ZAL": "Faktura zaliczkowa",
    "ROZ": "Faktura rozliczeniowa",
    "KOR_ROZ": "Faktura korygująca rozliczeniową",
    "KOR_ZAL": "Faktura korygująca zaliczkową",
    "KOR": "Faktura korygująca",
    "UPR": "Faktura uproszczona",
}

CORRECTION_TYPE_LABELS = {
    "1": "Korekta skutkująca w dacie ujęcia faktury pierwotnej",
    "2": "Korekta skutkująca w dacie wystawienia faktury korygującej",
    "3": "Korekta skutkująca w dacie innej, w tym gdy dla różnych pozycji faktury korygującej daty te są różne",
}

ADDITIONAL_PARTY_ROLE_LABELS = {
    "1": "Faktor",
    "2": "Odbiorca",
    "3": "Podmiot pierwotny",
    "4": "Dodatkowy nabywca",
    "5": "Wystawca faktury",
    "6": "Dokonujący płatności",
    "7": "Jednostka samorządu terytorialnego - wystawca",
    "8": "Jednostka samorządu terytorialnego - odbiorca",
    "9": "Członek grupy VAT - wystawca",
    "10": "Członek grupy VAT - odbiorca",
    "11": "Pracownik",
}


def parse_fa3_invoice(
    root: ET.Element,
    nr_ksef: str | None = None,
    header_subtitle: str | None = None,
    qr_blocks: list[QrCodeBlock] | None = None,
) -> Invoice:
    header = find_child(root, "Naglowek")
    form_code = find_child(header, "KodFormularza")
    schema_code = form_code.attrib.get("kodSystemowy", "") if form_code is not None else ""
    if schema_code != "FA (3)":
        raise UnsupportedDocumentError(f"Only 'FA (3)' is supported right now, got: {schema_code or 'unknown'}")

    invoice_node = find_child(root, "Fa")
    if invoice_node is None:
        raise UnsupportedDocumentError("XML does not contain FA data.")

    invoice_kind_code = child_text(invoice_node, "RodzajFaktury")
    if invoice_kind_code == "KOR":
        invoice_kind = INVOICE_KIND_LABELS["KOR"]
    else:
        invoice_kind = INVOICE_KIND_LABELS.get(invoice_kind_code or "", invoice_kind_code)

    lines = [_parse_line(item) for item in find_children(invoice_node, "FaWiersz")]

    return Invoice(
        schema_code=schema_code,
        system_info=child_text(header, "SystemInfo"),
        nr_ksef=nr_ksef,
        header_subtitle=header_subtitle,
        qr_blocks=list(qr_blocks or []),
        registers=[_parse_registry_record(item) for item in find_children(find_child(root, "Stopka"), "Rejestry")],
        footer_information=[_parse_footer_information(item) for item in find_children(find_child(root, "Stopka"), "Informacje")],
        seller=_parse_party(find_child(root, "Podmiot1"), "Sprzedawca"),
        buyer=_parse_party(find_child(root, "Podmiot2"), "Nabywca"),
        additional_parties=[
            _parse_additional_party(item, index)
            for index, item in enumerate(find_children(root, "Podmiot3"), start=1)
        ],
        details=InvoiceDetails(
            invoice_number=child_text(invoice_node, "P_2"),
            invoice_kind=invoice_kind,
            invoice_kind_code=invoice_kind_code,
            issue_date=child_text(invoice_node, "P_1"),
            issue_place=child_text(invoice_node, "P_1M"),
            sale_date=child_text(invoice_node, "P_6"),
            correction_period=child_text(invoice_node, "OkresFaKorygowanej"),
            sale_date_from=child_text(find_child(invoice_node, "OkresFa"), "P_6_Od"),
            sale_date_to=child_text(find_child(invoice_node, "OkresFa"), "P_6_Do"),
            currency=child_text(invoice_node, "KodWaluty"),
            common_exchange_rate=_get_common_exchange_rate(invoice_node, lines),
            has_oss_procedure=any(line.oss_tax_rate is not None for line in lines),
            advance_payments=[_parse_advance_payment(item) for item in find_children(invoice_node, "ZaliczkaCzesciowa")],
            advance_invoice_references=[
                _parse_advance_invoice_reference(item) for item in find_children(invoice_node, "FakturaZaliczkowa")
            ],
            additional_descriptions=[_parse_additional_description(item) for item in find_children(invoice_node, "DodatkowyOpis")],
        ),
        lines=lines,
        summary=_parse_summary(invoice_node),
        tax_summary=_parse_tax_summary(invoice_node),
        correction_data=_parse_correction_data(invoice_node),
        settlement=_parse_settlement(find_child(invoice_node, "Rozliczenie")),
        payment=_parse_payment(find_child(invoice_node, "Platnosc")),
    )


def _parse_party(node: ET.Element | None, role_label: str) -> Party | None:
    if node is None:
        return None

    identity = find_child(node, "DaneIdentyfikacyjne")
    address = find_child(node, "Adres")
    contact = find_child(node, "DaneKontaktowe")

    return Party(
        role_label=role_label,
        tax_id=child_text(identity, "NIP"),
        name=child_text(identity, "Nazwa"),
        country_code=child_text(address, "KodKraju"),
        address_line_1=child_text(address, "AdresL1"),
        address_line_2=child_text(address, "AdresL2"),
        email=child_text(contact, "Email"),
        phone=child_text(contact, "Telefon"),
        customer_number=child_text(node, "NrKlienta"),
        jst_member=_flag_or_none(child_text(node, "JST")),
        gv_member=_flag_or_none(child_text(node, "GV")),
    )


def _parse_additional_party(node: ET.Element, index: int) -> AdditionalParty:
    identity = find_child(node, "DaneIdentyfikacyjne")
    address = find_child(node, "Adres")
    contact = find_child(node, "DaneKontaktowe")
    role_code = child_text(node, "Rola")

    return AdditionalParty(
        title=f"Podmiot inny {index}",
        tax_id=child_text(identity, "NIP"),
        name=child_text(identity, "Nazwa"),
        no_identifier=child_text(identity, "BrakID") == "1",
        country_code=child_text(address, "KodKraju"),
        address_line_1=child_text(address, "AdresL1"),
        address_line_2=child_text(address, "AdresL2"),
        email=child_text(contact, "Email"),
        phone=child_text(contact, "Telefon"),
        customer_number=child_text(node, "NrKlienta"),
        eori=child_text(node, "NrEORI"),
        role=ADDITIONAL_PARTY_ROLE_LABELS.get(role_code or "", role_code),
        role_other=child_text(node, "OpisRoli"),
        share=child_text(node, "Udzial"),
    )


def _parse_line(node: ET.Element) -> InvoiceLine:
    net_value = _decimal_or_none(child_text(node, "P_11"))
    gross_value = _decimal_or_none(child_text(node, "P_11A"))
    tax_rate_code = child_text(node, "P_12")
    vat_value = _decimal_or_none(child_text(node, "P_11Vat"))

    return InvoiceLine(
        number=child_text(node, "NrWierszaFa") or "",
        name=child_text(node, "P_7") or "",
        delivery_date=child_text(node, "P_6A"),
        state_before=_flag_or_none(child_text(node, "StanPrzed")),
        index_code=child_text(node, "Indeks"),
        quantity=_decimal_or_none(child_text(node, "P_8B")),
        unit=child_text(node, "P_8A"),
        unit_price_net=_decimal_or_none(child_text(node, "P_9A")),
        unit_price_gross=_decimal_or_none(child_text(node, "P_9B")),
        discount=_decimal_or_none(child_text(node, "P_10")),
        net_value=net_value,
        gross_value=gross_value,
        tax_rate=_normalize_tax_rate(tax_rate_code),
        vat_value=vat_value,
        exchange_rate=_decimal_or_none(child_text(node, "KursWaluty")),
        oss_tax_rate=child_text(node, "P_12_XII"),
    )


def _parse_summary(invoice_node: ET.Element) -> list[SummaryRow]:
    return [
        SummaryRow("Wartość netto", _decimal_or_none(child_text(invoice_node, "P_13_1"))),
        SummaryRow("VAT", _decimal_or_none(child_text(invoice_node, "P_14_1"))),
        SummaryRow("Kwota należności ogółem", _decimal_or_none(child_text(invoice_node, "P_15"))),
    ]


def _parse_additional_description(node: ET.Element) -> AdditionalDescription:
    return AdditionalDescription(
        line_number=child_text(node, "NrWiersza"),
        key=child_text(node, "Klucz"),
        value=child_text(node, "Wartosc"),
    )


def _parse_registry_record(node: ET.Element) -> RegistryRecord:
    return RegistryRecord(
        full_name=child_text(node, "PelnaNazwa"),
        krs=child_text(node, "KRS"),
        regon=child_text(node, "REGON"),
        bdo=child_text(node, "BDO"),
    )


def _parse_footer_information(node: ET.Element) -> FooterInformation:
    return FooterInformation(
        invoice_footer=child_text(node, "StopkaFaktury"),
    )


def _parse_payment(node: ET.Element | None) -> Payment | None:
    if node is None:
        return None

    status = "Brak zapłaty"
    status_detail = None
    if child_text(node, "Zaplacono") == "1":
        status = "Zapłacono"
    elif child_text(node, "ZnacznikZaplatyCzesciowej") in {"1", "2"}:
        status = "Zapłata częściowa"
        status_detail = (
            "Zapłacono w części"
            if child_text(node, "ZnacznikZaplatyCzesciowej") == "1"
            else "Zapłacono całość w częściach"
        )

    method_code = child_text(node, "FormaPlatnosci")
    payment_description = child_text(node, "OpisPlatnosci")
    method = PAYMENT_METHODS.get(method_code or "", None)
    if method is None and payment_description:
        method = "Płatność inna"

    bank_accounts: list[BankAccount] = []
    for index, account in enumerate(find_children(node, "RachunekBankowy"), start=1):
        bank_accounts.append(_parse_bank_account(account, "Numer rachunku bankowego", index))
    for index, account in enumerate(find_children(node, "RachunekBankowyFaktora"), start=1):
        bank_accounts.append(_parse_bank_account(account, "Numer rachunku bankowego faktora", index))

    payment_terms = [_parse_payment_term(term) for term in find_children(node, "TerminPlatnosci")]
    partial_payments = [_parse_partial_payment(item) for item in find_children(node, "ZaplataCzesciowa")]
    discount = _parse_discount(find_child(node, "Skonto"))

    return Payment(
        status=status,
        paid_date=child_text(node, "DataZaplaty"),
        payment_method=method,
        status_detail=status_detail,
        payment_description=payment_description,
        payment_link=child_text(node, "LinkDoPlatnosci"),
        ip_ksef=child_text(node, "IPKSeF"),
        bank_accounts=bank_accounts,
        payment_terms=payment_terms,
        partial_payments=partial_payments,
        discount=discount,
    )


def _parse_settlement(node: ET.Element | None) -> Settlement | None:
    if node is None:
        return None

    charges = [
        SettlementCharge(
            reason=child_text(item, "Powod"),
            amount=_decimal_or_none(child_text(item, "Kwota")),
        )
        for item in find_children(node, "Obciazenia")
    ]
    charges_total = _decimal_or_none(child_text(node, "SumaObciazen"))
    amount_due = _decimal_or_none(child_text(node, "DoZaplaty"))

    if not charges and charges_total is None and amount_due is None:
        return None

    return Settlement(
        charges=charges,
        charges_total=charges_total,
        amount_due=amount_due,
    )


def _parse_correction_data(invoice_node: ET.Element) -> CorrectionData | None:
    references = [
        CorrectedInvoiceReference(
            issue_date=child_text(item, "DataWystFaKorygowanej"),
            invoice_number=child_text(item, "NrFaKorygowanej"),
            ksef_number=child_text(item, "NrKSeFFaKorygowanej"),
        )
        for item in find_children(invoice_node, "DaneFaKorygowanej")
    ]
    reason = child_text(invoice_node, "PrzyczynaKorekty")
    correction_type_code = child_text(invoice_node, "TypKorekty")
    correction_type = CORRECTION_TYPE_LABELS.get(correction_type_code or "", correction_type_code)

    if not reason and not correction_type and not references:
        return None

    return CorrectionData(
        reason=reason,
        correction_type=correction_type,
        corrected_invoice_references=references,
    )


def _parse_tax_summary(invoice_node: ET.Element) -> list[TaxSummaryRow]:
    definitions = [
        ("P_13_1", "P_14_1", "P_14_1W", "23% lub 22%"),
        ("P_13_2", "P_14_2", "P_14_2W", "8% lub 7%"),
        ("P_13_3", "P_14_3", "P_14_3W", "5%"),
        ("P_13_4", "P_14_4", "P_14_4W", "4% lub 3%"),
        ("P_13_5", "P_14_5", None, "OSS"),
        ("P_13_6_1", None, None, "0% w przypadku sprzedaży krajowej"),
        ("P_13_6_2", None, None, "0% w przypadku WDT"),
        ("P_13_6_3", None, None, "0% w przypadku eksportu towarów"),
        ("P_13_7", None, None, "zwolnione od podatku"),
        ("P_13_8", None, None, "np z wyłączeniem art. 100 ust. 1 pkt 4 ustawy"),
        ("P_13_9", None, None, "np na podstawie art. 100 ust. 1 pkt 4 ustawy"),
        ("P_13_10", None, None, "odwrotne obciążenie"),
        ("P_13_11", None, None, "marża"),
    ]
    rows: list[TaxSummaryRow] = []
    no = 1

    for net_field, tax_field, tax_pln_field, label in definitions:
        net = _decimal_or_none(child_text(invoice_node, net_field))
        tax = _decimal_or_none(child_text(invoice_node, tax_field)) if tax_field else Decimal("0.00")
        tax_pln = _decimal_or_none(child_text(invoice_node, tax_pln_field)) if tax_pln_field else None

        if not any(_has_non_zero(value) for value in (net, tax, tax_pln)):
            continue

        gross = None
        if net is not None:
            gross = net + (tax or Decimal("0.00"))

        rows.append(
            TaxSummaryRow(
                no=no,
                tax_rate_label=label,
                net=net,
                tax=tax,
                gross=gross,
                tax_pln=tax_pln,
            )
        )
        no += 1

    return rows


def _decimal_or_none(value: str | None) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def _flag_or_none(value: str | None) -> bool | None:
    if value is None:
        return None
    return value.strip() == "1"


def _normalize_tax_rate(value: str | None) -> str | None:
    if value is None:
        return None
    mapping = {
        "23": "23%",
        "22": "22%",
        "8": "8%",
        "7": "7%",
        "5": "5%",
        "4": "4%",
        "3": "3%",
        "0 KR": "0% - KR",
        "0 WDT": "0% - WDT",
        "0 EX": "0% - EX",
    }
    return mapping.get(value, value)


def _has_non_zero(value: Decimal | None) -> bool:
    return value is not None and value != Decimal("0")


def _parse_payment_term(node: ET.Element) -> PaymentTerm:
    description = None
    description_node = find_child(node, "TerminOpis")
    if description_node is not None:
        description = " ".join(
            filter(
                None,
                [
                    child_text(description_node, "Ilosc"),
                    child_text(description_node, "Jednostka"),
                    child_text(description_node, "ZdarzeniePoczatkowe"),
                ],
            )
        ) or None
    return PaymentTerm(
        due_date=child_text(node, "Termin"),
        description=description,
    )


def _parse_partial_payment(node: ET.Element) -> PartialPayment:
    method_code = child_text(node, "FormaPlatnosci")
    description = child_text(node, "OpisPlatnosci")
    method = PAYMENT_METHODS.get(method_code or "", None)
    if method is None and description:
        method = "Płatność inna"
    return PartialPayment(
        paid_date=child_text(node, "DataZaplatyCzesciowej"),
        amount=_decimal_or_none(child_text(node, "KwotaZaplatyCzesciowej")),
        payment_method=method,
        payment_description=description,
    )


def _parse_bank_account(node: ET.Element, title_prefix: str, index: int) -> BankAccount:
    return BankAccount(
        title=f"{title_prefix} {index}" if index > 1 else title_prefix,
        number=child_text(node, "NrRB"),
        swift=child_text(node, "SWIFT"),
        own_bank_account_type=OWN_BANK_ACCOUNT_TYPES.get(child_text(node, "RachunekWlasnyBanku") or "", None),
        bank_name=child_text(node, "NazwaBanku"),
        description=child_text(node, "OpisRachunku"),
    )


def _parse_discount(node: ET.Element | None) -> Discount | None:
    if node is None:
        return None
    terms = child_text(node, "WarunkiSkonta")
    value = child_text(node, "WysokoscSkonta")
    if not terms and not value:
        return None
    return Discount(terms=terms, value=value)


def _get_common_exchange_rate(invoice_node: ET.Element, lines: list[InvoiceLine]) -> Decimal | None:
    currency = child_text(invoice_node, "KodWaluty")
    if not currency or currency == "PLN":
        return None

    common_rate = _decimal_or_none(child_text(invoice_node, "KursWalutyZ"))
    if common_rate is not None:
        return common_rate

    rates = {line.exchange_rate for line in lines if line.exchange_rate is not None}
    if len(rates) == 1:
        return next(iter(rates))
    return None


def _parse_advance_payment(node: ET.Element) -> AdvancePayment:
    return AdvancePayment(
        received_date=child_text(node, "P_6Z"),
        amount=_decimal_or_none(child_text(node, "P_15Z")),
        exchange_rate=_decimal_or_none(child_text(node, "KursWalutyZW")),
    )


def _parse_advance_invoice_reference(node: ET.Element) -> AdvanceInvoiceReference:
    return AdvanceInvoiceReference(
        number=child_text(node, "NrFaZaliczkowej") or child_text(node, "NrKSeFFaZaliczkowej"),
    )
