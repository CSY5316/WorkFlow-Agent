from datetime import date

from modules.priority_score import calculate_priority


def test_overdue_high_importance_short_task():
    result = calculate_priority(
        due_date="2026-12-02",
        importance="높음",
        estimated_minutes=30,
        today=date(2026, 12, 3)
    )

    assert result["우선순위 점수"] == 95
    assert result["우선순위"] == "최우선"


def test_task_due_today():
    result = calculate_priority(
        due_date="2026-12-03",
        importance="보통",
        estimated_minutes=60,
        today=date(2026, 12, 3)
    )

    assert result["우선순위 점수"] == 77
    assert result["우선순위"] == "최우선"


def test_task_within_three_days():
    result = calculate_priority(
        due_date="2026-12-06",
        importance="높음",
        estimated_minutes=120,
        today=date(2026, 12, 3)
    )

    assert result["우선순위 점수"] == 73
    assert result["우선순위"] == "높음"


def test_task_without_deadline():
    result = calculate_priority(
        due_date=None,
        importance="낮음",
        estimated_minutes=180,
        today=date(2026, 12, 3)
    )

    assert result["우선순위 점수"] == 15
    assert result["우선순위"] == "여유"
    assert "마감일 미정" in result["추천 이유"]


def test_invalid_date_and_duration():
    result = calculate_priority(
        due_date="잘못된 날짜",
        importance="보통",
        estimated_minutes="잘못된 시간",
        today=date(2026, 12, 3)
    )

    assert result["우선순위 점수"] == 32
    assert result["우선순위"] == "여유"