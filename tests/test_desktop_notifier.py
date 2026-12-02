
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing

from modules.desktop_notifier import (
    ensure_notification_table,
    send_desktop_notification_once
)


class TestDesktopNotifier(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"

        self.notifications = []

        def fake_notifier(title, message):
            self.notifications.append((title, message))

        self.fake_notifier = fake_notifier

        ensure_notification_table(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_first_notification_is_sent(self):
        result = send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        self.assertTrue(result)
        self.assertEqual(len(self.notifications), 1)

    def test_duplicate_notification_is_blocked(self):
        first_result = send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        second_result = send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        self.assertTrue(first_result)
        self.assertFalse(second_result)
        self.assertEqual(len(self.notifications), 1)

    def test_new_alert_stage_is_sent(self):
        send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "마감 예정",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        result = send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        self.assertTrue(result)
        self.assertEqual(len(self.notifications), 2)

    def test_different_task_is_sent(self):
        send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        result = send_desktop_notification_once(
            self.db_path,
            2,
            "2026-12-03",
            "내일 마감",
            "토익 공부하기",
            notifier=self.fake_notifier
        )

        self.assertTrue(result)
        self.assertEqual(len(self.notifications), 2)

    def test_missing_due_date_is_not_sent(self):
        result = send_desktop_notification_once(
            self.db_path,
            1,
            None,
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        self.assertFalse(result)
        self.assertEqual(len(self.notifications), 0)

    def test_failed_notification_can_be_retried(self):
        def failing_notifier(title, message):
            raise RuntimeError("알림 발송 실패")

        with self.assertRaises(RuntimeError):
            send_desktop_notification_once(
                self.db_path,
                1,
                "2026-12-03",
                "내일 마감",
                "ERP 공부하기",
                notifier=failing_notifier
            )

        result = send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        self.assertTrue(result)
        self.assertEqual(len(self.notifications), 1)

    def test_notification_history_is_saved(self):
        send_desktop_notification_once(
            self.db_path,
            1,
            "2026-12-03",
            "내일 마감",
            "ERP 공부하기",
            notifier=self.fake_notifier
        )

        with closing(
            sqlite3.connect(str(self.db_path))
        ) as conn:
            count = conn.execute(
                """
                SELECT COUNT(*)
                FROM desktop_notification_history
                """
            ).fetchone()[0]

        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
