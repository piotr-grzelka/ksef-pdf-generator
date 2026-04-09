from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Party:
    role_label: str
    tax_id: str | None = None
    name: str | None = None
    country_code: str | None = None
    address_line_1: str | None = None
    address_line_2: str | None = None
    email: str | None = None
    phone: str | None = None
    customer_number: str | None = None
    jst_member: bool | None = None
    gv_member: bool | None = None


@dataclass(frozen=True)
class AdditionalParty:
    title: str
    tax_id: str | None = None
    name: str | None = None
    no_identifier: bool = False
    country_code: str | None = None
    address_line_1: str | None = None
    address_line_2: str | None = None
    email: str | None = None
    phone: str | None = None
    customer_number: str | None = None
    eori: str | None = None
    role: str | None = None
    role_other: str | None = None
    share: str | None = None


@dataclass(frozen=True)
class InvoiceLine:
    number: str
    name: str
    delivery_date: str | None = None
    state_before: bool | None = None
    index_code: str | None = None
    quantity: Decimal | None = None
    unit: str | None = None
    unit_price_net: Decimal | None = None
    unit_price_gross: Decimal | None = None
    discount: Decimal | None = None
    net_value: Decimal | None = None
    gross_value: Decimal | None = None
    tax_rate: str | None = None
    vat_value: Decimal | None = None
    exchange_rate: Decimal | None = None
    oss_tax_rate: str | None = None


@dataclass(frozen=True)
class PaymentTerm:
    due_date: str | None = None
    description: str | None = None


@dataclass(frozen=True)
class PartialPayment:
    paid_date: str | None = None
    amount: Decimal | None = None
    payment_method: str | None = None
    payment_description: str | None = None


@dataclass(frozen=True)
class BankAccount:
    title: str
    number: str | None = None
    swift: str | None = None
    own_bank_account_type: str | None = None
    bank_name: str | None = None
    description: str | None = None


@dataclass(frozen=True)
class Discount:
    terms: str | None = None
    value: str | None = None


@dataclass(frozen=True)
class AdvancePayment:
    received_date: str | None = None
    amount: Decimal | None = None
    exchange_rate: Decimal | None = None


@dataclass(frozen=True)
class AdvanceInvoiceReference:
    number: str | None = None


@dataclass(frozen=True)
class AdditionalDescription:
    line_number: str | None = None
    key: str | None = None
    value: str | None = None


@dataclass(frozen=True)
class RegistryRecord:
    full_name: str | None = None
    krs: str | None = None
    regon: str | None = None
    bdo: str | None = None


@dataclass(frozen=True)
class FooterInformation:
    invoice_footer: str | None = None


@dataclass(frozen=True)
class QrCodeBlock:
    title: str
    payload: str
    label: str | None = None
    info_text: str | None = None
    info_link: str | None = None


@dataclass(frozen=True)
class SettlementCharge:
    reason: str | None = None
    amount: Decimal | None = None


@dataclass(frozen=True)
class Settlement:
    charges: list[SettlementCharge] = field(default_factory=list)
    charges_total: Decimal | None = None
    amount_due: Decimal | None = None


@dataclass(frozen=True)
class CorrectedInvoiceReference:
    issue_date: str | None = None
    invoice_number: str | None = None
    ksef_number: str | None = None


@dataclass(frozen=True)
class CorrectionData:
    reason: str | None = None
    correction_type: str | None = None
    corrected_invoice_references: list[CorrectedInvoiceReference] = field(default_factory=list)


@dataclass(frozen=True)
class Payment:
    status: str
    paid_date: str | None = None
    payment_method: str | None = None
    status_detail: str | None = None
    payment_description: str | None = None
    payment_link: str | None = None
    ip_ksef: str | None = None
    bank_accounts: list[BankAccount] = field(default_factory=list)
    payment_terms: list[PaymentTerm] = field(default_factory=list)
    partial_payments: list[PartialPayment] = field(default_factory=list)
    discount: Discount | None = None


@dataclass(frozen=True)
class SummaryRow:
    label: str
    value: Decimal | None


@dataclass(frozen=True)
class TaxSummaryRow:
    no: int
    tax_rate_label: str
    net: Decimal | None = None
    tax: Decimal | None = None
    gross: Decimal | None = None
    tax_pln: Decimal | None = None


@dataclass(frozen=True)
class InvoiceDetails:
    invoice_number: str | None = None
    invoice_kind: str | None = None
    invoice_kind_code: str | None = None
    issue_date: str | None = None
    issue_place: str | None = None
    sale_date: str | None = None
    correction_period: str | None = None
    sale_date_from: str | None = None
    sale_date_to: str | None = None
    currency: str | None = None
    common_exchange_rate: Decimal | None = None
    has_oss_procedure: bool = False
    advance_payments: list[AdvancePayment] = field(default_factory=list)
    advance_invoice_references: list[AdvanceInvoiceReference] = field(default_factory=list)
    additional_descriptions: list[AdditionalDescription] = field(default_factory=list)


@dataclass(frozen=True)
class Invoice:
    schema_code: str
    system_info: str | None
    nr_ksef: str | None
    header_subtitle: str | None
    qr_blocks: list[QrCodeBlock]
    registers: list[RegistryRecord]
    footer_information: list[FooterInformation]
    seller: Party | None
    buyer: Party | None
    additional_parties: list[AdditionalParty]
    details: InvoiceDetails
    lines: list[InvoiceLine] = field(default_factory=list)
    summary: list[SummaryRow] = field(default_factory=list)
    tax_summary: list[TaxSummaryRow] = field(default_factory=list)
    correction_data: CorrectionData | None = None
    settlement: Settlement | None = None
    payment: Payment | None = None
