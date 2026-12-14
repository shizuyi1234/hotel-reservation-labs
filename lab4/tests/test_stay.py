"""Table-driven tests of the half-open stay interval and field validation."""

import unittest
from datetime import date

from hotel.domain import BusinessError, Stay

FIRST = "2026-01-01"
NEXT = "2026-01-02"


class StayTests(unittest.TestCase):
    def test_valid_intervals(self):
        cases = (
            ("single", Stay(FIRST, NEXT, 1, 1), None, 90, [FIRST]),
            ("leap", Stay("2028-02-28", "2028-03-01", 2, 1), None, 90,
             ["2028-02-28", "2028-02-29"]),
            ("new year", Stay("2026-12-31", "2027-01-02", 1000, 1000), None, 90,
             ["2026-12-31", "2027-01-01"]),
            ("arrival today", Stay(FIRST, NEXT, 1, 2), date(2026, 1, 1), 90, [FIRST]),
            ("custom limit", Stay(FIRST, NEXT, 1, 1), None, 1, [FIRST]),
        )
        for name, stay, earliest, limit, expected in cases:
            with self.subTest(name=name):
                self.assertEqual(stay.days(earliest, limit), expected)

    def test_maximum_nights(self):
        days = Stay(FIRST, "2026-04-01", 1, 1).days()
        self.assertEqual((len(days), days[0], days[-1]), (90, FIRST, "2026-03-31"))

    def test_rejected_intervals(self):
        cases = (
            ("same day", Stay(FIRST, FIRST, 1, 1), None, {"退房日"}),
            ("reverse dates", Stay(NEXT, FIRST, 1, 1), None, {"退房日"}),
            ("over 90", Stay(FIRST, "2026-04-02", 1, 1), None, {"退房日"}),
            ("past", Stay(FIRST, NEXT, 1, 1), date(2026, 1, 2), {"入住日"}),
            ("wrong separators", Stay("2026/01/01", NEXT, 1, 1), None, {"入住日"}),
            ("non-leap February", Stay("2027-02-28", "2027-02-29", 1, 1), None, {"退房日"}),
            ("no people", Stay(FIRST, NEXT, 0, 1), None, {"人数"}),
            ("too many rooms", Stay(FIRST, NEXT, 1, 1001), None, {"间数"}),
            ("bool is not integer", Stay(FIRST, NEXT, True, 1), None, {"人数"}),
            ("all invalid", Stay(None, "?", "2", 0), None, {"入住日", "退房日", "人数", "间数"}),
        )
        for name, stay, earliest, fields in cases:
            with self.subTest(name=name):
                with self.assertRaises(BusinessError) as caught:
                    stay.days(earliest)
                self.assertEqual(caught.exception.code, "invalid")
                self.assertEqual(set(caught.exception.details), fields)
