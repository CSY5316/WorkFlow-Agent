
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing

from modules.recurring_tasks import ensure_recurring_rule_table


class TestRecurringRuleTable(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_table_is_created(self):
        ensure_recurring_rule_table(self.db_path)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            result = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name = 'recurring_rules'
                """
            ).fetchone()

        self.assertIsNotNone(result)

    def test_table_has_required_columns(self):
        ensure_recurring_rule_table(self.db_path)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            columns = [
                row[1]
                for row in conn.execute(
                    "PRAGMA table_info(recurring_rules)"
                ).fetchall()
            ]

        expected_columns = [
            "id",
            "title",
            "category",
            "importance",
            "frequency",
            "weekday",
            "day_of_month",
            "next_due_date",
            "last_generated_date",
            "is_active",
            "created_at"
        ]

        for column in expected_columns:
            self.assertIn(column, columns)

    def test_table_creation_is_idempotent(self):
        ensure_recurring_rule_table(self.db_path)

        # 같은 함수를 다시 실행해도 오류가 없어야 한다.
        ensure_recurring_rule_table(self.db_path)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            count = conn.execute(
                """
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'table'
                  AND name = 'recurring_rules'
                """
            ).fetchone()[0]

        self.assertEqual(count, 1)

    def test_recurring_rule_can_be_saved(self):
        ensure_recurring_rule_table(self.db_path)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.execute(
                """
                INSERT INTO recurring_rules (
                    title,
                    category,
                    importance,
                    frequency,
                    next_due_date
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "ERP 공부하기",
                    "학습",
                    "높음",
                    "매일",
                    "2026-12-03"
                )
            )

            conn.commit()

            result = conn.execute(
                """
                SELECT title, category, importance,
                       frequency, next_due_date
                FROM recurring_rules
                """
            ).fetchone()

        self.assertEqual(
            result,
            (
                "ERP 공부하기",
                "학습",
                "높음",
                "매일",
                "2026-12-03"
            )
        )


if __name__ == "__main__":
    unittest.main()
