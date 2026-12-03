
import unittest
from datetime import date

from modules.recurring_tasks import calculate_next_due_date


class TestRecurringTasks(unittest.TestCase):

    def test_daily(self):
        result = calculate_next_due_date(
            date(2026, 12, 2),
            "매일"
        )

        self.assertEqual(result, date(2026, 12, 3))

    def test_weekly_next_monday(self):
        result = calculate_next_due_date(
            date(2026, 12, 2),
            "매주",
            weekday=0
        )

        self.assertEqual(result, date(2026, 12, 7))

    def test_weekly_same_day_next_week(self):
        result = calculate_next_due_date(
            date(2026, 12, 2),
            "매주",
            weekday=2
        )

        self.assertEqual(result, date(2026, 12, 9))

    def test_monthly_specific_day(self):
        result = calculate_next_due_date(
            date(2026, 12, 2),
            "매월",
            day_of_month=15
        )

        self.assertEqual(result, date(2027, 1, 15))

    def test_monthly_last_day_non_leap_year(self):
        result = calculate_next_due_date(
            date(2027, 1, 31),
            "매월",
            day_of_month=31
        )

        self.assertEqual(result, date(2027, 2, 28))

    def test_monthly_last_day_leap_year(self):
        result = calculate_next_due_date(
            date(2028, 1, 31),
            "매월",
            day_of_month=31
        )

        self.assertEqual(result, date(2028, 2, 29))

    def test_year_change(self):
        result = calculate_next_due_date(
            date(2026, 12, 20),
            "매월",
            day_of_month=15
        )

        self.assertEqual(result, date(2027, 1, 15))

    def test_string_date_input(self):
        result = calculate_next_due_date(
            "2026-12-02",
            "매일"
        )

        self.assertEqual(result, date(2026, 12, 3))

    def test_invalid_frequency(self):
        with self.assertRaises(ValueError):
            calculate_next_due_date(
                date(2026, 12, 2),
                "매년"
            )


if __name__ == "__main__":
    unittest.main()
