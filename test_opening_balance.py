import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from opening_balance import parse_amount, validate_date, validate_lines


def line(unit="A", account="CASH", debit=None, credit=None):
    return dict(unit=unit, account=account, debit=debit, credit=credit)


class TestOpeningBalance(unittest.TestCase):
    def test_blank_is_not_zero(self):
        self.assertIsNone(parse_amount(""))
        self.assertIsNone(parse_amount(None))
        self.assertEqual(parse_amount("0.00"), 0)

    def test_exact_cents(self):
        self.assertEqual(parse_amount(Decimal("0.10")), 10)
        self.assertEqual(parse_amount("999999999999999999.99"), 99999999999999999999)
        self.assertEqual(parse_amount("1.200"), 120)

    def test_reject_invalid_amounts(self):
        for raw in ("NaN", "Inf", "-1", "0.001", "1e18", "bad", True, {}, 0.1):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_amount(raw)

    def test_draft_can_be_incomplete_and_unbalanced(self):
        self.assertEqual(validate_lines([line(None, None), line(debit="4.25")]), {None: 0, "A": 425})

    def test_reject_both_sides_in_draft(self):
        with self.assertRaisesRegex(ValueError, "both debit and credit"):
            validate_lines([line(debit="1", credit="2")])

    def test_posting_balances_exactly(self):
        lines = [line(debit="0.10"), line(debit="0.20"), line(credit="0.30")]
        self.assertEqual(validate_lines(lines, posting=True), {"A": 0})

    def test_posting_must_balance_per_unit(self):
        with self.assertRaisesRegex(ValueError, "separately"):
            validate_lines([line(debit="5"), line(unit="B", credit="5")], posting=True)

    def test_posting_requires_two_lines(self):
        with self.assertRaisesRegex(ValueError, "at least two"):
            validate_lines([line(debit="1")], posting=True)

    def test_posting_requires_unit_and_account(self):
        for missing in [line(unit=None, debit="1"), line(account=None, debit="1")]:
            with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, "required"):
                validate_lines([missing, line(credit="1")], posting=True)

    def test_posting_requires_nonzero_amount(self):
        with self.assertRaisesRegex(ValueError, "nonzero"):
            validate_lines([line(debit="0"), line(credit="1")], posting=True)

    def test_units_are_configurable(self):
        with self.assertRaisesRegex(ValueError, "Unknown unit"):
            validate_lines([line(unit="B")], allowed_units=["A"])

    def test_bad_shape(self):
        for payload in ({}, [None], [line(unit=[])], [line(account=" ")]):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_lines(payload)

    def test_earliest_date_is_configurable(self):
        minimum = date(2030, 1, 1)
        validate_date(minimum, minimum)
        validate_date(date(1900, 1, 1))
        with self.assertRaises(ValueError):
            validate_date(date(2029, 12, 31), minimum)

    def test_cli_exit_codes(self):
        root = Path(__file__).resolve().parent
        for example, expected in [("balanced", 0), ("draft", 1)]:
            with self.subTest(example=example):
                result = subprocess.run(
                    [sys.executable, "opening_balance.py", f"{example}.json", "--posting"],
                    cwd=root, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, expected)
                if expected == 0:
                    self.assertEqual(json.loads(result.stdout)["totals"], [{"unit": "DEMO", "net_cents": 0}])
                else:
                    self.assertIn("required", result.stderr)


if __name__ == "__main__":
    unittest.main()
