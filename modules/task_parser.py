
import re
from datetime import date, timedelta


def extract_due_date(text, today=None):
    """문장에서 마감일을 찾아 YYYY-MM-DD 형식으로 반환한다."""

    if today is None:
        today = date.today()

    # YYYY-MM-DD 형식
    match = re.search(
        r"(20\d{2})[-./](\d{1,2})[-./](\d{1,2})",
        text
    )

    if match:
        try:
            due = date(
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3))
            )
            return due.isoformat(), match.group(0)
        except ValueError:
            pass

    # 12월 10일 형식
    match = re.search(
        r"(\d{1,2})월\s*(\d{1,2})일",
        text
    )

    if match:
        try:
            due = date(
                today.year,
                int(match.group(1)),
                int(match.group(2))
            )

            if due < today:
                due = date(
                    today.year + 1,
                    int(match.group(1)),
                    int(match.group(2))
                )

            return due.isoformat(), match.group(0)

        except ValueError:
            pass

    # 상대적인 날짜
    relative_dates = {
        "오늘": today,
        "내일": today + timedelta(days=1),
        "모레": today + timedelta(days=2)
    }

    for keyword, due in relative_dates.items():
        if keyword in text:
            return due.isoformat(), keyword

    return None, None


def extract_importance(text):
    """중요도를 추출한다."""

    match = re.search(
        r"중요도\s*(?:는|가|:)?\s*(높음|보통|낮음)",
        text
    )

    if match:
        return match.group(1)

    return "보통"


def extract_category(text):
    """키워드를 기준으로 업무 분류를 추정한다."""

    keywords = {
        "취업": [
            "취업", "이력서", "자소서", "면접",
            "채용", "지원서", "입사지원"
        ],
        "학습": [
            "공부", "기출", "시험", "ERP",
            "토익", "자격증", "복습", "강의", "학습"
        ]
    }

    for category, words in keywords.items():
        if any(word in text for word in words):
            return category

    return "개인"


def parse_task_text(text):
    """자연어 업무 문장을 구조화된 정보로 변환한다."""

    due_date, date_text = extract_due_date(text)
    importance = extract_importance(text)
    category = extract_category(text)

    title = text

    # 마감일 표현 제거
    if date_text:
        title = re.sub(
            re.escape(date_text) + r"\s*(?:까지)?",
            "",
            title,
            count=1
        )

    # 중요도 표현 제거
    title = re.sub(
        r"중요도\s*(?:는|가|:)?\s*(?:높음|보통|낮음)",
        "",
        title
    )

    # 불필요한 공백과 문장부호 정리
    title = re.sub(r"\s+", " ", title)
    title = title.strip(" .,!?:;")

    return {
        "title": title,
        "category": category,
        "importance": importance,
        "due_date": due_date
    }
