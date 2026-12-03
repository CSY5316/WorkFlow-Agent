
import json
import sqlite3

import pytest

from modules import schedule_storage


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    """테스트 전용 임시 데이터베이스 사용"""

    test_db = tmp_path / "test_workflow.db"

    monkeypatch.setattr(
        schedule_storage,
        "DB_PATH",
        test_db
    )

    schedule_storage.ensure_schedule_table()

    return test_db


def sample_schedule():
    """테스트용 시간표 데이터"""

    return {
        "schedule": [
            {
                "유형": "업무",
                "일정": "이력서 작성",
                "분류": "취업",
                "시작": "09:00",
                "종료": "10:00",
                "소요 시간(분)": 60,
                "중요도": 5,
                "우선순위 점수": 90
            },
            {
                "유형": "휴식",
                "일정": "휴식",
                "분류": "",
                "시작": "10:00",
                "종료": "10:10",
                "소요 시간(분)": 10,
                "중요도": "",
                "우선순위 점수": ""
            }
        ],
        "start_time": "09:00",
        "finish_time": "10:10",
        "total_work_minutes": 60,
        "total_break_minutes": 10,
        "total_planned_minutes": 70
    }


def test_ensure_schedule_table_creates_table(temporary_database):
    """시간표 테이블 생성 확인"""

    with sqlite3.connect(temporary_database) as conn:
        result = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'saved_schedules'
        """).fetchone()

    assert result is not None


def test_save_schedule_returns_id(temporary_database):
    """시간표 저장 및 ID 반환 확인"""

    schedule_id = schedule_storage.save_schedule(
        sample_schedule(),
        "테스트 시간표"
    )

    assert isinstance(schedule_id, int)
    assert schedule_id > 0


def test_get_saved_schedules_returns_saved_item(temporary_database):
    """저장된 시간표 목록 조회 확인"""

    schedule_storage.save_schedule(
        sample_schedule(),
        "테스트 시간표"
    )

    schedules = schedule_storage.get_saved_schedules()

    assert len(schedules) == 1
    assert schedules[0]["schedule_name"] == "테스트 시간표"
    assert schedules[0]["start_time"] == "09:00"


def test_load_schedule_returns_schedule_data(temporary_database):
    """저장한 시간표 불러오기 확인"""

    schedule_id = schedule_storage.save_schedule(
        sample_schedule(),
        "불러오기 테스트"
    )

    loaded = schedule_storage.load_schedule(schedule_id)

    assert loaded is not None
    assert loaded["schedule_name"] == "불러오기 테스트"
    assert loaded["schedule"] == sample_schedule()["schedule"]
    assert loaded["finish_time"] == "10:10"


def test_load_schedule_returns_none_for_missing_id(temporary_database):
    """존재하지 않는 시간표 조회 확인"""

    loaded = schedule_storage.load_schedule(9999)

    assert loaded is None


def test_save_schedule_rejects_invalid_data(temporary_database):
    """잘못된 시간표 데이터 거부 확인"""

    with pytest.raises(ValueError):
        schedule_storage.save_schedule(
            {"start_time": "09:00"},
            "잘못된 시간표"
        )
