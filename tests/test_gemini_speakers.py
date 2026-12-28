"""Gemini is told who speaks, as the other AI services are."""
import asyncio

import pytest

from src.games.renpy.guard import RENPY_GUARD
from src.translation import TranslationEngine, TranslationRequest

pytest.importorskip("google.genai")


def _translate(answer):
    from src.translation.ai_translator import GeminiTranslator

    translator, sent = GeminiTranslator(api_key="fake-key"), []

    async def fake_generate(contents, system_instruction, max_tokens, temperature):
        sent.append((contents, system_instruction))
        return answer

    translator._generate = fake_generate
    requests = [TranslationRequest(text=text, source_lang="en", target_lang="tr", engine=TranslationEngine.GEMINI,
                                   metadata={"character": speaker}, guard=RENPY_GUARD)
                for text, speaker in (("Good morning.", 'Old "Man" <1>'), ("The wind is cold.", None))]
    return asyncio.run(translator.translate_batch(requests)), sent


def test_a_batch_names_the_speaker_of_each_line():
    _, sent = _translate('<translations><item id="0">Günaydın.</item><item id="1">Rüzgâr soğuk.</item></translations>')
    contents, system = sent[0]
    assert '<item id="0" speaker="Old &quot;Man&quot; &lt;1&gt;">Good morning.</item>' in contents
    assert '<item id="1">The wind is cold.</item>' in contents
    assert "speaker" in system


@pytest.mark.parametrize("tail", ["</translations>", ""])      # the second one is read without an XML parser
def test_an_answer_that_repeats_the_speaker_is_read(tail):
    results, sent = _translate(
        f'<translations><item id="0" speaker="Old Man">Günaydın.</item><item id="1">Rüzgâr soğuk.</item>{tail}')
    assert [result.translated_text for result in results] == ["Günaydın.", "Rüzgâr soğuk."]
    assert len(sent) == 1
