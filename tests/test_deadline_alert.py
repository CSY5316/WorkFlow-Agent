
import unittest
from datetime import date

from modules.deadline_alert import get_deadline_alert


class TestDeadlineAlert(unittest.TestCase):

    def setUp(self):
        self.today = date(2026, 12, 2)

    def test_overdue(self):
        result = get_deadline_alert(
            "2026-12-01", "미완료", self.today
        )
        self.assertEqual(result["level"], "긴급")
        self.assertEqual(result["label"], "기한 초과")

    def test_due_today(self):
        result = get_deadline_alert(
            "2026-12-02", "미완료", self.today
        )
        self.assertEqual(result["level"], "긴급")
        self.assertEqual(result["label"], "오늘 마감")

    def test_due_tomorrow(self):
        result = get_deadline_alert(
            "2026-12-03", "미완료", self.today
        )
        self.assertEqual(result["level"], "높음")
        self.assertEqual(result["label"], "내일 마감")

    def test_due_within_three_days(self):
        result = get_deadline_alert(
            "2026-12-05", "미완료", self.today
        )
        self.assertEqual(result["level"], "높음")
        self.assertEqual(result["label"], "마감 임박")

    def test_due_within_seven_days(self):
        result = get_deadline_alert(
            "2026-12-09", "미완료", self.today
        )
        self.assertEqual(result["level"], "보통")
        self.assertEqual(result["label"], "마감 예정")

    def test_due_after_seven_days(self):
        result = get_deadline_alert(
            "2026-12-10", "미완료", self.today
        )
        self.assertIsNone(result)

    def test_completed_task(self):
        result = get_deadline_alert(
            "2026-12-02", "완료", self.today
        )
        self.assertIsNone(result)

    def test_no_due_date(self):
        result = get_deadline_alert(
            None, "미완료", self.today
        )
        self.assertIsNone(result)

    def test_invalid_date(self):
        result = get_deadline_alert(
            "잘못된 날짜", "미완료", self.today
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
