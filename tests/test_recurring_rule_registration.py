
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing

from modules.recurring_tasks import create_recurring_rule


class TestRecurringRuleRegistration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_daily_rule_can_be_saved(self):
        rule_id = create_recurring_rule(
            self.db_path,
            "ERP 공부하기",
            "학습",
            "매일",
            "2026-12-04",
            "높음"
        )

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            result = conn.execute(
                """
                SELECT title, category, importance,
                       frequency, next_due_date
                FROM recurring_rules
                WHERE id = ?
                """,
                (rule_id,)
            ).fetchone()

        self.assertEqual(
            result,
            (
                "ERP 공부하기",
                "학습",
                "높음",
                "매일",
                "2026-12-04"
            )
        )

    def test_weekly_rule_saves_weekday(self):
        rule_id = create_recurring_rule(
            self.db_path,
            "취업 공고 확인",
            "취업",
            "매주",
            "2026-12-07"
        )

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            result = conn.execute(
                "SELECT weekday FROM recurring_rules WHERE id = ?",
                (rule_id,)
            ).fetchone()

        self.assertEqual(result[0], 0)

    def test_monthly_rule_saves_day(self):
        rule_id = create_recurring_rule(
            self.db_path,
            "월간 계획 작성",
            "개인",
            "매월",
            "2027-01-15"
        )

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            result = conn.execute(
                "SELECT day_of_month FROM recurring_rules WHERE id = ?",
                (rule_id,)
            ).fetchone()

        self.assertEqual(result[0], 15)

    def test_empty_title_is_rejected(self):
        with self.assertRaises(ValueError):
            create_recurring_rule(
                self.db_path,
                "   ",
                "학습",
                "매일",
                "2026-12-04"
            )

    def test_invalid_frequency_is_rejected(self):
        with self.assertRaises(ValueError):
            create_recurring_rule(
                self.db_path,
                "ERP 공부하기",
                "학습",
                "매년",
                "2026-12-04"
            )

    def test_invalid_importance_is_rejected(self):
        with self.assertRaises(ValueError):
            create_recurring_rule(
                self.db_path,
                "ERP 공부하기",
                "학습",
                "매일",
                "2026-12-04",
                "매우 높음"
            )

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(ValueError):
            create_recurring_rule(
                self.db_path,
                "ERP 공부하기",
                "학습",
                "매일",
                "잘못된 날짜"
            )


if __name__ == "__main__":
    unittest.main()
