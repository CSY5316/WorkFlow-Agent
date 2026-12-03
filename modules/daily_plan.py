
def recommend_daily_tasks(tasks, available_minutes):
    """
    하루 가용 시간을 기준으로 처리할 업무를 추천한다.

    우선순위 점수가 높은 업무부터 선택하며,
    남은 시간에 들어가지 않는 업무는 건너뛰고
    다음 업무를 계속 검토한다.
    """

    # 가용 시간 확인
    try:
        available_minutes = int(available_minutes)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("가용 시간은 정수로 입력해야 합니다.")

    if available_minutes <= 0:
        raise ValueError("가용 시간은 1분 이상이어야 합니다.")

    # 업무 데이터 정리
    normalized_tasks = []

    for index, task in enumerate(tasks):
        task_data = dict(task)

        try:
            estimated_minutes = int(
                task_data.get("estimated_minutes", 60)
            )
        except (TypeError, ValueError, OverflowError):
            estimated_minutes = 60

        estimated_minutes = max(5, estimated_minutes)

        try:
            priority_score = float(
                task_data.get("우선순위 점수", 0)
            )
        except (TypeError, ValueError, OverflowError):
            priority_score = 0

        task_data["estimated_minutes"] = estimated_minutes
        task_data["우선순위 점수"] = priority_score

        normalized_tasks.append(
            (index, task_data)
        )

    # 우선순위 점수가 높은 업무부터 정렬
    normalized_tasks.sort(
        key=lambda item: item[1]["우선순위 점수"],
        reverse=True
    )

    selected_tasks = []
    deferred_tasks = []

    used_minutes = 0
    remaining_minutes = available_minutes

    # 가용 시간 안에서 업무 선택
    for _, task in normalized_tasks:

        duration = task["estimated_minutes"]

        if duration <= remaining_minutes:
            selected_tasks.append(task)

            used_minutes += duration
            remaining_minutes -= duration

        else:
            deferred_tasks.append(task)

    return {
        "selected_tasks": selected_tasks,
        "deferred_tasks": deferred_tasks,
        "available_minutes": available_minutes,
        "used_minutes": used_minutes,
        "remaining_minutes": remaining_minutes
    }
