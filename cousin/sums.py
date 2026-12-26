"""Dates and money. The AI never does these itself."""
from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

MONTHS = "January February March April May June July August September October November December".split()


def day(text: str) -> date:
    return date.fromisoformat(text)


def say(d: date) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def money(text: str) -> Decimal:
    try:
        return Decimal(re.sub(r"[$,\s]", "", text)).quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValueError(f"{text!r} is not an amount of money")


def show(amount: Decimal) -> str:
    return f"-${-amount:,.2f}" if amount < 0 else f"${amount:,.2f}"


def add_days(start: str, days: int) -> str:
    then = day(start) + timedelta(days=days)
    return f"{say(then)}, a {then:%A} ({then.isoformat()})"


def count_days(start: str, end: str) -> str:
    return f"{(day(end) - day(start)).days} days"


def monthly_cost(amount: str, day_of_month: int, after: str, until: str) -> str:
    """Charges taken on one day of each month, after one date and up to another. Short months use their last day."""
    first, last, n = day(after), day(until), 0
    year, month = first.year, first.month
    while (year, month) <= (last.year, last.month):
        end_of_month = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)).day
        if first < date(year, month, min(day_of_month, end_of_month)) <= last:
            n += 1
        year, month = year + month // 12, month % 12 + 1
    return f"{n} charge{'s' * (n != 1)} of {show(money(amount))} = {show(money(amount) * n)}"


def add_up(amounts: list[str]) -> str:
    return show(sum((money(a) for a in amounts), Decimal(0)))


# Every amount and date the cousin writes must come from a paper or from the code above --------------------------------

AMOUNT = re.compile(r"-?\$\s?\d[\d,]*(?:\.\d+)?")
DATE = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({'|'.join(MONTHS)})(?:,?\s+(\d{{4}}))?|\b({'|'.join(MONTHS)})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?", re.I)
ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def amounts_in(text: str) -> set[Decimal]:
    return {abs(money(a.replace("-", ""))) for a in AMOUNT.findall(text)}


def dates_in(text: str) -> set[tuple[int, int]]:
    """Day and month only, so "11 January" matches "11 January 2027"."""
    found = {(int(m[1] or m[5]), [x.lower() for x in MONTHS].index((m[2] or m[4]).lower()) + 1) for m in DATE.finditer(text)}
    return found | {(int(m[3]), int(m[2])) for m in ISO.finditer(text)}


def made_up(text: str, known: str) -> list[str]:
    amounts = amounts_in(text) - amounts_in(known)
    dates = dates_in(text) - dates_in(known)
    return [show(a) for a in sorted(amounts)] + [f"{d} {MONTHS[m - 1]}" for d, m in sorted(dates, key=lambda x: (x[1], x[0]))]
