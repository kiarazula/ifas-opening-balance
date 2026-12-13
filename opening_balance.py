"""Standalone validation for draft opening balances; never posts entries."""
import argparse
import json
import sys
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext

CENT = Decimal("0.01")
MAX_AMOUNT = Decimal("1e18")


def parse_amount(raw):
    """Return exact minor units or None for an unfilled draft amount."""
    if raw is None or raw == "":
        return None
    if isinstance(raw, bool) or not isinstance(raw, (str, int, Decimal)):
        raise ValueError("Use a decimal string or an exact numeric value")
    try:
        amount = Decimal(raw.strip() if isinstance(raw, str) else raw)
    except (InvalidOperation, ValueError, OverflowError):
        raise ValueError("Invalid amount") from None
    if not amount.is_finite() or not 0 <= amount < MAX_AMOUNT:
        raise ValueError("Amount must be nonnegative and below 10^18")
    with localcontext() as ctx:
        ctx.prec = 24
        if amount != amount.quantize(CENT):
            raise ValueError("Amount may have at most two fractional digits")
        return int(amount * 100)


def validate_lines(lines, *, posting=False, allowed_units=None):
    """Validate a JSON-style list; return per-unit net amounts in cents.

    posting=True only checks readiness. It does not write to any ledger.
    An unassigned unit is represented by None.
    """
    if not isinstance(lines, list):
        raise ValueError("Opening balance must be a list of lines")
    if posting and len(lines) < 2:
        raise ValueError("Posting requires at least two lines")
    units = None if allowed_units is None else set(allowed_units)
    totals = {}
    for number, line in enumerate(lines, 1):
        try:
            if not isinstance(line, Mapping):
                raise ValueError("Expected an object")
            unit, account = line.get("unit"), line.get("account")
            for name, value in (("Unit", unit), ("Account", account)):
                if value is not None and (not isinstance(value, str) or not value.strip()):
                    raise ValueError(f"{name} must be a nonblank string or null")
            if unit is not None and units is not None and unit not in units:
                raise ValueError("Unknown unit")
            if posting and (unit is None or account is None):
                raise ValueError("Unit and account are required for posting")
            debit, credit = (parse_amount(line.get(key)) for key in ("debit", "credit"))
            if debit and credit:
                raise ValueError("A line cannot carry both debit and credit")
            if posting and not (debit or credit):
                raise ValueError("A posting line requires a nonzero amount")
            totals[unit] = totals.get(unit, 0) + (debit or 0) - (credit or 0)
        except ValueError as exc:
            raise ValueError(f"Line {number}: {exc}") from None
    if posting and any(totals.values()):
        raise ValueError("Debit and credit must balance separately for each unit")
    return totals


def validate_date(value: date, earliest: date | None = None):
    """Apply a caller-defined earliest book date instead of a fixed cutoff."""
    if earliest is not None and value < earliest:
        raise ValueError("Book date is earlier than the configured minimum")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 JSON file containing an array of lines")
    parser.add_argument("--posting", action="store_true", help="Validate readiness without posting")
    parser.add_argument("--unit", action="append", help="Allowed unit; repeat to allow more")
    args = parser.parse_args(argv)
    try:
        with open(args.file, encoding="utf-8") as source:
            lines = json.load(source, parse_float=Decimal)
        totals = validate_lines(lines, posting=args.posting, allowed_units=args.unit)
    except (OSError, ValueError) as exc:
        print(f"Invalid: {exc}", file=sys.stderr)
        return 1
    result = [{"unit": unit, "net_cents": cents} for unit, cents in totals.items()]
    print(json.dumps({"valid": True, "mode": "posting-check" if args.posting else "draft", "totals": result}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
