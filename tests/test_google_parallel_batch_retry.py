# -*- coding: utf-8 -*-
"""Lines the batch separator lost are retried in parallel (bounded), each into its own slot."""
import asyncio
from pathlib import Path

from src.translation.base import TranslationEngine, TranslationRequest, TranslationResult
from src.translation.google import GoogleTranslator
from src.utils.config import ConfigManager
from src.games.renpy.guard import RENPY_GUARD


def _req(text):
    return TranslationRequest(text=text, source_lang="en", target_lang="tr", engine=TranslationEngine.GOOGLE, guard=RENPY_GUARD)


def _res(src, out, ok=True, conf=0.9):
    return TranslationResult(src, out, "en", "tr", TranslationEngine.GOOGLE, ok, confidence=conf)


def test_failed_lines_are_retried_concurrently_and_land_in_place(tmp_path: Path, monkeypatch):
    gt = GoogleTranslator(config_manager=ConfigManager(config_file=str(tmp_path / "config.json")))
    texts = [f"line {i}" for i in range(8)]
    failed = {1, 3, 4, 6}

    first_pass = [_res(t, t, conf=0.0 if i in failed else 0.9) for i, t in enumerate(texts)]

    async def fake_separator(batch):
        return first_pass

    in_flight = 0
    peak = 0

    async def fake_single(req):
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.02)
        in_flight -= 1
        return _res(req.text, "TR " + req.text)

    monkeypatch.setattr(gt, "_try_batch_separator", fake_separator)
    monkeypatch.setattr(gt, "_translate_single_google", fake_single)
    gt._router._health[gt._router.FAMILY_PRIMARY].record_success()

    out = asyncio.run(gt._multi_q([_req(t) for t in texts]))

    for i, text in enumerate(texts):
        assert out[i].translated_text == ("TR " + text if i in failed else text)
    assert 1 < peak <= 3, peak  # parallel, but bounded
