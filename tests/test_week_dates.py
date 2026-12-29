import os
import sys
import unittest
from datetime import date

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src', 'backend'))

from step2_map_items import parse_date_range
from week_dates import format_week, normalize_week, overlapping_weeks, resolve_week, week_bounds


def _bounds(date_range, today=None):
    start, end = week_bounds(parse_date_range(date_range, today=today))
    return start.isoformat(), end.isoformat()


class TestParseDateRange(unittest.TestCase):

    def test_years_resolve_around_today(self):
        for date_range, today, expected in (
            ("12-29 01-12", date(2026, 12, 28), ("2026-12-29", "2027-01-12")),
            ("12-29 01-12", date(2027, 1, 2), ("2026-12-29", "2027-01-12")),
            ("01-05 01-12", date(2026, 12, 30), ("2027-01-05", "2027-01-12")),
            ("06-16 06-23", date(2026, 6, 12), ("2026-06-16", "2026-06-23")),
        ):
            with self.subTest(date_range=date_range, today=today):
                self.assertEqual(_bounds(date_range, today), expected)

    def test_explicit_years_ignore_today(self):
        for today in (date(2025, 7, 1), date(2027, 1, 2), date(2031, 1, 1)):
            with self.subTest(today=today):
                self.assertEqual(_bounds("2025-07-15 2025-07-29", today), ("2025-07-15", "2025-07-29"))

    def test_leap_day(self):
        self.assertEqual(_bounds("02-29 03-07", date(2028, 2, 25)), ("2028-02-29", "2028-03-07"))

    def test_bad_input_raises(self):
        for bad in ("", "06-16", "06-16 06-23 06-30", "June 16", "13-01 13-08", "06-31 07-07",
                    "2026-06-23 2026-06-16"):
            with self.subTest(bad):
                with self.assertRaises(ValueError):
                    parse_date_range(bad, today=date(2026, 6, 12))


class TestResolveWeek(unittest.TestCase):

    def test_year_on_one_side_fixes_the_other(self):
        today = date(2030, 6, 1)
        expected = (date(2026, 12, 29), date(2027, 1, 12))
        self.assertEqual(week_bounds(resolve_week((12, 29, 2026), (1, 12, None), today=today)), expected)
        self.assertEqual(week_bounds(resolve_week((12, 29, None), (1, 12, 2027), today=today)), expected)


class TestNormalizeWeek(unittest.TestCase):

    def test_yearless_dict_and_string_use_the_same_rule(self):
        today = date(2027, 1, 2)
        expected = resolve_week((12, 29, 2026), (1, 12, 2027))
        yearless = {"start_month": "December", "start_day": 29, "end_month": "January", "end_day": 12}
        self.assertEqual(normalize_week(yearless, today=today), expected)
        self.assertEqual(normalize_week("December 29th - January 12th", today=today), expected)

    def test_round_trips_formatted_labels(self):
        for start, end in (((9, 1, 2025), (9, 8, 2025)), ((12, 29, 2026), (1, 12, 2027))):
            week = resolve_week(start, end)
            self.assertEqual(normalize_week(format_week(week), today=date(2031, 6, 1)), week)


class TestOverlappingWeeks(unittest.TestCase):

    def setUp(self):
        self.long = resolve_week((12, 29, 2026), (1, 12, 2027))
        self.before = resolve_week((12, 22, 2026), (12, 29, 2026))

    def test_window_inside_an_archived_one(self):
        edited = resolve_week((1, 5, 2027), (1, 12, 2027))
        self.assertEqual(overlapping_weeks(edited, [self.long, self.before]), [self.long])

    def test_shared_boundary_and_same_start_do_not_overlap(self):
        self.assertEqual(overlapping_weeks(self.long, [self.long, self.before]), [])


if __name__ == '__main__':
    unittest.main()
