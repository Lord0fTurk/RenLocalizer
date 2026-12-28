"""Record what RPGMLocalizer does with a copy of a game."""
import sys

from _common import MARK, main


def run(game, language, texts):
    from src.core import translation_pipeline
    from src.core.translators.base import BaseTranslator, TranslationResult

    class Fake(BaseTranslator):
        async def translate_batch(self, requests, progress_callback=None):
            texts.extend(request["text"] for request in requests)
            return [TranslationResult(
                request["text"], MARK + request["text"], "en", language, True, metadata=request["metadata"])
                for request in requests]

    translation_pipeline.create_translator = lambda settings: Fake()
    pipeline = translation_pipeline.TranslationPipeline({
        "project_path": str(game), "target_lang": language, "source_lang": "en", "use_cache": False,
        "batch_size": 1, "concurrent_requests": 1,  # one text per request: the fake engine cannot keep joined lines apart
    })
    results = []
    pipeline.finished.connect(lambda success, message: results.append((success, message)))
    pipeline.run()
    if not results or not results[0][0]:
        raise SystemExit(f"RPGMLocalizer failed: {results}")


if __name__ == "__main__":
    sys.exit(main("RPGMLocalizer", "RPGMLOCALIZER_DATA_DIR", run))
