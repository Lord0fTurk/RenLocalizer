"""Record what GodotLocalizer does with a copy of a game."""
import os
import sys

from _common import fake_manager, main


def run(game, language, texts):
    from src.core.pipeline.orchestrator import GodotTranslationPipeline
    from src.core.translators.base import TranslationResult
    from src.core.translators.manager import TranslationManager
    fake_manager(TranslationManager, TranslationResult, texts)
    pipeline = GodotTranslationPipeline()
    pipeline.gdre_path = os.environ.get("PARITY_GDRE", "")
    pipeline.run(game, language, source_lang="en")


if __name__ == "__main__":
    sys.exit(main("GodotLocalizer", "GODOTLOCALIZER_DATA_DIR", run))
