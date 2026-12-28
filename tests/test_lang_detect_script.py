# -*- coding: utf-8 -*-
"""Scripts that name their language are recognised by counting lines, not by the model."""
import pytest

from src.utils.lang_detect import detect_source_language

ENGLISH = ["The door is locked and you have no key for it."] * 3


@pytest.mark.parametrize(("line", "code"), [
    ("それは本当に起きたことですか", "ja"), ("문이 잠겨 있고 열쇠가 없습니다", "ko"), ("门是锁着的，你没有钥匙", "zh-CN"),
    ("ประตูถูกล็อคอยู่", "th"), ("<color=red>Η πόρτα είναι κλειδωμένη</color>", "el"),
])
def test_a_decisive_script_is_recognised(line, code):
    assert detect_source_language([line] * 10 + ENGLISH) == code


def test_kanji_only_lines_count_as_japanese_beside_kana():
    assert detect_source_language(["勇者は旅に出た"] * 6 + ["最終決戦開始"] * 6) == "ja"


def test_a_few_foreign_names_do_not_decide():
    assert detect_source_language(["アルス"] * 3 + ENGLISH * 6) == "en"
