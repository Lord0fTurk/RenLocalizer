"""Line numbers belong to the request, not to the game: none may reach a text or move one."""
import asyncio

import pytest

from src.games.renpy.guard import RenPyGuard
from src.translation import ai_translator as ai
from src.translation.base import TranslationEngine, TranslationRequest

SOURCES = ["Hello there.", "Good morning.", "Where are you?", "Third day"]


def test_numbers_the_model_added_are_taken_away():
    for shape in ("{}. ", "[{}] ", "({}) ", "{}) "):
        for start in (0, 1):
            answer = [shape.format(at + start) + word for at, word in enumerate("abcd")]
            assert ai._without_added_numbers(SOURCES, answer) == list("abcd")


def test_a_number_that_belongs_to_the_line_stays():
    for answer in (["Merhaba.", "Günaydın.", "3. gün", None], ["1. gün", "Selam", "Neredesin?", "Dört"]):
        assert ai._without_added_numbers(SOURCES, answer) == answer
    menu = ["1. New game", "2. Load game", "3. Quit"]
    assert ai._without_added_numbers(menu, ["1. Yeni", "2. Yükle", "3. Çık"]) == ["1. Yeni", "2. Yükle", "3. Çık"]


def test_lines_counted_from_one_go_to_their_own_line():
    assert ai._parse_scene_batch("[1] a\n[2] b\n[3] c", 3) == ["a", "b", "c"]
    xml = "".join(f'<item id="{at}">{word}</item>' for at, word in enumerate("abc", 1))
    assert ai._parse_xml_batch(f"<translations>{xml}</translations>", 3) == ["a", "b", "c"]
    assert ai._parse_xml_batch(xml, 3) == ["a", "b", "c"]


def test_a_dropped_first_line_moves_no_other_line():
    assert ai._parse_scene_batch("[1] b\n[2] c", 3) == [None, "b", "c"]
    assert ai._parse_xml_batch('<translations><item id="1">b</item><item id="2">c</item></translations>', 3) == [
        None, "b", "c"]
    assert ai._parse_json_batch(
        '{"translations": [{"id": 1, "translated_text": "b"}, {"id": 2, "translated_text": "c"}]}', 3) == [None, "b", "c"]


@pytest.mark.parametrize("answer", [
    "[1] 1. Merhaba.\n[2] 2. Selam.\n[3] 3. Neredesin?",
    '<translations><item id="0">1. Merhaba.</item><item id="1">2. Selam.</item><item id="2">3. Neredesin?</item></translations>',
    '{"translations": [{"id": 0, "translated_text": "[0] Merhaba."}, {"id": 1, "translated_text": "[1] Selam."},'
    ' {"id": 2, "translated_text": "[2] Neredesin?"}]}'])
def test_a_whole_batch_comes_back_clean(answer):
    translator = ai.OpenAITranslator(api_key="k", model="m", base_url="https://proxy.example/v1")

    async def call(*_args, **_kwargs):
        return answer
    translator._call_api = call
    requests = [TranslationRequest(text, "en", "tr", TranslationEngine.OPENAI, guard=RenPyGuard()) for text in SOURCES[:3]]
    results = asyncio.run(translator.translate_batch(requests))
    assert [result.translated_text for result in results] == ["Merhaba.", "Selam.", "Neredesin?"]
