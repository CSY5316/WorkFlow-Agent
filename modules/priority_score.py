
from datetime import date, datetime


def calculate_priority(
    due_date,
    importance,
    estimated_minutes,
    today=None
):
    """마감일, 중요도, 예상 소요 시간을 기준으로 업무 우선순위를 계산한다."""

    if today is None:
        today = date.today()

    # 1. 마감일이 없는 값 처리 (None, NaT 등)
    try:
        if due_date is None or due_date != due_date:
            due_date = None
    except (TypeError, ValueError):
        due_date = None

    # 2. 마감일 형식 변환
    if isinstance(due_date, datetime):
        due_date = due_date.date()

    elif isinstance(due_date, str):
        try:
            due_date = date.fromisoformat(due_date.strip())
        except ValueError:
            due_date = None

    elif not isinstance(due_date, date):
        due_date = None

    # 3. 예상 소요 시간 변환
    try:
        estimated_minutes = int(estimated_minutes)
    except (TypeError, ValueError, OverflowError):
        estimated_minutes = 60

    estimated_minutes = max(5, estimated_minutes)

    # 4. 마감 긴급성 점수 (최대 50점)
    if due_date is None:
        deadline_score = 0
        deadline_reason = "마감일 미정"

    else:
        days_left = (due_date - today).days

        if days_left < 0:
            deadline_score = 50
            deadline_reason = f"마감일 {abs(days_left)}일 초과"

        elif days_left == 0:
            deadline_score = 45
            deadline_reason = "오늘 마감"

        elif days_left <= 3:
            deadline_score = 35
            deadline_reason = f"마감까지 {days_left}일"

        elif days_left <= 7:
            deadline_score = 25
            deadline_reason = f"마감까지 {days_left}일"

        elif days_left <= 14:
            deadline_score = 15
            deadline_reason = f"마감까지 {days_left}일"

        else:
            deadline_score = 5
            deadline_reason = f"마감까지 {days_left}일"

    # 5. 중요도 점수 (최대 30점)
    importance_scores = {
        "높음": 30,
        "보통": 20,
        "낮음": 10
    }

    importance_score = importance_scores.get(
        importance,
        20
    )

    # 6. 예상 소요 시간 점수 (최대 15점)
    if estimated_minutes <= 30:
        duration_score = 15

    elif estimated_minutes <= 60:
        duration_score = 12

    elif estimated_minutes <= 120:
        duration_score = 8

    else:
        duration_score = 5

    # 7. 최종 우선순위 점수
    total_score = (
        deadline_score
        + importance_score
        + duration_score
    )

    # 8. 우선순위 등급
    if total_score >= 75:
        priority_label = "최우선"

    elif total_score >= 60:
        priority_label = "높음"

    elif total_score >= 40:
        priority_label = "보통"

    else:
        priority_label = "여유"

    # 9. 추천 이유
    reason = (
        f"{importance} 중요도 "
        f"({importance_score}점) · "
        f"{deadline_reason} "
        f"({deadline_score}점) · "
        f"예상 {estimated_minutes}분 "
        f"({duration_score}점)"
    )

    return {
        "우선순위 점수": total_score,
        "우선순위": priority_label,
        "추천 이유": reason
    }
