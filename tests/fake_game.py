"""A game that exists only in memory, for the shared flow's tests."""

from src.games.base import Extraction, GameModule, GameSession, Line, WriteResult
from src.games.guard import NoGuard


class FakeSession(GameSession):
    def __init__(self, ctx, game):
        self.ctx, self.game = ctx, game
        self.cache_file = ctx.path / "cache" / "translation_cache.json"

    def extract(self):
        self.game.calls.append("extract")
        self.game.on_extract()
        return Extraction([Line(id=f"L{i}", text=t) for i, t in enumerate(self.game.texts)])

    def write(self, extraction, outcome):
        self.game.calls.append("write")
        self.game.written = dict(outcome.translations)
        return WriteResult(files_written=1, failed=list(self.game.unwritable), output_path=str(self.ctx.path))

    def backup(self):
        self.game.calls.append("backup")
        return "token"

    def restore_backup(self, token):
        self.game.calls.append(f"restore {token}")


class FakeGame(GameModule):
    id, label, guard = "fake", "Fake Engine", NoGuard()

    def __init__(self, texts):
        self.texts, self.calls, self.written, self.unwritable = texts, [], None, []
        self.on_extract = lambda: None

    def inspect(self, path, config):
        return {}

    def open(self, ctx):
        return FakeSession(ctx, self)
