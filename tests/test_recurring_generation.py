
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing

from modules.recurring_tasks import (
    create_recurring_rule,
    generate_due_recurring_tasks
)


class TestRecurringGeneration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"

        # 테스트용 업무 테이블 생성
        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.execute("""
                CREATE TABLE tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    due_date TEXT,
                    status TEXT NOT NULL,
                    importance TEXT NOT NULL DEFAULT '보통',
                    created_at TEXT
                )
            """)
            conn.commit()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_due_task_is_generated(self):
        create_recurring_rule(
            self.db_path,
            "ERP 공부하기",
            "학습",
            "매일",
            "2026-12-03",
            "높음"
        )

        result = generate_due_recurring_tasks(
            self.db_path,
            today="2026-12-03"
        )

        self.assertEqual(result, 1)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            task = conn.execute(
                "SELECT title, due_date, status FROM tasks"
            ).fetchone()

        self.assertEqual(
            task,
            ("ERP 공부하기", "2026-12-03", "미완료")
        )

    def test_duplicate_generation_is_prevented(self):
        create_recurring_rule(
            self.db_path,
            "ERP 공부하기",
            "학습",
            "매일",
            "2026-12-03"
        )

        first_result = generate_due_recurring_tasks(
            self.db_path,
            today="2026-12-03"
        )

        second_result = generate_due_recurring_tasks(
            self.db_path,
            today="2026-12-03"
        )

        self.assertEqual(first_result, 1)
        self.assertEqual(second_result, 0)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM tasks"
            ).fetchone()[0]

        self.assertEqual(count, 1)

    def test_missed_tasks_are_generated(self):
        create_recurring_rule(
            self.db_path,
            "ERP 공부하기",
            "학습",
            "매일",
            "2026-12-01"
        )

        result = generate_due_recurring_tasks(
            self.db_path,
            today="2026-12-03"
        )

        self.assertEqual(result, 3)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            dates = conn.execute(
                """
                SELECT due_date
                FROM tasks
                ORDER BY due_date
                """
            ).fetchall()

        self.assertEqual(
            dates,
            [
                ("2026-12-01",),
                ("2026-12-02",),
                ("2026-12-03",)
            ]
        )

    def test_next_due_date_is_updated(self):
        rule_id = create_recurring_rule(
            self.db_path,
            "ERP 공부하기",
            "학습",
            "매일",
            "2026-12-03"
        )

        generate_due_recurring_tasks(
            self.db_path,
            today="2026-12-03"
        )

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            next_date = conn.execute(
                """
                SELECT next_due_date
                FROM recurring_rules
                WHERE id = ?
                """,
                (rule_id,)
            ).fetchone()[0]

        self.assertEqual(next_date, "2026-12-04")

    def test_future_task_is_not_generated(self):
        create_recurring_rule(
            self.db_path,
            "ERP 공부하기",
            "학습",
            "매일",
            "2026-12-05"
        )

        result = generate_due_recurring_tasks(
            self.db_path,
            today="2026-12-03"
        )

        self.assertEqual(result, 0)

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM tasks"
            ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_inactive_rule_is_not_generated(self):
        rule_id = create_recurring_rule(
            self.db_path,
            "ERP 공부하기",
            "학습",
            "매일",
            "2026-12-03"
        )

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.execute(
                """
                UPDATE recurring_rules
                SET is_active = 0
                WHERE id = ?
                """,
                (rule_id,)
            )
            conn.commit()

        result = generate_due_recurring_tasks(
            self.db_path,
            today="2026-12-03"
        )

        self.assertEqual(result, 0)


if __name__ == "__main__":
    unittest.main()
