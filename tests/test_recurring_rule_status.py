
import sqlite3
import tempfile
import unittest
from pathlib import Path

from modules.recurring_tasks import (
    ensure_recurring_rule_table,
    update_recurring_rule_status,
    get_recurring_rules,
)


class TestRecurringRuleStatus(unittest.TestCase):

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
            VALUES (
                'ERP 공부하기', '학습', '높음',
                '매일', '2026-12-03', 1
            )
        """)

        conn.commit()
        conn.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_pause_recurring_rule(self):
        result = update_recurring_rule_status(
            self.db_path, 1, False
        )

        rules = get_recurring_rules(self.db_path)

        self.assertTrue(result)
        self.assertEqual(rules[0]["is_active"], 0)

    def test_activate_recurring_rule(self):
        update_recurring_rule_status(
            self.db_path, 1, False
        )

        result = update_recurring_rule_status(
            self.db_path, 1, True
        )

        rules = get_recurring_rules(self.db_path)

        self.assertTrue(result)
        self.assertEqual(rules[0]["is_active"], 1)

    def test_invalid_rule_id(self):
        result = update_recurring_rule_status(
            self.db_path, 999, False
        )

        self.assertFalse(result)

    def test_invalid_status_type(self):
        with self.assertRaises(ValueError):
            update_recurring_rule_status(
                self.db_path, 1, 1
            )


if __name__ == "__main__":
    unittest.main()
