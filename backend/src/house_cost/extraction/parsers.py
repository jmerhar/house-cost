"""What a bill's text says, read by the parser for its supplier, or by the generic one.

A supplier's parser is chosen by the NIF its invoices carry. Each returns Findings with only what
it could read; the pipeline merges them with the QR code's fields, which win where both speak.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from .text import AMOUNT, DATE, MONTHS, after, cents, day, number, plain

#: A unit price, which can have more decimals than an amount: "0,1525".
PRICE = r"\d+[.,]\d+"


@dataclass
class Reading:
    """A quantity a bill measures, electricity in kWh or water in m³, and its unit price."""

    quantity: str
    value: float
    unit_price: float | None = None


@dataclass
class Findings:
    """What a parser read from a bill's text."""

    invoice_number: str | None = None
    on: date | None = None
    total_cents: int | None = None
    period_start: date | None = None
    period_end: date | None = None
    due_date: date | None = None
    #: The bill's parts as (description, cents), when the supplier itemises them.
    lines: list[tuple[str, int]] = field(default_factory=list)
    readings: list[Reading] = field(default_factory=list)
    #: The service's references the bill prints, such as {"CPE": "PT0002…"}.
    identifiers: dict[str, str] = field(default_factory=dict)
    ends_on: date | None = None
    renews_automatically: bool | None = None
    lock_in_until: date | None = None


def _date_after(text: str, label: str) -> date | None:
    found = after(text, label, DATE)
    return day(found) if found else None


def _cents_after(text: str, label: str) -> int | None:
    found = after(text, label, AMOUNT)
    return cents(found) if found else None


def generic(text: str) -> Findings:
    """What most Portuguese invoices say in words alike: their number, date, total and due date."""
    flat = plain(text)
    number_match = re.search(
        r"fatura(?:\s+n\.?\s*o?)?\s*[:.]?\s*((?:ft|fa|fr)[\w ./-]{3,30}?)(?:\s+de\s|\n)", flat
    )
    found = Findings()
    if number_match:
        found.invoice_number = number_match.group(1).strip().upper()
    found.on = _date_after(text, r"data (?:de|da) (?:emissao|fatura)") or _date_after(
        text, r"fatura[^\n]*?\bde\b"
    )
    found.total_cents = _cents_after(text, r"total a pagar") or _cents_after(text, r"valor a pagar")
    found.due_date = _date_after(text, r"data limite (?:de )?pagamento") or _date_after(
        text, r"a partir de"
    )
    period = re.search(rf"periodo de faturacao[^\n]*?\s*({DATE})\s*a\s*({DATE})", flat)
    if period:
        found.period_start, found.period_end = day(period.group(1)), day(period.group(2))
    return found


def meo_energia(text: str) -> Findings:
    """MEO Energia's electricity bill: also its consumption and price, CPE and contract term."""
    found = generic(text)
    flat = plain(text)
    consumption = re.search(rf"consumo em \w+[^\n]*?({AMOUNT})\s*\(kwh\)[^\n]*?€\s*({PRICE})", flat)
    if consumption:
        kwh = number(consumption.group(1))
        if kwh is not None:
            found.readings.append(Reading("electricity_kwh", kwh, number(consumption.group(2))))
    cpe = re.search(r"\b(pt\d{16}[a-z]{2})\b", flat)
    if cpe:
        found.identifiers["CPE"] = cpe.group(1).upper()
    term = re.search(rf"termina a ({DATE})\s*(\(renovacao automatica\))?", flat)
    if term:
        found.ends_on = day(term.group(1))
        found.renews_automatically = term.group(2) is not None
    lock_in = re.search(rf"fidelizacao:\s*(?:ate\s*)?({DATE})", flat)
    if lock_in:
        found.lock_in_until = day(lock_in.group(1))
    return found


#: MEO's telecom invoice groups its items under these headings, each with a "Total …" line.
MEO_GROUPS = (("pacotes", "Package"), ("telemovel", "Mobile"), ("adesoes", "Activation"),
              ("equipamentos", "Equipment"))  # fmt: skip


def _item_period(flat: str, issued: date | None) -> tuple[date, date] | None:
    """The period a bill covers when it gives one per item ("14 set a 30 set") rather than one for
    the whole bill: the earliest start to the latest end. Items give no year, so each date takes
    the year that puts it nearest the issue date: a December item on a January bill is the year
    before, a January item billed ahead on a December bill the year after.
    """
    if issued is None:
        return None
    days = []
    for match in re.finditer(r"\b(\d{1,2}) ([a-z]{3})\.? a (\d{1,2}) ([a-z]{3})\b", flat):
        first, first_month, last, last_month = match.groups()
        if first_month not in MONTHS or last_month not in MONTHS:
            continue
        for number_, month in ((first, first_month), (last, last_month)):
            candidates = []
            for year in (issued.year - 1, issued.year, issued.year + 1):
                try:
                    candidates.append(date(year, MONTHS[month], int(number_)))
                except ValueError:
                    continue
            if candidates:
                days.append(min(candidates, key=lambda day_: abs((day_ - issued).days)))
    return (min(days), max(days)) if days else None


def meo(text: str) -> Findings:
    """MEO's telecom invoice: also its groups of items as lines, and the lock-in it reports."""
    found = generic(text)
    flat = plain(text)
    total = _cents_after(text, r"total da fatura[^\n]*?arredondado[^\n]*?")
    found.total_cents = total or found.total_cents
    for heading, label in MEO_GROUPS:
        match = re.search(rf"total {heading[:4]}\w*\s*€?\s*({AMOUNT})", flat)
        amount = cents(match.group(1)) if match else None
        if amount:
            found.lines.append((label, amount))
    lock_in = re.search(rf"fideliza\w*\s+a decorrer[^\n]*?ate\s+({DATE})", flat)
    if lock_in:
        found.lock_in_until = day(lock_in.group(1))
    service = re.search(r"servico\s+(\d{8,12})", flat)
    if service:
        found.identifiers["Serviço"] = service.group(1)
    if found.period_start is None and (period := _item_period(flat, found.on)):
        found.period_start, found.period_end = period
    return found


#: SMAS's bill starts with a summary that lists its parts' labels, then their amounts in the same
#: order: water, sanitation, waste, state charges, services (a discount), then VAT. Its amounts
#: carry four decimals, so the labels are matched as a block rather than each amount on its own.
SMAS_PARTS = re.compile(
    r"contas de agua\s*\n\s*contas de saneamento\s*\n\s*contas de residuos urbanos\s*\n"
    r"\s*contas do estado\s*\n\s*serv\S*\s+prestad\S*\s*\n\s*iva\s*\n"
    r"\s*(-?\d+,\d{4})\s*\n\s*(-?\d+,\d{4})\s*\n\s*(-?\d+,\d{4})\s*\n"
    r"\s*(-?\d+,\d{4})\s*\n\s*(-?\d+,\d{4})\s*\n\s*(\d+,\d{4})"
)
SMAS_LABELS = ("Water", "Sanitation", "Waste", "State charges", "Services", "VAT")


def smas(text: str) -> Findings:
    """SMAS's water, sanitation and waste bill: also its parts as lines, the water it bills in m³,
    the supply point and the meter it names.

    Its unit prices vary by tier, so no single price is read. Lines are read only when the summary
    lists its six labels in the usual order, followed by six amounts; the amounts are taken in
    that same order, so a summary that reorders its amounts alone is not detected.
    """
    found = generic(text)
    flat = plain(text)
    match = SMAS_PARTS.search(flat)
    if match:
        found.lines = [
            (label, cents(amount))
            for label, amount in zip(SMAS_LABELS, match.groups(), strict=True)
        ]
    billed = re.search(r"(\d+) m3 consumo", flat)
    if billed:
        found.readings.append(Reading("water_m3", float(billed.group(1))))
    supply = re.search(r"codigo local\s*-?\s*(\d+)", flat)
    if supply:
        found.identifiers["Código Local"] = supply.group(1)
    meter = re.search(rf"(\d{{6,}}) \d{{1,2}} ({DATE})", flat)
    if meter:
        found.identifiers["Contador"] = meter.group(1)
    return found


#: The name of each supplier whose bills are read in full, by NIF: proposed for a bill from one
#: that is not on file yet, which saving the bill then adds.
NAMES: dict[str, str] = {
    "506743357": "MEO Energia",
    "504615947": "MEO",
    "680000054": "SMAS Sintra",
}

#: The parser for each supplier whose bills are read in full, by NIF.
BY_NIF: dict[str, Callable[[str], Findings]] = {
    "506743357": meo_energia,
    "504615947": meo,
    "680000054": smas,
}


def parse(text: str, nif: str | None) -> Findings:
    """The findings of the supplier's own parser, or of the generic one."""
    return BY_NIF.get(nif or "", generic)(text)
