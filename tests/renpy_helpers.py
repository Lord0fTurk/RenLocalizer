"""A runner set up for a Ren'Py game, for tests that translate one."""

from src.games.renpy.module import RENPY
from src.pipeline import GameRunner
from src.translation import TranslationEngine


class RenPyRun(GameRunner):
    def configure(self, game_exe_path, target_language, source_language="en", engine=TranslationEngine.GOOGLE,
                  auto_unren=True, use_proxy=False, include_deep_scan=False, include_rpyc=None, is_tl_mode=False,
                  retranslate_from_scratch=False):
        super().configure(
            RENPY, game_exe_path, target_language=target_language, source_language=source_language, engine=engine,
            use_proxy=use_proxy, from_scratch=retranslate_from_scratch,
            options={"auto_unren": auto_unren, "include_deep_scan": include_deep_scan, "include_rpyc": include_rpyc,
                     "tl_mode": is_tl_mode})

    def result(self):
        """Run and return the result."""
        results = []
        self.finished.connect(results.append)
        self.run()
        return results[0]

    def translate_entries(self, entries):
        """Translations of tl entries by id and by text."""
        self.outcome = self.translate(self.session._lines(entries))
        return {**self.outcome.by_text, **self.outcome.translations}
