"""Record what this app does with a copy of a game, in the form the old apps are recorded in."""
import os
import sys

from _common import MARK, main


def run(game, language, texts):
    from src.games.base import TranslationOutcome
    from src.games.registry import detect_game, load_module
    from src.pipeline.runner import GameRunner
    from src.utils.config import ConfigManager

    config = ConfigManager()
    module = load_module(detect_game(game)[0].game_type)
    runner = GameRunner(config, None)
    options = {**module.run_options(config), "gdre_path": os.environ.get("PARITY_GDRE", "")}
    runner.configure(module, game, target_language={"tr": "turkish"}.get(language, language),
                     source_language="en", options=options)

    def translate(lines):
        texts.extend(line.text for line in lines)
        return TranslationOutcome(translations={line.id: MARK + line.text for line in lines},
                                  counts={"sent": len(lines)})

    runner.translate = translate
    results = []
    runner.finished.connect(results.append)
    runner.run()
    if not results[0].success:
        raise SystemExit(results[0].message)


if __name__ == "__main__":
    sys.exit(main("..", "PARITY_DATA_DIR", run))   # "Projeler/.." is this project
