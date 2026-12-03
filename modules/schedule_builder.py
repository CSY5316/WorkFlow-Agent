
from datetime import date, datetime, time, timedelta


def build_daily_schedule(
    tasks,
    start_time="09:00",
    break_minutes=10
):
    """
    업무 목록을 시작 시간부터 순서대로 배치해 하루 일정표를 생성한다.

    업무 사이에는 지정한 휴식 시간을 배치한다.
    마지막 업무 뒤에는 휴식 시간을 추가하지 않는다.
    """

    # 1. 시작 시간 변환
    if isinstance(start_time, datetime):
        start_time = start_time.time()

    if isinstance(start_time, str):
        try:
            start_time = datetime.strptime(
                start_time.strip(),
                "%H:%M"
            ).time()
        except ValueError:
            raise ValueError(
                "시작 시간은 HH:MM 형식으로 입력해야 합니다."
            )

    if not isinstance(start_time, time):
        raise ValueError("올바른 시작 시간을 입력해 주세요.")

    # 2. 휴식 시간 검증
    try:
        break_minutes = int(break_minutes)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("휴식 시간은 정수로 입력해야 합니다.")

    if break_minutes < 0:
        raise ValueError("휴식 시간은 0분 이상이어야 합니다.")

    # 3. 시작 시간 설정
    current_time = datetime.combine(
        date.today(),
        start_time
    )

    schedule = []

    total_work_minutes = 0
    total_break_minutes = 0

    tasks = list(tasks)

    # 4. 업무별 일정 생성
    for index, task in enumerate(tasks):

        try:
            duration = int(
                task.get("estimated_minutes", 60)
            )
        except (TypeError, ValueError, OverflowError):
            duration = 60

        duration = max(5, duration)

        task_start = current_time
        task_end = task_start + timedelta(
            minutes=duration
        )

        schedule.append({
            "유형": "업무",
            "일정": task.get("title", "업무"),
            "분류": task.get("category", ""),
            "시작": task_start.strftime("%H:%M"),
            "종료": task_end.strftime("%H:%M"),
            "소요 시간(분)": duration,
            "중요도": task.get("importance", ""),
            "우선순위 점수": task.get("우선순위 점수", 0)
        })

        current_time = task_end
        total_work_minutes += duration

        # 마지막 업무 뒤에는 휴식 시간을 배치하지 않는다.
        if index < len(tasks) - 1 and break_minutes > 0:

            break_start = current_time
            break_end = break_start + timedelta(
                minutes=break_minutes
            )

            schedule.append({
                "유형": "휴식",
                "일정": "휴식",
                "분류": "",
                "시작": break_start.strftime("%H:%M"),
                "종료": break_end.strftime("%H:%M"),
                "소요 시간(분)": break_minutes,
                "중요도": "",
                "우선순위 점수": ""
            })

            current_time = break_end
            total_break_minutes += break_minutes

    # 5. 최종 일정 정보 반환
    return {
        "schedule": schedule,
        "start_time": start_time.strftime("%H:%M"),
        "finish_time": current_time.strftime("%H:%M"),
        "total_work_minutes": total_work_minutes,
        "total_break_minutes": total_break_minutes,
        "total_planned_minutes": (
            total_work_minutes + total_break_minutes
        )
    }
