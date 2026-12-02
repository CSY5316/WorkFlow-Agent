
from datetime import date, timedelta
from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st


# 화면 기본 설정
st.set_page_config(
    page_title="WorkFlow Agent",
    page_icon="📋",
    layout="wide"
)

# 프로젝트 경로
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "workflow.db"

# 데이터베이스 확인
if not DB_PATH.exists():
    st.error("업무 데이터베이스를 찾을 수 없습니다.")
    st.stop()

# 기존 데이터는 유지하고 중요도 컬럼만 추가
def ensure_importance_column():
    with sqlite3.connect(DB_PATH) as conn:
        columns = [
            row[1]
            for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
        ]

        if "importance" not in columns:
            conn.execute(
                "ALTER TABLE tasks ADD COLUMN importance TEXT NOT NULL DEFAULT '보통'"
            )

ensure_importance_column()


# 데이터베이스에서 업무 불러오기
def load_tasks():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            """
            SELECT id, title, category, due_date, status, importance
            FROM tasks
            ORDER BY
                CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
                due_date,
                id
            """,
            conn
        )


# 데이터베이스 확인
st.title("📋 WorkFlow Agent")
st.caption("취업 · 학습 · 개인 업무 통합 관리")

try:
    df = load_tasks()
except sqlite3.Error as error:
    st.error(f"데이터베이스 오류: {error}")
    st.stop()

# 작업 성공 메시지: rerun 이후에도 한 번 표시
flash_message = st.session_state.pop("flash_message", None)
if flash_message:
    st.success(flash_message)


# 새 업무 등록
st.subheader("➕ 새 업무 등록")

with st.form("add_task_form", clear_on_submit=True):
    new_title = st.text_input("업무 이름")

    new_category = st.selectbox(
        "업무 분류",
        ["취업", "학습", "개인"]
    )

    new_importance = st.selectbox(
        "업무 중요도",
        ["높음", "보통", "낮음"],
        index=1
    )

    new_due_date = st.text_input(
        "마감일 (선택)",
        placeholder="예: 2026-12-15"
    )

    add_submitted = st.form_submit_button("업무 등록")

if add_submitted:
    if not new_title.strip():
        st.error("업무 이름을 입력해 주세요.")

    else:
        due_value = new_due_date.strip() or None
        valid_date = True

        if due_value:
            try:
                date.fromisoformat(due_value)
            except ValueError:
                st.error("마감일은 YYYY-MM-DD 형식으로 입력해 주세요.")
                valid_date = False

        if valid_date:
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    """
                    INSERT INTO tasks
                    (title, category, due_date, status, importance, created_at)
                    VALUES (?, ?, ?, '미완료', ?, datetime('now', 'localtime'))
                    """,
                    (new_title.strip(), new_category, due_value, new_importance)
                )

            st.session_state["flash_message"] = "업무가 등록되었습니다!"
            st.rerun()

# 날짜 데이터 처리
if not df.empty:
    df["due_date"] = pd.to_datetime(
        df["due_date"],
        errors="coerce"
    )

today = date.today()

if df.empty:
    total_count = 0
    pending_count = 0
    completed_count = 0
    overdue_count = 0
    due_soon_count = 0
else:
    pending = df["status"] == "미완료"
    completed = df["status"] == "완료"
    due_dates = df["due_date"].dt.date

    total_count = len(df)
    pending_count = int(pending.sum())
    completed_count = int(completed.sum())

    overdue_count = int(
        (pending & due_dates.lt(today)).sum()
    )

    due_soon_count = int(
        (
            pending
            & due_dates.ge(today)
            & due_dates.le(today + timedelta(days=7))
        ).sum()
    )


# 주요 업무 지표
st.divider()
st.subheader("업무 현황")

col1, col2, col3, col4 = st.columns(4)

col1.metric("전체 업무", f"{total_count}건")
col2.metric("미완료", f"{pending_count}건")
col3.metric("완료", f"{completed_count}건")
col4.metric("기한 초과", f"{overdue_count}건")

if total_count > 0:
    completion_rate = completed_count / total_count
else:
    completion_rate = 0

st.write("전체 업무 완료율")
st.progress(completion_rate)
st.caption(f"{completion_rate * 100:.1f}% 완료")


# 마감 임박 현황
st.divider()
st.subheader("마감 임박 현황")

col5, col6 = st.columns(2)
col5.metric("7일 이내 마감", f"{due_soon_count}건")
col6.metric("기한 초과", f"{overdue_count}건")


# 업무 목록
st.divider()
st.subheader("업무 목록")

if df.empty:
    st.info("등록된 업무가 없습니다.")
else:
    categories = ["전체"] + sorted(
        df["category"].dropna().unique().tolist()
    )

    selected_category = st.selectbox(
        "업무 분류",
        categories
    )

    filtered_df = df.copy()

    if selected_category != "전체":
        filtered_df = filtered_df[
            filtered_df["category"] == selected_category
        ]

    def get_deadline_status(row):
        if row["status"] == "완료":
            return "완료"

        due = row["due_date"]

        if pd.isna(due):
            return "마감일 미정"

        days_left = (due.date() - today).days

        if days_left < 0:
            return f"기한 초과 {abs(days_left)}일"
        elif days_left == 0:
            return "오늘 마감"
        elif days_left <= 7:
            return f"7일 이내 (D-{days_left})"
        else:
            return f"예정 (D-{days_left})"

    display_df = filtered_df.copy()

    display_df["마감 현황"] = display_df.apply(
        get_deadline_status,
        axis=1
    )

    display_df["마감일"] = (
        display_df["due_date"]
        .dt.strftime("%Y-%m-%d")
        .fillna("미정")
    )

    display_df = display_df[
        ["id", "title", "category", "importance", "마감일", "status", "마감 현황"]
    ]

    display_df.columns = [
        "번호",
        "업무명",
        "분류",
        "중요도",
        "마감일",
        "상태",
        "마감 현황"
    ]

    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True
    )


# 웹에서 업무 완료 처리
st.divider()
st.subheader("✅ 업무 완료 처리")

pending_df = df[df["status"] == "미완료"]

if pending_df.empty:
    st.info("완료 처리할 미완료 업무가 없습니다.")
else:
    task_labels = {
        int(row["id"]): f'[{int(row["id"])}] {row["title"]}'
        for _, row in pending_df.iterrows()
    }

    with st.form("complete_task_form"):
        selected_id = st.selectbox(
            "완료할 업무 선택",
            options=list(task_labels.keys()),
            format_func=lambda task_id: task_labels[task_id]
        )

        submitted = st.form_submit_button("선택한 업무 완료 처리")

    if submitted:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET status = '완료'
                WHERE id = ? AND status = '미완료'
                """,
                (selected_id,)
            )

        if cursor.rowcount > 0:
            st.session_state["flash_message"] = "업무가 완료 처리되었습니다!"
            st.rerun()
        else:
            st.warning("업무 상태가 변경되지 않았습니다.")


# 웹에서 업무 수정
st.divider()
st.subheader("✏️ 업무 수정")

if df.empty:
    st.info("수정할 업무가 없습니다.")
else:
    task_labels = {
        int(row["id"]): f'[{int(row["id"])}] {row["title"]}'
        for _, row in df.iterrows()
    }

    selected_edit_id = st.selectbox(
        "수정할 업무 선택",
        options=list(task_labels.keys()),
        format_func=lambda task_id: task_labels[task_id],
        key="edit_task_selector"
    )

    selected_task = df[
        df["id"] == selected_edit_id
    ].iloc[0]

    current_title = str(selected_task["title"])
    current_category = str(selected_task["category"])
    current_importance = str(selected_task["importance"])

    current_due = selected_task["due_date"]
    if pd.isna(current_due):
        current_due = ""
    else:
        current_due = current_due.strftime("%Y-%m-%d")

    category_options = sorted(
        set(["취업", "학습", "개인"] +
            df["category"].dropna().astype(str).tolist())
    )

    with st.form("edit_task_form"):
        edit_title = st.text_input(
            "업무 이름",
            value=current_title
        )

        edit_category = st.selectbox(
            "업무 분류",
            options=category_options,
            index=category_options.index(current_category)
        )

        importance_options = ["높음", "보통", "낮음"]
        edit_importance = st.selectbox(
            "업무 중요도",
            options=importance_options,
            index=importance_options.index(current_importance)
        )

        edit_due = st.text_input(
            "마감일 (비우면 마감일 삭제)",
            value=current_due,
            placeholder="YYYY-MM-DD"
        )

        edit_submitted = st.form_submit_button("업무 수정")

    if edit_submitted:
        if not edit_title.strip():
            st.error("업무 이름을 입력해 주세요.")

        else:
            due_value = edit_due.strip() or None
            valid_date = True

            if due_value:
                try:
                    date.fromisoformat(due_value)
                except ValueError:
                    st.error("날짜 형식은 YYYY-MM-DD입니다.")
                    valid_date = False

            if valid_date:
                with sqlite3.connect(DB_PATH) as conn:
                    conn.execute(
                        """
                        UPDATE tasks
                        SET title = ?, category = ?, due_date = ?, importance = ?
                        WHERE id = ?
                        """,
                        (
                            edit_title.strip(),
                            edit_category,
                            due_value,
                            edit_importance,
                            selected_edit_id
                        )
                    )

                st.session_state["flash_message"] = "업무 정보가 수정되었습니다!"
                st.rerun()

# 업무 삭제
st.divider()
st.subheader("업무 삭제")

if df.empty:
    st.info("삭제할 업무가 없습니다.")
else:
    delete_options = {
        f"{row['title']} (ID: {row['id']})": int(row["id"])
        for _, row in df.iterrows()
    }

    with st.form("delete_task_form"):
        selected_delete = st.selectbox(
            "삭제할 업무 선택",
            list(delete_options.keys())
        )

        confirm_delete = st.checkbox(
            "선택한 업무를 삭제하는 것에 동의합니다."
        )

        delete_submitted = st.form_submit_button("업무 삭제")

    if delete_submitted:
        if not confirm_delete:
            st.warning("삭제 동의 항목을 체크해 주세요.")
        else:
            task_id = delete_options[selected_delete]

            try:
                with sqlite3.connect(DB_PATH) as conn:
                    cursor = conn.execute(
                        "DELETE FROM tasks WHERE id = ?",
                        (task_id,)
                    )

                if cursor.rowcount > 0:
                    st.session_state["flash_message"] = "업무가 삭제되었습니다."
                    st.rerun()
                else:
                    st.warning("삭제할 업무를 찾지 못했습니다.")

            except sqlite3.Error as e:
                st.error(f"삭제 중 오류가 발생했습니다: {e}")

# 오늘의 업무 우선순위 추천
st.divider()
st.subheader("오늘의 업무 우선순위")

if df.empty:
    st.info("등록된 업무가 없습니다.")
else:
    pending_df = df[df["status"] == "미완료"].copy()

    if pending_df.empty:
        st.success("모든 업무를 완료했습니다!")
    else:
        today = date.today()

        pending_df["due_date_parsed"] = pd.to_datetime(
            pending_df["due_date"],
            errors="coerce"
        ).dt.date

        importance_order = {"높음": 0, "보통": 1, "낮음": 2}
        pending_df["importance_order"] = (
            pending_df["importance"].map(importance_order).fillna(1)
        )

        def get_priority_info(row):
            due_date = row["due_date_parsed"]
            importance = row["importance"]

            if pd.isna(due_date):
                return (5, "마감일 미정", f"{importance} 중요도 · 마감일 설정 필요")

            days_left = (due_date - today).days

            if days_left < 0:
                label = "긴급"
                deadline_reason = f"마감일 {abs(days_left)}일 초과"
                order = 0
            elif days_left == 0:
                label = "최우선"
                deadline_reason = "오늘 마감"
                order = 1
            elif days_left <= 3:
                label = "높음"
                deadline_reason = f"마감까지 {days_left}일"
                order = 2
            elif days_left <= 7:
                label = "보통"
                deadline_reason = f"마감까지 {days_left}일"
                order = 3
            else:
                label = "여유"
                deadline_reason = f"마감까지 {days_left}일"
                order = 4

            reason = f"{importance} 중요도 · {deadline_reason}"
            return (order, label, reason)

        priority_info = pending_df.apply(get_priority_info, axis=1)

        pending_df["priority_order"] = [item[0] for item in priority_info]
        pending_df["우선순위"] = [item[1] for item in priority_info]
        pending_df["추천 이유"] = [item[2] for item in priority_info]

        # 마감 긴급도를 먼저, 같은 긴급도 안에서는 중요도 높은 순서로 정렬
        pending_df = pending_df.sort_values(
            by=["priority_order", "importance_order", "due_date_parsed"],
            na_position="last"
        )

        priority_display_df = pending_df[
            ["title", "category", "importance", "due_date", "우선순위", "추천 이유"]
        ].rename(columns={
            "title": "업무명",
            "category": "분류",
            "importance": "중요도",
            "due_date": "마감일"
        })

        priority_display_df["마감일"] = (
            pd.to_datetime(priority_display_df["마감일"], errors="coerce")
            .dt.strftime("%Y-%m-%d")
            .fillna("미정")
        )

        st.dataframe(
            priority_display_df,
            hide_index=True,
            width="stretch"
        )

# 데이터 새로고침
if st.button("🔄 데이터 새로고침"):
    st.rerun()
