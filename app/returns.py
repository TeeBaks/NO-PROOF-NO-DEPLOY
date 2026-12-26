"""The rules of the app: read one month, add up the totals, make the proof.

Nothing in this file touches the database or the web page, so it is easy to test.
"""
import csv
import hashlib
import io
import json
from decimal import Decimal, InvalidOperation

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
COLUMNS = ["account", "year", "month", "gain_loss", "interest_usd", "interest_cad"]
CENT = Decimal("0.01")
LIMIT = Decimal("1000000000")


def money(text, name):
    """'' becomes 0.00. A loss has a minus sign: a database does not see red."""
    text = (text or "").strip()
    if not text:
        return Decimal("0.00")
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{name}: '{text}' is not a number") from None
    if not value.is_finite() or abs(value) >= LIMIT:
        raise ValueError(f"{name}: '{text}' is out of range")
    if value != value.quantize(CENT):
        raise ValueError(f"{name}: use at most 2 decimals")
    return value.quantize(CENT) + 0  # + 0 turns -0.00 into 0.00


def parse_month(fields):
    """Check one row of text and return (account, year, month, gain_loss, usd, cad)."""
    account = (fields.get("account") or "").strip()
    if not 1 <= len(account) <= 60 or not account.isprintable():
        raise ValueError("account: use 1 to 60 characters")
    year = (fields.get("year") or "").strip()
    if not (year.isascii() and year.isdigit() and 2000 <= int(year) <= 2100):
        raise ValueError("year: use a year from 2000 to 2100")
    month = (fields.get("month") or "").strip().capitalize()
    if month not in MONTHS:
        raise ValueError(f"month: '{month}' is not a month name")
    interest_usd = money(fields.get("interest_usd"), "interest_usd")
    interest_cad = money(fields.get("interest_cad"), "interest_cad")
    if interest_usd < 0 or interest_cad < 0:
        raise ValueError("interest: type what you were charged, without a minus sign")
    return (account, int(year), MONTHS.index(month) + 1,
            money(fields.get("gain_loss"), "gain_loss"), interest_usd, interest_cad)


def read_csv(text):
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != COLUMNS:
        raise ValueError("the first line must be: " + ",".join(COLUMNS))
    rows = []
    for fields in reader:
        try:
            rows.append(parse_month(fields))
        except ValueError as error:
            raise ValueError(f"line {reader.line_num}: {error}") from None
    if not rows:
        raise ValueError("the file has no months in it")
    return rows


def totals(rows):
    zero = Decimal("0.00")
    gain_loss = sum((r[3] for r in rows), zero)
    interest_usd = sum((r[4] for r in rows), zero)
    interest_cad = sum((r[5] for r in rows), zero)
    # CAD interest stays separate: adding it to USD would need an exchange rate.
    return {"months": len(rows), "gain_loss": gain_loss, "interest_usd": interest_usd,
            "interest_cad": interest_cad, "net_usd": gain_loss - interest_usd}


def proof(rows):
    """Describe the data in five lines. The recovery drill compares them before and after.

    The totals are for people. The fingerprint is for the machine: two mistakes
    can cancel out and leave the same total, but they still change the fingerprint.
    """
    ordered = sorted(rows, key=lambda r: r[:3])
    text = json.dumps([[str(value) for value in row] for row in ordered])
    t = totals(rows)
    return (f"months: {t['months']}\n"
            f"gain_loss_usd: {t['gain_loss']}\n"
            f"interest_usd: {t['interest_usd']}\n"
            f"interest_cad: {t['interest_cad']}\n"
            f"fingerprint: {hashlib.sha256(text.encode()).hexdigest()}\n")
