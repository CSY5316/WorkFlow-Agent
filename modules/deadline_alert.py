
from datetime import date


def get_deadline_alert(due_date, status, today=None):
    """업무의 마감일을 분석해 알림 정보를 반환한다."""

    if today is None:
        today = date.today()

    # 완료 업무와 마감일이 없는 업무는 제외
    if status != "미완료" or not due_date:
        return None

    # 날짜 변환
    try:
        if isinstance(due_date, date):
            due = due_date
        else:
            due = date.fromisoformat(str(due_date).strip())

    except (ValueError, TypeError):
        return None

    days_left = (due - today).days

    # 마감일 초과
    if days_left < 0:
        return {
            "level": "긴급",
            "label": "기한 초과",
            "message": f"마감일이 {abs(days_left)}일 지났습니다.",
            "days_left": days_left
        }

    # 오늘 마감
    elif days_left == 0:
        return {
            "level": "긴급",
            "label": "오늘 마감",
            "message": "오늘까지 완료해야 하는 업무입니다.",
            "days_left": days_left
        }

    # 내일 마감
    elif days_left == 1:
        return {
            "level": "높음",
            "label": "내일 마감",
            "message": "내일까지 완료해야 하는 업무입니다.",
            "days_left": days_left
        }

    # 3일 이내 마감
    elif days_left <= 3:
        return {
            "level": "높음",
            "label": "마감 임박",
            "message": f"마감까지 {days_left}일 남았습니다.",
            "days_left": days_left
        }

    # 7일 이내 마감
    elif days_left <= 7:
        return {
            "level": "보통",
            "label": "마감 예정",
            "message": f"마감까지 {days_left}일 남았습니다.",
            "days_left": days_left
        }

    # 7일 초과 업무는 알림 대상에서 제외
    return None
