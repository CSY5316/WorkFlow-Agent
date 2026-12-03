
from datetime import date, timedelta
from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st

from modules.task_parser import parse_task_text
from modules.deadline_alert import get_deadline_alert

from modules.desktop_notifier import (
    ensure_notification_table,
    send_desktop_notification_once
)

from modules.recurring_tasks import (
    ensure_recurring_rule_table,
    generate_due_recurring_tasks,
    create_recurring_rule,
    get_recurring_rules,
    update_recurring_rule_status
)

from modules.priority_score import calculate_priority as calculate_priority_score
from modules.daily_plan import recommend_daily_tasks
from modules.schedule_builder import build_daily_schedule

from modules.schedule_storage import (
    save_schedule,
    get_saved_schedules,
    load_schedule
)

# ==================================================
# 화면 기본 설정
# ==================================================

st.set_page_config(
    page_title="WorkFlow Agent",
    page_icon="📋",
    layout="wide"
)


# ==================================================
# 프로젝트 경로
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "workflow.db"


# ==================================================
# 데이터베이스 연결
# ==================================================

def get_connection():
    return sqlite3.connect(DB_PATH, timeout=10)


def ensure_importance_column():
    """tasks 테이블에 필요한 컬럼이 있는지 확인하고 없으면 추가한다."""
    with get_connection() as conn:
        columns = [
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()
        ]

        if not columns:
            raise sqlite3.Error("tasks 테이블을 찾을 수 없습니다.")

        if "importance" not in columns:
            conn.execute("""
                ALTER TABLE tasks
                ADD COLUMN importance TEXT NOT NULL DEFAULT '보통'
            """)

        if "estimated_minutes" not in columns:
            conn.execute("""
                ALTER TABLE tasks
                ADD COLUMN estimated_minutes INTEGER NOT NULL DEFAULT 60
            """)


def find_duplicate(title, due_date, exclude_id=None):
    query = """
        SELECT id, title, due_date
        FROM tasks
        WHERE LOWER(TRIM(title)) = LOWER(TRIM(?))
          AND COALESCE(TRIM(due_date), '') =
              COALESCE(TRIM(?), '')
    """

    params = [title.strip(), due_date]

    if exclude_id is not None:
        query += " AND id != ?"
        params.append(exclude_id)

    query += " LIMIT 1"

    with get_connection() as conn:
        return conn.execute(query, params).fetchone()


def load_tasks():
    """업무 목록과 예상 소요 시간을 함께 불러온다."""
    with get_connection() as conn:
        return pd.read_sql_query(
            """
            SELECT
                id,
                title,
                category,
                due_date,
                status,
                importance,
                estimated_minutes
            FROM tasks
            ORDER BY
                CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
                due_date,
                id
            """,
            conn
        )


# ==================================================
# 화면 제목 및 데이터베이스 확인
# ==================================================

st.title("📋 WorkFlow Agent")
st.caption("취업 · 학습 · 개인 업무 통합 관리")

if not DB_PATH.exists():
    st.error(f"업무 데이터베이스를 찾을 수 없습니다: {DB_PATH}")
    st.stop()


generated_recurring_count = 0

try:
    ensure_importance_column()
    ensure_notification_table(DB_PATH)
    ensure_recurring_rule_table(DB_PATH)

    generated_recurring_count = generate_due_recurring_tasks(
        DB_PATH
    )

    df = load_tasks()

except sqlite3.Error as error:
    st.error(f"데이터베이스 오류: {error}")
    st.stop()


# ==================================================
# 등록 및 자동 생성 완료 메시지
# ==================================================

flash_message = st.session_state.pop("flash_message", None)

if flash_message:
    st.success(flash_message)

if generated_recurring_count > 0:
    st.success(
        f"정기 업무 {generated_recurring_count}건이 자동 생성되었습니다!"
    )


# ==================================================
# 정기 업무 등록
# ==================================================

st.divider()
st.subheader("🔁 정기 업무 등록")

st.caption(
    "반복 주기를 설정하면 지정한 날짜에 업무가 자동 생성됩니다."
)

weekday_options = {
    "월요일": 0,
    "화요일": 1,
    "수요일": 2,
    "목요일": 3,
    "금요일": 4,
    "토요일": 5,
    "일요일": 6
}

with st.form("recurring_rule_form"):

    recurring_title = st.text_input(
        "반복 업무명",
        placeholder="예: ERP 공부하기"
    )

    recurring_category = st.selectbox(
        "업무 분류",
        ["취업", "학습", "개인"],
        key="recurring_category"
    )

    recurring_importance = st.selectbox(
        "업무 중요도",
        ["높음", "보통", "낮음"],
        key="recurring_importance"
    )

    recurring_frequency = st.selectbox(
        "반복 주기",
        ["매일", "매주", "매월"],
        key="recurring_frequency"
    )

    recurring_first_date = st.date_input(
        "최초 업무 생성일",
        value=date.today(),
        key="recurring_first_date"
    )

    recurring_weekday = st.selectbox(
        "반복 요일 (매주 선택 시 사용)",
        list(weekday_options.keys())
    )

    recurring_day = st.number_input(
        "반복 날짜 (매월 선택 시 사용)",
        min_value=1,
        max_value=31,
        value=date.today().day
    )

    recurring_submitted = st.form_submit_button(
        "정기 업무 등록"
    )


if recurring_submitted:

    if not recurring_title.strip():
        st.error("반복 업무명을 입력해 주세요.")

    else:
        try:
            rule_id = create_recurring_rule(
                db_path=DB_PATH,
                title=recurring_title,
                category=recurring_category,
                frequency=recurring_frequency,
                first_due_date=recurring_first_date,
                importance=recurring_importance,
                weekday=(
                    weekday_options[recurring_weekday]
                    if recurring_frequency == "매주"
                    else None
                ),
                day_of_month=(
                    int(recurring_day)
                    if recurring_frequency == "매월"
                    else None
                )
            )

            st.session_state["flash_message"] = (
                f"정기 업무 규칙이 등록되었습니다. (ID: {rule_id})"
            )

            st.rerun()

        except (ValueError, TypeError, sqlite3.Error) as error:
            st.error(
                f"정기 업무 등록 중 오류가 발생했습니다: {error}"
            )


# ==================================================
# 등록된 정기 업무 목록 및 상태 변경
# ==================================================

st.divider()
st.subheader("📋 등록된 정기 업무")

try:
    recurring_rules = get_recurring_rules(DB_PATH)

    if recurring_rules:

        recurring_df = pd.DataFrame(recurring_rules)

        display_columns = [
            "id",
            "title",
            "category",
            "importance",
            "frequency",
            "next_due_date",
            "is_active"
        ]

        recurring_df = recurring_df[display_columns].copy()

        recurring_df.columns = [
            "번호",
            "업무명",
            "분류",
            "중요도",
            "반복 주기",
            "다음 생성일",
            "활성 상태"
        ]

        recurring_df["활성 상태"] = recurring_df["활성 상태"].map({
            1: "활성",
            0: "중지"
        })

        st.dataframe(
            recurring_df,
            width="stretch",
            hide_index=True
        )

        st.markdown("#### 정기 업무 상태 관리")

        rule_options = {
            (
                f"[{rule['id']}] {rule['title']} "
                f"({'활성' if rule['is_active'] else '중지'})"
            ): rule
            for rule in recurring_rules
        }

        selected_rule_label = st.selectbox(
            "상태를 변경할 정기 업무",
            options=list(rule_options.keys()),
            key="recurring_rule_status_selector"
        )

        selected_rule = rule_options[selected_rule_label]

        next_active = not bool(selected_rule["is_active"])

        if next_active:
            button_label = "▶️ 정기 업무 다시 활성화"
        else:
            button_label = "⏸️ 정기 업무 일시 중지"

        if st.button(
            button_label,
            key="toggle_recurring_rule_status"
        ):

            try:
                changed = update_recurring_rule_status(
                    DB_PATH,
                    selected_rule["id"],
                    next_active
                )

                if changed:
                    if next_active:
                        message = (
                            f"'{selected_rule['title']}' 정기 업무가 "
                            "다시 활성화되었습니다."
                        )
                    else:
                        message = (
                            f"'{selected_rule['title']}' 정기 업무가 "
                            "일시 중지되었습니다."
                        )

                    st.session_state["flash_message"] = message
                    st.rerun()

                else:
                    st.warning(
                        "상태를 변경할 정기 업무를 찾지 못했습니다."
                    )

            except (ValueError, sqlite3.Error) as error:
                st.error(
                    f"정기 업무 상태 변경에 실패했습니다: {error}"
                )

    else:
        st.info("등록된 정기 업무가 없습니다.")

except sqlite3.Error as error:
    st.error(f"정기 업무 목록을 불러오지 못했습니다: {error}")


# ==================================================
# 새 업무 등록 및 자연어 분석
# ==================================================

st.divider()
st.subheader("➕ 새 업무 등록")

st.session_state.setdefault("new_title", "")
st.session_state.setdefault("new_category", "취업")
st.session_state.setdefault("new_importance", "보통")
st.session_state.setdefault("new_due_date", "")

st.markdown("#### 🤖 자연어로 업무 등록하기")

with st.form("natural_language_form"):
    natural_task_text = st.text_input(
        "업무 내용을 입력하세요.",
        placeholder="예: 내일 ERP 공부하기 중요도 높음"
    )

    parse_submitted = st.form_submit_button("문장 분석")


if parse_submitted:
    if not natural_task_text.strip():
        st.warning("분석할 업무 내용을 입력해 주세요.")

    else:
        try:
            parsed = parse_task_text(
                natural_task_text.strip()
            )

            if not parsed["title"]:
                st.warning(
                    "업무명을 추출하지 못했습니다. "
                    "업무 내용을 구체적으로 입력해 주세요."
                )

            else:
                st.session_state["new_title"] = parsed["title"]
                st.session_state["new_category"] = parsed["category"]
                st.session_state["new_importance"] = parsed["importance"]
                st.session_state["new_due_date"] = (
                    parsed["due_date"] or ""
                )

                st.success("문장 분석이 완료되었습니다.")

                st.caption(
                    f"업무명: {parsed['title']} | "
                    f"분류: {parsed['category']} | "
                    f"중요도: {parsed['importance']} | "
                    f"마감일: {parsed['due_date'] or '미정'}"
                )

        except Exception as error:
            st.error(f"문장 분석 중 오류가 발생했습니다: {error}")


with st.form("add_task_form"):
    new_title = st.text_input(
        "업무 이름",
        key="new_title"
    )

    new_category = st.selectbox(
        "업무 분류",
        ["취업", "학습", "개인"],
        key="new_category"
    )

    new_importance = st.selectbox(
        "업무 중요도",
        ["높음", "보통", "낮음"],
        key="new_importance"
    )

    new_due_date = st.text_input(
        "마감일 (선택)",
        placeholder="예: 2026-12-15",
        key="new_due_date"
    )

    new_estimated_minutes = st.number_input(
        "예상 소요 시간 (분)",
        min_value=5,
        max_value=1440,
        value=60,
        step=5
    )

    add_submitted = st.form_submit_button("업무 등록")


if add_submitted:
    title_value = new_title.strip()
    due_value = new_due_date.strip() or None

    if not title_value:
        st.error("업무 이름을 입력해 주세요.")

    else:
        valid_date = True

        if due_value:
            try:
                date.fromisoformat(due_value)

            except ValueError:
                st.error(
                    "마감일은 YYYY-MM-DD 형식으로 입력해 주세요."
                )
                valid_date = False

        if valid_date:
            try:
                duplicate = find_duplicate(
                    title_value,
                    due_value
                )

                if duplicate:
                    st.warning(
                        "같은 업무 이름과 마감일이 이미 등록되어 있습니다."
                    )

                    st.caption(
                        f"기존 업무 ID: {duplicate[0]} / "
                        f"업무명: {duplicate[1]} / "
                        f"마감일: {duplicate[2] or '미정'}"
                    )

                else:
                    with get_connection() as conn:
                        conn.execute(
                            """
                            INSERT INTO tasks
                            (
                                title,
                                category,
                                due_date,
                                status,
                                importance,
                                estimated_minutes,
                                created_at
                            )
                            VALUES (
                                ?, ?, ?, '미완료', ?, ?,
                                datetime('now', 'localtime')
                            )
                            """,
                            (
                                title_value,
                                new_category,
                                due_value,
                                new_importance,
                                int(new_estimated_minutes)
                            )
                        )

                    st.session_state["flash_message"] = (
                        "업무가 등록되었습니다!"
                    )
                    st.rerun()

            except sqlite3.Error as error:
                st.error(
                    f"업무 등록 중 오류가 발생했습니다: {error}"
                )


# ==================================================
# 날짜 데이터 처리
# ==================================================

if not df.empty:
    df["due_date"] = pd.to_datetime(
        df["due_date"],
        errors="coerce"
    )

today = date.today()


# ==================================================
# 마감 알림
# ==================================================

st.divider()
st.subheader("🔔 마감 알림")

deadline_alerts = []

if not df.empty:
    for _, row in df.iterrows():

        if pd.isna(row["due_date"]):
            due_value = None
        else:
            due_value = row["due_date"].date().isoformat()

        alert = get_deadline_alert(
            due_value,
            row["status"],
            today
        )

        if alert:
            deadline_alerts.append({
                "id": int(row["id"]),
                "title": row["title"],
                "category": row["category"],
                "importance": row["importance"],
                "due_date": due_value,
                "level": alert["level"],
                "label": alert["label"],
                "message": alert["message"],
                "days_left": alert["days_left"]
            })

            try:
                send_desktop_notification_once(
                    db_path=DB_PATH,
                    task_id=int(row["id"]),
                    due_date=due_value,
                    alert_label=alert["label"],
                    message=(
                        f"{row['title']}: {alert['message']}"
                    )
                )

            except Exception as error:
                st.warning(
                    f"Windows 알림 발송 실패: {error}"
                )


deadline_alerts.sort(
    key=lambda item: item["days_left"]
)


if not deadline_alerts:
    st.success("현재 표시할 마감 알림이 없습니다.")

else:
    st.caption(
        f"현재 알림 대상: {len(deadline_alerts)}건"
    )

    for item in deadline_alerts:

        if item["level"] == "긴급":
            st.error(
                f"🚨 {item['label']} | {item['title']}"
            )

        elif item["level"] == "높음":
            st.warning(
                f"⚠️ {item['label']} | {item['title']}"
            )

        else:
            st.info(
                f"📅 {item['label']} | {item['title']}"
            )

        st.caption(
            f"{item['message']} "
            f"마감일: {item['due_date']} | "
            f"분류: {item['category']} | "
            f"중요도: {item['importance']}"
        )


# ==================================================
# 업무 현황 계산
# ==================================================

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


# ==================================================
# 주요 업무 지표
# ==================================================

st.divider()
st.subheader("업무 현황")

col1, col2, col3, col4 = st.columns(4)

col1.metric("전체 업무", f"{total_count}건")
col2.metric("미완료", f"{pending_count}건")
col3.metric("완료", f"{completed_count}건")
col4.metric("기한 초과", f"{overdue_count}건")

completion_rate = (
    completed_count / total_count
    if total_count > 0 else 0
)

st.write("전체 업무 완료율")
st.progress(completion_rate)
st.caption(f"{completion_rate * 100:.1f}% 완료")


# ==================================================
# 마감 임박 현황
# ==================================================

st.divider()
st.subheader("마감 임박 현황")

col5, col6 = st.columns(2)

col5.metric("7일 이내 마감", f"{due_soon_count}건")
col6.metric("기한 초과", f"{overdue_count}건")


# ==================================================
# 별도 마감 목록
# ==================================================

st.divider()
st.subheader("📅 마감 목록")

if df.empty:
    st.info("등록된 업무가 없습니다.")

else:
    deadline_df = df[
        (df["status"] == "미완료")
        & (df["due_date"].notna())
    ].copy()

    no_deadline_count = int(
        (
            (df["status"] == "미완료")
            & (df["due_date"].isna())
        ).sum()
    )

    if deadline_df.empty:
        st.info("현재 마감일이 등록된 미완료 업무가 없습니다.")

    else:
        deadline_df["남은 일수"] = (
            deadline_df["due_date"]
            .dt.date
            .apply(lambda due: (due - today).days)
        )

        def get_deadline_label(days_left):
            if days_left < 0:
                return f"기한 초과 {abs(days_left)}일"

            elif days_left == 0:
                return "오늘 마감"

            elif days_left == 1:
                return "내일 마감"

            elif days_left <= 3:
                return f"마감 임박 (D-{days_left})"

            elif days_left <= 7:
                return f"마감 예정 (D-{days_left})"

            else:
                return f"예정 (D-{days_left})"

        deadline_df["마감 상태"] = (
            deadline_df["남은 일수"]
            .apply(get_deadline_label)
        )

        deadline_df["마감일"] = (
            deadline_df["due_date"]
            .dt.strftime("%Y-%m-%d")
        )

        deadline_df["남은 기간"] = (
            deadline_df["남은 일수"]
            .apply(
                lambda days:
                f"D+{abs(days)}"
                if days < 0
                else "D-Day"
                if days == 0
                else f"D-{days}"
            )
        )

        deadline_df = deadline_df.sort_values(
            by=["due_date", "importance"],
            ascending=[True, True]
        )

        deadline_display_df = deadline_df[
            [
                "id",
                "title",
                "category",
                "importance",
                "마감일",
                "남은 기간",
                "마감 상태"
            ]
        ].copy()

        deadline_display_df.columns = [
            "번호",
            "업무명",
            "분류",
            "중요도",
            "마감일",
            "남은 기간",
            "마감 상태"
        ]

        st.dataframe(
            deadline_display_df,
            width="stretch",
            hide_index=True
        )

    st.caption(
        f"마감일 미정인 미완료 업무: {no_deadline_count}건"
    )


# ==================================================
# 업무 목록
# ==================================================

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

        elif days_left == 1:
            return "내일 마감"

        elif days_left <= 3:
            return f"마감 임박 (D-{days_left})"

        elif days_left <= 7:
            return f"마감 예정 (D-{days_left})"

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

    display_df["예상 소요 시간"] = (
        display_df["estimated_minutes"].astype(str) + "분"
    )

    display_df = display_df[
        [
            "id",
            "title",
            "category",
            "importance",
            "마감일",
            "예상 소요 시간",
            "status",
            "마감 현황"
        ]
    ]

    display_df.columns = [
        "번호",
        "업무명",
        "분류",
        "중요도",
        "마감일",
        "예상 소요 시간",
        "상태",
        "마감 현황"
    ]

    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True
    )


# ==================================================
# 업무 완료 처리
# ==================================================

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

        complete_submitted = st.form_submit_button(
            "선택한 업무 완료 처리"
        )

    if complete_submitted:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET status = '완료'
                WHERE id = ? AND status = '미완료'
                """,
                (selected_id,)
            )

        if cursor.rowcount > 0:
            st.session_state["flash_message"] = (
                "업무가 완료 처리되었습니다!"
            )
            st.rerun()

        else:
            st.warning("업무 상태가 변경되지 않았습니다.")


# ==================================================
# 업무 수정
# ==================================================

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
    current_estimated_minutes = int(
        selected_task["estimated_minutes"]
    )

    current_due = selected_task["due_date"]

    if pd.isna(current_due):
        current_due = ""
    else:
        current_due = current_due.strftime("%Y-%m-%d")

    category_options = sorted(
        set(
            ["취업", "학습", "개인"]
            + df["category"].dropna().astype(str).tolist()
        )
    )

    importance_options = ["높음", "보통", "낮음"]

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

        edit_estimated_minutes = st.number_input(
            "예상 소요 시간 (분)",
            min_value=5,
            max_value=1440,
            value=current_estimated_minutes,
            step=5
        )

        edit_submitted = st.form_submit_button("업무 수정")

    if edit_submitted:
        title_value = edit_title.strip()
        due_value = edit_due.strip() or None

        if not title_value:
            st.error("업무 이름을 입력해 주세요.")

        else:
            valid_date = True

            if due_value:
                try:
                    date.fromisoformat(due_value)

                except ValueError:
                    st.error("날짜 형식은 YYYY-MM-DD입니다.")
                    valid_date = False

            if valid_date:
                try:
                    duplicate = find_duplicate(
                        title_value,
                        due_value,
                        exclude_id=selected_edit_id
                    )

                    if duplicate:
                        st.warning(
                            "같은 업무 이름과 마감일이 이미 등록되어 있습니다."
                        )

                    else:
                        with get_connection() as conn:
                            conn.execute(
                                """
                                UPDATE tasks
                                SET title = ?,
                                    category = ?,
                                    due_date = ?,
                                    importance = ?,
                                    estimated_minutes = ?
                                WHERE id = ?
                                """,
                                (
                                    title_value,
                                    edit_category,
                                    due_value,
                                    edit_importance,
                                    int(edit_estimated_minutes),
                                    selected_edit_id
                                )
                            )

                        st.session_state["flash_message"] = (
                            "업무 정보가 수정되었습니다!"
                        )
                        st.rerun()

                except sqlite3.Error as error:
                    st.error(
                        f"업무 수정 중 오류가 발생했습니다: {error}"
                    )


# ==================================================
# 업무 삭제
# ==================================================

st.divider()
st.subheader("🗑️ 업무 삭제")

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
                with get_connection() as conn:
                    cursor = conn.execute(
                        "DELETE FROM tasks WHERE id = ?",
                        (task_id,)
                    )

                if cursor.rowcount > 0:
                    st.session_state["flash_message"] = (
                        "업무가 삭제되었습니다."
                    )
                    st.rerun()

                else:
                    st.warning("삭제할 업무를 찾지 못했습니다.")

            except sqlite3.Error as error:
                st.error(f"삭제 중 오류가 발생했습니다: {error}")


# ==================================================
# 오늘의 업무 우선순위 추천
# ==================================================

st.divider()
st.subheader("⭐ 오늘의 업무 우선순위")

if df.empty:
    st.info("등록된 업무가 없습니다.")

else:
    pending_df = df[
        df["status"] == "미완료"
    ].copy()

    if pending_df.empty:
        st.success("모든 업무를 완료했습니다!")

    else:
        pending_df["due_date_parsed"] = pd.to_datetime(
            pending_df["due_date"],
            errors="coerce"
        ).dt.date

        pending_df["estimated_minutes"] = (
            pd.to_numeric(
                pending_df["estimated_minutes"],
                errors="coerce"
            )
            .fillna(60)
            .clip(lower=5)
        )

        # 새 모듈을 호출하여 모든 미완료 업무의 점수를 계산
        def calculate_priority(row):
            result = calculate_priority_score(
                due_date=row["due_date_parsed"],
                importance=row["importance"],
                estimated_minutes=row["estimated_minutes"],
                today=today
            )

            return pd.Series(result)

        priority_results = pending_df.apply(
            calculate_priority,
            axis=1
        )

        pending_df = pd.concat(
            [
                pending_df,
                priority_results
            ],
            axis=1
        )

        # 점수가 높은 업무부터 정렬
        pending_df = pending_df.sort_values(
            by=[
                "우선순위 점수",
                "due_date_parsed"
            ],
            ascending=[
                False,
                True
            ],
            na_position="last"
        )

        # 화면 표시용 데이터 구성
        priority_display_df = pending_df[
            [
                "title",
                "category",
                "importance",
                "due_date",
                "estimated_minutes",
                "우선순위 점수",
                "우선순위",
                "추천 이유"
            ]
        ].rename(
            columns={
                "title": "업무명",
                "category": "분류",
                "importance": "중요도",
                "due_date": "마감일",
                "estimated_minutes": "예상 소요 시간(분)"
            }
        )

        priority_display_df["마감일"] = (
            pd.to_datetime(
                priority_display_df["마감일"],
                errors="coerce"
            )
            .dt.strftime("%Y-%m-%d")
            .fillna("미정")
        )

        st.caption(
            "마감 긴급성(50점) + 중요도(30점) "
            "+ 예상 소요 시간(15점)으로 평가합니다."
        )

        # 전체 우선순위 목록
        st.markdown("#### 📋 전체 업무 우선순위")

        st.dataframe(
            priority_display_df,
            hide_index=True,
            width="stretch"
        )

        # ==================================================
        # 오늘 먼저 처리할 업무 추천
        # ==================================================

        st.divider()
        st.subheader("🎯 오늘 먼저 처리할 업무")

        today_recommendations = pending_df.head(3).copy()

        today_display_df = today_recommendations[
            [
                "title",
                "category",
                "importance",
                "due_date",
                "estimated_minutes",
                "우선순위 점수",
                "우선순위"
            ]
        ].rename(
            columns={
                "title": "업무명",
                "category": "분류",
                "importance": "중요도",
                "due_date": "마감일",
                "estimated_minutes": "예상 소요 시간(분)"
            }
        )

        today_display_df["마감일"] = (
            pd.to_datetime(
                today_display_df["마감일"],
                errors="coerce"
            )
            .dt.strftime("%Y-%m-%d")
            .fillna("미정")
        )

        st.caption(
            "미완료 업무 중 우선순위 점수가 높은 업무 최대 3개를 추천합니다."
        )

        st.dataframe(
            today_display_df,
            hide_index=True,
            width="stretch"
        )

        # 오늘 처리 추천 업무
        st.divider()
        st.subheader("🔥 오늘 처리 추천")

        today_tasks = priority_display_df[
            priority_display_df["우선순위 점수"] >= 60
        ].copy()

        if today_tasks.empty:
            st.success("오늘 우선 처리할 업무가 없습니다.")

        else:
            st.caption(
                f"오늘 처리 추천 업무: {len(today_tasks)}건"
            )

            st.dataframe(
                today_tasks,
                hide_index=True,
                width="stretch"
            )

        # 이후 처리 가능 업무
        st.divider()
        st.subheader("📌 이후 처리 가능")

        later_tasks = priority_display_df[
            priority_display_df["우선순위 점수"] < 60
        ].copy()

        if later_tasks.empty:
            st.success("이후 처리할 업무가 없습니다.")

        else:
            st.caption(
                f"이후 처리 가능 업무: {len(later_tasks)}건"
            )

            st.dataframe(
                later_tasks,
                hide_index=True,
                width="stretch"
            )

        # ==================================================
        # 하루 가용 시간 기반 일정 추천
        # ==================================================

        st.divider()
        st.subheader("🗓️ 하루 가용 시간 기반 일정 추천")

        st.caption(
            "오늘 업무에 사용할 수 있는 시간을 설정하면 "
            "우선순위와 예상 소요 시간을 고려해 업무를 추천합니다."
        )

        available_minutes = st.number_input(
            "오늘 업무 가능 시간 (분)",
            min_value=30,
            max_value=1440,
            value=240,
            step=30,
            key="daily_available_minutes"
        )

        daily_tasks = pending_df.to_dict(
            orient="records"
        )

        daily_plan = recommend_daily_tasks(
            daily_tasks,
            int(available_minutes)
        )

        # 일정 요약
        metric1, metric2, metric3 = st.columns(3)

        metric1.metric(
            "하루 가용 시간",
            f"{daily_plan['available_minutes']}분"
        )

        metric2.metric(
            "추천 업무 소요 시간",
            f"{daily_plan['used_minutes']}분"
        )

        metric3.metric(
            "남은 시간",
            f"{daily_plan['remaining_minutes']}분"
        )

        # 추천 업무 목록
        st.markdown("#### ✅ 오늘 처리 추천 업무")

        selected_daily_df = pd.DataFrame(
            daily_plan["selected_tasks"]
        )

        if selected_daily_df.empty:
            st.info(
                "설정한 시간 안에 추천할 수 있는 업무가 없습니다."
            )

        else:
            daily_display_df = selected_daily_df[
                [
                    "title",
                    "category",
                    "importance",
                    "due_date",
                    "estimated_minutes",
                    "우선순위 점수"
                ]
            ].rename(
                columns={
                    "title": "업무명",
                    "category": "분류",
                    "importance": "중요도",
                    "due_date": "마감일",
                    "estimated_minutes": "예상 소요 시간(분)"
                }
            )

            daily_display_df["마감일"] = (
                pd.to_datetime(
                    daily_display_df["마감일"],
                    errors="coerce"
                )
                .dt.strftime("%Y-%m-%d")
                .fillna("미정")
            )

            st.dataframe(
                daily_display_df,
                hide_index=True,
                width="stretch"
            )

        # 가용 시간을 초과하거나 배정하지 못한 업무
        st.markdown("#### 📌 이후 처리할 업무")

        deferred_daily_df = pd.DataFrame(
            daily_plan["deferred_tasks"]
        )

        if deferred_daily_df.empty:
            st.success(
                "모든 미완료 업무를 오늘 가용 시간 안에 배정했습니다!"
            )

        else:
            deferred_display_df = deferred_daily_df[
                [
                    "title",
                    "category",
                    "importance",
                    "due_date",
                    "estimated_minutes",
                    "우선순위 점수"
                ]
            ].rename(
                columns={
                    "title": "업무명",
                    "category": "분류",
                    "importance": "중요도",
                    "due_date": "마감일",
                    "estimated_minutes": "예상 소요 시간(분)",
                    "우선순위 점수": "우선순위 점수"
                }
            )

            deferred_display_df["마감일"] = (
                pd.to_datetime(
                    deferred_display_df["마감일"],
                    errors="coerce"
                )
                .dt.strftime("%Y-%m-%d")
                .fillna("미정")
            )

            st.dataframe(
                deferred_display_df,
                hide_index=True,
                width="stretch"
            )

        # ==================================================
        # 시간표에 포함할 업무 직접 선택
        # ==================================================

        st.divider()
        st.subheader("☑️ 시간표에 포함할 업무 선택")

        st.caption(
            "자동 추천된 업무 중 실제로 오늘 수행할 업무를 선택하세요. "
            "선택을 변경하면 시간표가 자동으로 다시 계산됩니다."
        )

        selected_schedule_tasks = []

        if daily_plan["selected_tasks"]:

            for task in daily_plan["selected_tasks"]:

                task_id = int(task["id"])

                checkbox_key = f"schedule_include_{task_id}"

                # 새로 추천된 업무는 기본적으로 선택 상태로 표시
                if checkbox_key not in st.session_state:
                    st.session_state[checkbox_key] = True

                include_task = st.checkbox(
                    (
                        f"{task['title']} "
                        f"({task['estimated_minutes']}분)"
                    ),
                    key=checkbox_key
                )

                if include_task:
                    selected_schedule_tasks.append(task)

            st.caption(
                f"선택된 업무: {len(selected_schedule_tasks)}건 / "
                f"추천 업무: {len(daily_plan['selected_tasks'])}건"
            )

        else:
            st.info(
                "선택할 추천 업무가 없습니다. "
                "하루 가용 시간이나 미완료 업무를 확인해 주세요."
            )

        # ==================================================
        # 실제 하루 일정표 생성
        # ==================================================

        st.divider()
        st.subheader("🕒 오늘의 자동 시간표")

        st.caption(
            "직접 선택한 업무만 시작 시간부터 순서대로 배치합니다."
        )

        schedule_start_time = st.text_input(
            "하루 시작 시간 (HH:MM)",
            value="09:00",
            key="schedule_start_time"
        )

        schedule_break_minutes = st.number_input(
            "업무 사이 휴식 시간 (분)",
            min_value=0,
            max_value=60,
            value=10,
            step=5,
            key="schedule_break_minutes"
        )

        schedule_result = None
        if selected_schedule_tasks:

            try:
                schedule_result = build_daily_schedule(
                    tasks=selected_schedule_tasks,
                    start_time=schedule_start_time,
                    break_minutes=int(schedule_break_minutes)
                )

                # 일정 요약
                schedule_col1, schedule_col2, schedule_col3 = (
                    st.columns(3)
                )

                schedule_col1.metric(
                    "선택 업무 시간",
                    f"{schedule_result['total_work_minutes']}분"
                )

                schedule_col2.metric(
                    "총 휴식 시간",
                    f"{schedule_result['total_break_minutes']}분"
                )

                schedule_col3.metric(
                    "업무 종료 예정",
                    schedule_result["finish_time"]
                )

                # 시간표 표시
                schedule_df = pd.DataFrame(
                    schedule_result["schedule"]
                )

                st.markdown("#### 📅 시간대별 일정")

                st.dataframe(
                    schedule_df[
                        [
                            "유형",
                            "시작",
                            "종료",
                            "일정",
                            "소요 시간(분)",
                            "분류",
                            "중요도"
                        ]
                    ],
                    hide_index=True,
                    width="stretch"
                )

            except ValueError as error:
                st.error(f"시간표 생성 오류: {error}")

        else:
            st.info(
                "시간표에 포함할 업무를 하나 이상 선택해 주세요."
            )


        # ==================================================
        # 시간표 저장 기능
        # ==================================================

        st.divider()
        st.subheader("💾 시간표 저장 및 불러오기")

        schedule_name = st.text_input(
            "저장할 시간표 이름",
            value="오늘의 시간표",
            key="saved_schedule_name"
        )

        if st.button("💾 현재 시간표 저장"):

            if schedule_result is None:
                st.warning("먼저 시간표를 생성해 주세요.")

            else:
                try:
                    saved_id = save_schedule(
                        schedule_result,
                        schedule_name
                    )

                    st.success(
                        f"시간표가 저장되었습니다. (번호: {saved_id})"
                    )

                except (ValueError, TypeError, sqlite3.Error) as error:
                    st.error(f"시간표 저장 오류: {error}")

        # ==================================================
        # 저장된 시간표 목록
        # ==================================================

        st.markdown("#### 📂 저장된 시간표")

        try:
            saved_schedules = get_saved_schedules()

            if saved_schedules:

                schedule_options = {
                    item["id"]: (
                        f"{item['schedule_date']} | "
                        f"{item['schedule_name']} | "
                        f"{item['start_time']}~{item['finish_time']}"
                    )
                    for item in saved_schedules
                }

                selected_saved_id = st.selectbox(
                    "불러올 시간표 선택",
                    options=list(schedule_options.keys()),
                    format_func=lambda value: schedule_options[value],
                    key="selected_saved_schedule"
                )

                if st.button("📥 선택한 시간표 불러오기"):

                    loaded_schedule = load_schedule(
                        selected_saved_id
                    )

                    if loaded_schedule is not None:
                        st.session_state["loaded_schedule_data"] = (
                            loaded_schedule
                        )

                        st.success("저장된 시간표를 불러왔습니다.")

                    else:
                        st.warning("해당 시간표를 찾을 수 없습니다.")

                # 불러온 시간표 표시
                loaded_schedule = st.session_state.get(
                    "loaded_schedule_data"
                )

                if loaded_schedule is not None:

                    st.markdown(
                        f"#### 📅 {loaded_schedule['schedule_name']}"
                    )

                    st.caption(
                        f"저장 날짜: {loaded_schedule['schedule_date']} | "
                        f"업무 시간: "
                        f"{loaded_schedule['total_work_minutes']}분 | "
                        f"휴식 시간: "
                        f"{loaded_schedule['total_break_minutes']}분"
                    )

                    loaded_df = pd.DataFrame(
                        loaded_schedule["schedule"]
                    )

                    st.dataframe(
                        loaded_df,
                        hide_index=True,
                        width="stretch"
                    )

            else:
                st.info("아직 저장된 시간표가 없습니다.")

        except (sqlite3.Error, ValueError, TypeError) as error:
            st.error(f"저장된 시간표 조회 오류: {error}")


# ==================================================
# 데이터 새로고침
# ==================================================

st.divider()

if st.button("🔄 데이터 새로고침"):
    st.rerun()
