"""The file handling of a run, without a game folder of its own."""
from src.games.rpgmaker.workshop import Workshop


def make_shop(settings=None, backup_dir=None) -> Workshop:
    return Workshop(dict(settings or {}), backup_dir=backup_dir)
