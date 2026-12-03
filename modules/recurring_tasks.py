
from calendar import monthrange
from datetime import date, timedelta
import sqlite3


# ==================================================
# 다음 반복 업무 날짜 계산
# ==================================================

def calculate_next_due_date(
    current_due_date,
    frequency,
    weekday=None,
    day_of_month=None
):
    """반복 주기에 따라 다음 업무 마감일을 계산한다."""

    # 문자열 날짜를 date 객체로 변환
    if isinstance(current_due_date, str):
        try:
            current_due_date = date.fromisoformat(
                current_due_date
            )
        except ValueError:
            raise ValueError(
                "날짜는 YYYY-MM-DD 형식이어야 합니다."
            )

    if not isinstance(current_due_date, date):
        raise TypeError(
            "마감일은 date 객체 또는 문자열이어야 합니다."
        )

    # 매일
    if frequency == "매일":
        return current_due_date + timedelta(days=1)

    # 매주
    elif frequency == "매주":
        if weekday is None or not 0 <= weekday <= 6:
            raise ValueError(
                "요일은 0부터 6까지 지정해야 합니다."
            )

        days_ahead = (
            weekday - current_due_date.weekday()
        ) % 7

        # 현재 날짜와 같은 요일이면 다음 주로 설정
        if days_ahead == 0:
            days_ahead = 7

        return current_due_date + timedelta(
            days=days_ahead
        )

    # 매월
    elif frequency == "매월":
        if day_of_month is None:
            day_of_month = current_due_date.day

        if not 1 <= day_of_month <= 31:
            raise ValueError(
                "매월 반복 일자는 1~31일이어야 합니다."
            )

        # 다음 달 계산
        if current_due_date.month == 12:
            next_year = current_due_date.year + 1
            next_month = 1
        else:
            next_year = current_due_date.year
            next_month = current_due_date.month + 1

        # 다음 달의 실제 마지막 날짜 확인
        last_day = monthrange(
            next_year,
            next_month
        )[1]

        # 해당 월에 지정한 날짜가 없으면 마지막 날로 조정
        next_day = min(day_of_month, last_day)

        return date(
            next_year,
            next_month,
            next_day
        )

    else:
        raise ValueError(
            "반복 주기는 매일, 매주, 매월 중 하나여야 합니다."
        )


# ==================================================
# 반복 업무 규칙 데이터베이스 생성
# ==================================================

def ensure_recurring_rule_table(db_path):
    """반복 업무 규칙을 저장할 SQLite 테이블을 생성한다."""

    conn = sqlite3.connect(
        str(db_path),
        timeout=10
    )

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recurring_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                importance TEXT NOT NULL DEFAULT '보통',
                frequency TEXT NOT NULL,
                weekday INTEGER,
                day_of_month INTEGER,
                next_due_date TEXT NOT NULL,
                last_generated_date TEXT,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
                    DEFAULT (datetime('now', 'localtime'))
            )
        """)

        conn.commit()

    finally:
        conn.close()


def create_recurring_rule(
    db_path,
    title,
    category,
    frequency,
    first_due_date,
    importance="보통",
    weekday=None,
    day_of_month=None
):
    """새로운 반복 업무 규칙을 데이터베이스에 등록한다."""

    # 업무명 확인
    title = title.strip()

    if not title:
        raise ValueError("업무명을 입력해야 합니다.")

    # 반복 주기 확인
    if frequency not in ["매일", "매주", "매월"]:
        raise ValueError("올바른 반복 주기를 선택해 주세요.")

    # 중요도 확인
    if importance not in ["높음", "보통", "낮음"]:
        raise ValueError("올바른 중요도를 선택해 주세요.")

    # 날짜 변환
    if isinstance(first_due_date, str):
        try:
            first_due_date = date.fromisoformat(first_due_date)
        except ValueError:
            raise ValueError("날짜는 YYYY-MM-DD 형식이어야 합니다.")

    if not isinstance(first_due_date, date):
        raise TypeError("최초 마감일은 날짜 형식이어야 합니다.")

    # 매주 반복 요일 설정
    if frequency == "매주":
        if weekday is None:
            weekday = first_due_date.weekday()

        if not 0 <= weekday <= 6:
            raise ValueError("요일은 0부터 6까지 지정해야 합니다.")

    else:
        weekday = None

    # 매월 반복 날짜 설정
    if frequency == "매월":
        if day_of_month is None:
            day_of_month = first_due_date.day

        if not 1 <= day_of_month <= 31:
            raise ValueError("반복 날짜는 1~31일이어야 합니다.")

    else:
        day_of_month = None

    # 반복 규칙 테이블 확인
    ensure_recurring_rule_table(db_path)

    # 데이터베이스 등록
    conn = sqlite3.connect(str(db_path), timeout=10)

    try:
        cursor = conn.execute(
            """
            INSERT INTO recurring_rules (
                title,
                category,
                importance,
                frequency,
                weekday,
                day_of_month,
                next_due_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                category,
                importance,
                frequency,
                weekday,
                day_of_month,
                first_due_date.isoformat()
            )
        )

        conn.commit()

        return cursor.lastrowid

    finally:
        conn.close()


# ==================================================
# 반복 업무 자동 생성
# ==================================================

def generate_due_recurring_tasks(db_path, today=None):
    """생성 예정일이 된 반복 업무를 tasks 테이블에 등록한다."""

    if today is None:
        today = date.today()

    if isinstance(today, str):
        try:
            today = date.fromisoformat(today)
        except ValueError:
            raise ValueError("기준 날짜는 YYYY-MM-DD 형식이어야 합니다.")

    if not isinstance(today, date):
        raise TypeError("기준 날짜는 date 객체 또는 문자열이어야 합니다.")

    ensure_recurring_rule_table(db_path)

    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row

    try:
        # 기존 tasks 테이블 확인
        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()
        ]

        if not columns:
            raise sqlite3.Error("tasks 테이블을 찾을 수 없습니다.")

        # 반복 규칙과 생성된 업무를 연결하는 컬럼 추가
        if "recurring_rule_id" not in columns:
            conn.execute("""
                ALTER TABLE tasks
                ADD COLUMN recurring_rule_id INTEGER
            """)

        # 같은 반복 규칙에서 같은 마감일 업무가 중복 생성되지 않도록 설정
        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_tasks_recurring_occurrence
            ON tasks(recurring_rule_id, due_date)
            WHERE recurring_rule_id IS NOT NULL
        """)

        generated_count = 0

        # 활성화된 반복 규칙 조회
        rules = conn.execute(
            """
            SELECT *
            FROM recurring_rules
            WHERE is_active = 1
              AND next_due_date <= ?
            ORDER BY id
            """,
            (today.isoformat(),)
        ).fetchall()

        with conn:
            for rule in rules:

                scheduled_date = date.fromisoformat(
                    rule["next_due_date"]
                )

                last_generated_date = rule["last_generated_date"]

                # 생성 예정일이 오늘 이하인 업무를 처리
                while scheduled_date <= today:

                    # 실제 업무 등록
                    cursor = conn.execute(
                        """
                        INSERT OR IGNORE INTO tasks (
                            title,
                            category,
                            due_date,
                            status,
                            importance,
                            created_at,
                            recurring_rule_id
                        )
                        VALUES (
                            ?, ?, ?, '미완료', ?, 
                            datetime('now', 'localtime'), ?
                        )
                        """,
                        (
                            rule["title"],
                            rule["category"],
                            scheduled_date.isoformat(),
                            rule["importance"],
                            rule["id"]
                        )
                    )

                    if cursor.rowcount == 1:
                        generated_count += 1

                    last_generated_date = scheduled_date.isoformat()

                    # 다음 반복 날짜 계산
                    scheduled_date = calculate_next_due_date(
                        scheduled_date,
                        rule["frequency"],
                        weekday=rule["weekday"],
                        day_of_month=rule["day_of_month"]
                    )

                # 반복 규칙의 다음 생성일 갱신
                conn.execute(
                    """
                    UPDATE recurring_rules
                    SET next_due_date = ?,
                        last_generated_date = ?
                    WHERE id = ?
                    """,
                    (
                        scheduled_date.isoformat(),
                        last_generated_date,
                        rule["id"]
                    )
                )

        return generated_count

    finally:
        conn.close()

def get_recurring_rules(db_path, include_inactive=True):
    """등록된 정기 업무 규칙을 조회한다."""
    ensure_recurring_rule_table(db_path)

    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row

    try:
        if include_inactive:
            rows = conn.execute("""
                SELECT *
                FROM recurring_rules
                ORDER BY is_active DESC, next_due_date ASC, id ASC
            """).fetchall()
        else:
            rows = conn.execute("""
                SELECT *
                FROM recurring_rules
                WHERE is_active = 1
                ORDER BY next_due_date ASC, id ASC
            """).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()

def update_recurring_rule_status(db_path, rule_id, is_active):
    """정기 업무 규칙을 활성화하거나 중지한다."""

    if not isinstance(is_active, bool):
        raise ValueError("is_active는 True 또는 False여야 합니다.")

    ensure_recurring_rule_table(db_path)

    conn = sqlite3.connect(str(db_path), timeout=10)

    try:
        cursor = conn.execute(
            """
            UPDATE recurring_rules
            SET is_active = ?
            WHERE id = ?
            """,
            (1 if is_active else 0, rule_id)
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:
        conn.close()