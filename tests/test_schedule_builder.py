
import pytest

from modules.schedule_builder import build_daily_schedule


def test_build_schedule_with_breaks():
    tasks = [
        {
            "title": "ERP 공부",
            "category": "학습",
            "estimated_minutes": 60,
            "importance": "높음",
            "우선순위 점수": 90
        },
        {
            "title": "자소서 작성",
            "category": "취업",
            "estimated_minutes": 30,
            "importance": "보통",
            "우선순위 점수": 70
        }
    ]

    result = build_daily_schedule(
        tasks,
        start_time="09:00",
        break_minutes=10
    )

    schedule = result["schedule"]

    assert len(schedule) == 3
    assert schedule[0]["시작"] == "09:00"
    assert schedule[0]["종료"] == "10:00"
    assert schedule[1]["유형"] == "휴식"
    assert schedule[1]["시작"] == "10:00"
    assert schedule[1]["종료"] == "10:10"
    assert schedule[2]["시작"] == "10:10"
    assert schedule[2]["종료"] == "10:40"

    assert result["total_work_minutes"] == 90
    assert result["total_break_minutes"] == 10
    assert result["total_planned_minutes"] == 100
    assert result["finish_time"] == "10:40"


def test_single_task_has_no_break_after_it():
    tasks = [
        {
            "title": "ERP 공부",
            "estimated_minutes": 45
        }
    ]

    result = build_daily_schedule(
        tasks,
        start_time="13:30",
        break_minutes=10
    )

    assert len(result["schedule"]) == 1
    assert result["schedule"][0]["시작"] == "13:30"
    assert result["schedule"][0]["종료"] == "14:15"
    assert result["total_break_minutes"] == 0
    assert result["finish_time"] == "14:15"


def test_empty_task_list():
    result = build_daily_schedule(
        [],
        start_time="09:00",
        break_minutes=10
    )

    assert result["schedule"] == []
    assert result["total_work_minutes"] == 0
    assert result["total_break_minutes"] == 0
    assert result["total_planned_minutes"] == 0
    assert result["finish_time"] == "09:00"


def test_schedule_without_breaks():
    tasks = [
        {
            "title": "업무 A",
            "estimated_minutes": 30
        },
        {
            "title": "업무 B",
            "estimated_minutes": 60
        }
    ]

    result = build_daily_schedule(
        tasks,
        start_time="10:00",
        break_minutes=0
    )

    assert len(result["schedule"]) == 2
    assert result["schedule"][0]["종료"] == "10:30"
    assert result["schedule"][1]["시작"] == "10:30"
    assert result["schedule"][1]["종료"] == "11:30"
    assert result["total_break_minutes"] == 0


def test_invalid_time_and_break():
    with pytest.raises(ValueError):
        build_daily_schedule(
            [],
            start_time="잘못된 시간"
        )

    with pytest.raises(ValueError):
        build_daily_schedule(
            [],
            start_time="09:00",
            break_minutes=-10
        )
