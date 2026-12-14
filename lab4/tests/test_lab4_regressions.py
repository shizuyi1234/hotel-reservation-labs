"""Regression checks using public application services and in-memory SQLite."""

import unittest
from datetime import datetime

from hotel.app import DEMO_PASSWORD, Application, seed
from hotel.domain import BEIJING, BusinessError, Stay


class Lab4Regressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        clock = lambda: datetime(2026, 12, 14, 10, tzinfo=BEIJING)
        cls.app = Application(":memory:", clock)
        cls.addClassCleanup(cls.app.close)
        seed(cls.app)
        cls.staff = cls.app.accounts.login("frontdesk", DEMO_PASSWORD)
        cls.stay = Stay("2026-12-14", "2026-12-16", 1, 1)

    def test_search_blank_optional_filter_is_omitted(self):
        original = self.app.search.find("南京", self.stay)
        self.assertEqual(len(original), 2)
        self.assertEqual(self.app.search.find("南京", self.stay, " \t "), original)
        self.assertEqual(
            [row["room_name"] for row in self.app.search.find("南京", self.stay, " 双床房 ")],
            ["双床房"],
        )

    def test_search_rejects_non_string_filter(self):
        with self.assertRaises(BusinessError) as caught:
            self.app.search.find("南京", self.stay, room_name=0)
        self.assertEqual(caught.exception.code, "invalid")
        self.assertIn("房型", caught.exception.details)

    def test_statistics_requires_both_dates(self):
        valid = self.app.queries.statistics(self.staff, "2026-12-14", "2026-12-16")
        self.assertEqual(valid["new_orders"], 0)
        for first, end in ((None, "2026-12-16"), ("2026-12-14", None), (None, None)):
            with self.subTest(first=first, end=end):
                with self.assertRaises(BusinessError) as caught:
                    self.app.queries.statistics(self.staff, first, end)
                self.assertEqual(caught.exception.code, "date")

    def test_inventory_accepts_last_day_with_representable_successor(self):
        self.app.catalog.save_inventory(self.staff, 1, "9999-12-30", 2, 12345)
        rows = self.app.catalog.inventory(self.staff, 1, "9999-12-30", "9999-12-31")
        self.assertEqual([(row["day"], row["total"], row["price"]) for row in rows],
                         [("9999-12-30", 2, 12345)])
        with self.assertRaises(BusinessError) as caught:
            self.app.catalog.save_inventory(self.staff, 1, "9999-12-31", 2, 12345)
        self.assertEqual(caught.exception.code, "date")

    def test_order_filters_still_allow_open_ranges(self):
        customer = self.app.accounts.login("customer", DEMO_PASSWORD)
        self.assertEqual(
            self.app.queries.list_orders(customer, created_from="2026-12-14"), []
        )
