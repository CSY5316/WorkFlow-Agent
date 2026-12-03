
import pytest

from modules.daily_plan import recommend_daily_tasks


def test_recommend_tasks_within_available_time():
    tasks = [
        {
            "title": "업무 A",
            "estimated_minutes": 60,
            "우선순위 점수": 90
        },
        {
            "title": "업무 B",
            "estimated_minutes": 50,
            "우선순위 점수": 80
        },
        {
            "title": "업무 C",
            "estimated_minutes": 30,
            "우선순위 점수": 70
        }
    ]

    result = recommend_daily_tasks(tasks, 100)

    selected_titles = [
        task["title"]
        for task in result["selected_tasks"]
    ]

    deferred_titles = [
        task["title"]
        for task in result["deferred_tasks"]
    ]

    assert selected_titles == ["업무 A", "업무 C"]
    assert deferred_titles == ["업무 B"]
    assert result["used_minutes"] == 90
    assert result["remaining_minutes"] == 10


def test_recommend_tasks_by_priority_score():
    tasks = [
        {
            "title": "낮은 우선순위",
            "estimated_minutes": 30,
            "우선순위 점수": 40
        },
        {
            "title": "높은 우선순위",
            "estimated_minutes": 30,
            "우선순위 점수": 90
        }
    ]

    result = recommend_daily_tasks(tasks, 30)

    assert result["selected_tasks"][0]["title"] == "높은 우선순위"
    assert result["deferred_tasks"][0]["title"] == "낮은 우선순위"


def test_all_tasks_selected_when_time_is_sufficient():
    tasks = [
        {
            "title": "업무 A",
            "estimated_minutes": 30,
            "우선순위 점수": 80
        },
        {
            "title": "업무 B",
            "estimated_minutes": 60,
            "우선순위 점수": 70
        }
    ]

    result = recommend_daily_tasks(tasks, 120)

    assert len(result["selected_tasks"]) == 2
    assert len(result["deferred_tasks"]) == 0
    assert result["used_minutes"] == 90
    assert result["remaining_minutes"] == 30


def test_empty_task_list():
    result = recommend_daily_tasks([], 120)

    assert result["selected_tasks"] == []
    assert result["deferred_tasks"] == []
    assert result["used_minutes"] == 0
    assert result["remaining_minutes"] == 120


def test_invalid_available_minutes():
    with pytest.raises(ValueError):
        recommend_daily_tasks([], 0)

    with pytest.raises(ValueError):
        recommend_daily_tasks([], -30)

    with pytest.raises(ValueError):
        recommend_daily_tasks([], "잘못된 시간")
