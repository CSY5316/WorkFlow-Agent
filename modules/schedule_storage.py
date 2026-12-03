
import json
import sqlite3
from datetime import datetime
from pathlib import Path


# 프로젝트 경로
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "workflow.db"


def get_connection():
    """SQLite 데이터베이스 연결"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    return sqlite3.connect(DB_PATH)


def ensure_schedule_table():
    """저장된 시간표 테이블 생성"""

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS saved_schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_date TEXT NOT NULL,
                schedule_name TEXT NOT NULL,
                start_time TEXT NOT NULL,
                finish_time TEXT NOT NULL,
                total_work_minutes INTEGER NOT NULL,
                total_break_minutes INTEGER NOT NULL,
                schedule_data TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()


def save_schedule(schedule_result, schedule_name="오늘의 시간표"):
    """생성한 시간표 저장"""

    if not isinstance(schedule_result, dict):
        raise ValueError("올바른 시간표 데이터가 아닙니다.")

    schedule = schedule_result.get("schedule")

    if not isinstance(schedule, list):
        raise ValueError("저장할 시간표 목록이 없습니다.")

    ensure_schedule_table()

    now = datetime.now()

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO saved_schedules (
                schedule_date,
                schedule_name,
                start_time,
                finish_time,
                total_work_minutes,
                total_break_minutes,
                schedule_data,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now.strftime("%Y-%m-%d"),
            str(schedule_name),
            str(schedule_result.get("start_time", "")),
            str(schedule_result.get("finish_time", "")),
            int(schedule_result.get("total_work_minutes", 0)),
            int(schedule_result.get("total_break_minutes", 0)),
            json.dumps(schedule, ensure_ascii=False),
            now.strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()

        return cursor.lastrowid


def get_saved_schedules():
    """저장된 시간표 목록 조회"""

    ensure_schedule_table()

    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                id,
                schedule_date,
                schedule_name,
                start_time,
                finish_time,
                total_work_minutes,
                total_break_minutes,
                created_at
            FROM saved_schedules
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def load_schedule(schedule_id):
    """선택한 시간표 불러오기"""

    ensure_schedule_table()

    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT *
            FROM saved_schedules
            WHERE id = ?
        """, (int(schedule_id),)).fetchone()

        if row is None:
            return None

        result = dict(row)

        result["schedule"] = json.loads(
            result.pop("schedule_data")
        )

        return result
