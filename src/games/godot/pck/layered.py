# -*- coding: utf-8 -*-
"""A game's package with the packs it mounts on top of it, read as one."""
from __future__ import annotations

from pathlib import Path
from typing import Sequence

from src.games.godot.pck.reader import PCKReader


class LayeredPCKReader(PCKReader):
    """Every file comes from the last pack that holds it, as in the running game.

    Everything else (``file_path``, engine version, key) is the main package's.
    """

    def __init__(self, main: PCKReader, layers: Sequence[PCKReader]) -> None:
        self.__dict__.update(main.__dict__)
        self.layers = tuple(layers)
        self.entries = dict(main.entries)
        self._owner = {path: main for path in main.entries}
        for layer in self.layers:
            self.entries.update(layer.entries)
            self._owner.update((path, layer) for path in layer.entries)

    def from_layer(self, path: str) -> bool:
        return self._owner.get(path) in self.layers

    def read_file_bytes(self, internal_path: str, verify_md5: bool = False) -> bytes | None:
        owner = self._owner.get(internal_path)
        return owner.read_file_bytes(internal_path, verify_md5) if owner else None

    def extract_file(self, internal_path: str, output_path: str | Path, verify_md5: bool = True) -> bool:
        owner = self._owner.get(internal_path)
        return owner.extract_file(internal_path, output_path, verify_md5) if owner else False
