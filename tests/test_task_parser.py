import unittest
from datetime import date

from modules.task_parser import (
    parse_task_text,
    extract_due_date
)


class TestTaskParser(unittest.TestCase):

    def test_explicit_date(self):
        result = parse_task_text(
            "2026-12-10까지 ERP 기출문제 풀기"
        )
        self.assertEqual(result["due_date"], "2026-12-10")

    def test_relative_date(self):
        result = extract_due_date(
            "내일까지 토익 단어 외우기",
            today=date(2026, 12, 2)
        )
        self.assertEqual(result[0], "2026-12-03")

    def test_importance(self):
        result = parse_task_text(
            "ERP 공부하기. 중요도는 높음"
        )
        self.assertEqual(result["importance"], "높음")

    def test_category(self):
        result = parse_task_text(
            "토익 단어 50개 외우기"
        )
        self.assertEqual(result["category"], "학습")


if __name__ == "__main__":
    unittest.main()