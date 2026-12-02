
from datetime import date, datetime, timedelta
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "workflow.db"


def initialize_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                due_date TEXT,
                status TEXT NOT NULL DEFAULT '미완료',
                created_at TEXT NOT NULL
            )
        """)


def add_task():
    title = input("업무 이름: ").strip()

    if not title:
        print("업무 이름을 입력해 주세요.")
        return

    category = input("분류 (취업/학습/개인): ").strip() or "개인"
    due_date = input("마감일 (YYYY-MM-DD, 없으면 Enter): ").strip()

    if due_date:
        try:
            date.fromisoformat(due_date)
        except ValueError:
            print("날짜 형식이 올바르지 않습니다.")
            return

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO tasks (title, category, due_date, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                title,
                category,
                due_date or None,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )

    print("업무가 저장되었습니다!")


def show_tasks():
    with sqlite3.connect(DB_PATH) as conn:
        tasks = conn.execute("""
            SELECT id, title, category, due_date, status
            FROM tasks
            ORDER BY
                CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
                due_date,
                id
        """).fetchall()

    if not tasks:
        print("등록된 업무가 없습니다.")
        return

    print("\n====== 업무 목록 ======")

    for task in tasks:
        task_id, title, category, due_date, status = task
        print(f"[{task_id}] {title}")
        print(f"    분류: {category}")
        print(f"    마감일: {due_date or '미정'}")
        print(f"    상태: {status}")


def complete_task():
    show_tasks()

    task_id = input("완료 처리할 업무 번호: ").strip()

    if not task_id.isdigit():
        print("올바른 업무 번호를 입력해 주세요.")
        return

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "UPDATE tasks SET status = '완료' WHERE id = ?",
            (int(task_id),)
        )

    if cursor.rowcount == 0:
        print("해당 업무를 찾을 수 없습니다.")
    else:
        print("업무가 완료 처리되었습니다!")


def delete_task():
    show_tasks()

    task_id = input("삭제할 업무 번호: ").strip()

    if not task_id.isdigit():
        print("올바른 업무 번호를 입력해 주세요.")
        return

    confirm = input("정말 삭제할까요? (y/n): ").strip().lower()

    if confirm != "y":
        print("삭제를 취소했습니다.")
        return

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE id = ?",
            (int(task_id),)
        )

    if cursor.rowcount == 0:
        print("해당 업무를 찾을 수 없습니다.")
    else:
        print("업무가 삭제되었습니다!")


def edit_task():
    show_tasks()

    task_id = input("수정할 업무 번호: ").strip()

    if not task_id.isdigit():
        print("올바른 업무 번호를 입력해 주세요.")
        return

    with sqlite3.connect(DB_PATH) as conn:
        task = conn.execute(
            """
            SELECT title, category, due_date
            FROM tasks
            WHERE id = ?
            """,
            (int(task_id),)
        ).fetchone()

    if task is None:
        print("해당 업무를 찾을 수 없습니다.")
        return

    title, category, due_date = task

    print("\n현재 업무 정보")
    print(f"업무 이름: {title}")
    print(f"분류: {category}")
    print(f"마감일: {due_date or '미정'}")

    new_title = input("새 업무 이름 (유지하려면 Enter): ").strip()
    new_category = input("새 분류 (유지하려면 Enter): ").strip()
    new_due_date = input(
        "새 마감일 (YYYY-MM-DD, 유지하려면 Enter, 삭제하려면 -): "
    ).strip()

    new_title = new_title or title
    new_category = new_category or category

    if not new_due_date:
        new_due_date = due_date
    elif new_due_date == "-":
        new_due_date = None
    else:
        try:
            date.fromisoformat(new_due_date)
        except ValueError:
            print("날짜 형식이 올바르지 않습니다.")
            return

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            UPDATE tasks
            SET title = ?, category = ?, due_date = ?
            WHERE id = ?
            """,
            (new_title, new_category, new_due_date, int(task_id))
        )

    print("업무 정보가 수정되었습니다!")


def show_deadline_status():
    today = date.today()
    seven_days_later = today + timedelta(days=7)

    with sqlite3.connect(DB_PATH) as conn:
        tasks = conn.execute("""
            SELECT id, title, due_date
            FROM tasks
            WHERE status = '미완료'
              AND due_date IS NOT NULL
            ORDER BY due_date, id
        """).fetchall()

        no_due_tasks = conn.execute("""
            SELECT id, title
            FROM tasks
            WHERE status = '미완료'
              AND due_date IS NULL
            ORDER BY id
        """).fetchall()

    print("\n====== 마감 현황 ======")
    print(f"오늘 날짜: {today}")

    if not tasks and not no_due_tasks:
        print("확인할 미완료 업무가 없습니다.")
        return

    for task_id, title, due_date in tasks:
        due = date.fromisoformat(due_date)
        days_left = (due - today).days

        if days_left < 0:
            status = f"기한 초과 {-days_left}일"
        elif days_left == 0:
            status = "오늘 마감"
        elif due <= seven_days_later:
            status = f"7일 이내 마감 (D-{days_left})"
        else:
            status = f"이후 예정 (D-{days_left})"

        print(f"[{task_id}] {title}")
        print(f"    마감일: {due_date}")
        print(f"    현황: {status}")

    for task_id, title in no_due_tasks:
        print(f"[{task_id}] {title}")
        print("    마감일: 미정")


def main():
    initialize_database()

    while True:
        print("\n====== WorkFlow Agent ======")
        print("1. 업무 등록")
        print("2. 업무 조회")
        print("3. 업무 완료 처리")
        print("4. 업무 삭제")
        print("5. 업무 수정")
        print("6. 마감 현황 확인")
        print("0. 종료")

        choice = input("번호를 선택하세요: ").strip()

        if choice == "1":
            add_task()
        elif choice == "2":
            show_tasks()
        elif choice == "3":
            complete_task()
        elif choice == "4":
            delete_task()
        elif choice == "5":
            edit_task()
        elif choice == "6":
            show_deadline_status()
        elif choice == "0":
            print("프로그램을 종료합니다.")
            break
        else:
            print("올바른 번호를 입력해 주세요.")


if __name__ == "__main__":
    main()
