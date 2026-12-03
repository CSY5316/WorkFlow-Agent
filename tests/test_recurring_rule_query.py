import sqlite3
import tempfile
import unittest
from pathlib import Path

from modules.recurring_tasks import (
    ensure_recurring_rule_table,
    get_recurring_rules,
)


class TestRecurringRuleQuery(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"

        ensure_recurring_rule_table(self.db_path)

        conn = sqlite3.connect(self.db_path)

        conn.execute("""
            INSERT INTO recurring_rules (
                title, category, importance, frequency,
                next_due_date, is_active
            )
            VALUES
                ('ERP 공부하기', '학습', '높음', '매일', '2026-12-03', 1),
                ('운동하기', '개인', '보통', '매주', '2026-12-04', 0)
        """)

        conn.commit()
        conn.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_get_all_rules(self):
        rules = get_recurring_rules(self.db_path)

        self.assertEqual(len(rules), 2)
        self.assertEqual(rules[0]["title"], "ERP 공부하기")

    def test_get_active_rules_only(self):
        rules = get_recurring_rules(
            self.db_path,
            include_inactive=False
        )

        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0]["title"], "ERP 공부하기")


if __name__ == "__main__":
    unittest.main()