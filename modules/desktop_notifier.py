
from pathlib import Path
import sqlite3
from contextlib import closing


def ensure_notification_table(db_path):
    """알림 발송 기록을 저장할 테이블을 생성한다."""

    with closing(
        sqlite3.connect(str(db_path), timeout=10)
    ) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS desktop_notification_history (
                    task_id INTEGER NOT NULL,
                    due_date TEXT NOT NULL,
                    alert_label TEXT NOT NULL,
                    notified_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime')),
                    PRIMARY KEY (task_id, due_date, alert_label)
                )
            """)


def send_windows_notification(title, message):
    """Windows 바탕화면 알림을 발송한다."""

    from windows_toasts import Toast, WindowsToaster

    toaster = WindowsToaster("WorkFlow Agent")

    toast = Toast()
    toast.text_fields = [
        title,
        message
    ]

    toaster.show_toast(toast)


def send_desktop_notification_once(
    db_path,
    task_id,
    due_date,
    alert_label,
    message,
    notifier=None
):
    """같은 업무의 같은 마감 알림을 한 번만 발송한다."""

    if not due_date:
        return False

    db_path = Path(db_path)

    ensure_notification_table(db_path)

    # 알림 발송 기록 저장
    with closing(
        sqlite3.connect(str(db_path), timeout=10)
    ) as conn:
        with conn:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO desktop_notification_history
                (task_id, due_date, alert_label)
                VALUES (?, ?, ?)
                """,
                (
                    task_id,
                    due_date,
                    alert_label
                )
            )

            should_send = cursor.rowcount == 1

    # 이미 발송한 알림이면 종료
    if not should_send:
        return False

    try:
        if notifier is None:
            send_windows_notification(
                "WorkFlow Agent",
                f"{alert_label}: {message}"
            )
        else:
            notifier(
                "WorkFlow Agent",
                f"{alert_label}: {message}"
            )

    except Exception:
        # 발송 실패 시 기록 삭제 후 재시도 가능하도록 처리
        with closing(
            sqlite3.connect(str(db_path), timeout=10)
        ) as conn:
            with conn:
                conn.execute(
                    """
                    DELETE FROM desktop_notification_history
                    WHERE task_id = ?
                      AND due_date = ?
                      AND alert_label = ?
                    """,
                    (
                        task_id,
                        due_date,
                        alert_label
                    )
                )

        raise

    return True
