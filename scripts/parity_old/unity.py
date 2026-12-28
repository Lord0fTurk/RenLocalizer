"""Record what UnityLocalizer does with a copy of a game."""
import sys

from _common import fake_manager, main


def run(game, language, texts):
    from src.core.pipeline.orchestrator import UnityTranslationPipeline
    from src.core.translators.base import TranslationResult
    from src.core.translators.manager import TranslationManager
    fake_manager(TranslationManager, TranslationResult, texts)
    UnityTranslationPipeline().run_unified_localization_pipeline(
        game, language, patch_loose_files=True, source_lang="en")


if __name__ == "__main__":  # the harvester starts worker processes that import this file
    sys.exit(main("UnityLocalizer", "UNITYLOCALIZER_DATA_DIR", run))
