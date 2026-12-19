"""
Adapter for RPA archive extraction in Ren'Py games.

Extraction always goes through the built-in ``rpa_parser``. The third-party
``unrpa`` package used to be tried first, but it unpickles the archive index
with a bare ``pickle.loads`` and joins the stored file names onto the output
folder without a containment check: a crafted .rpa could run code or write
outside the game folder. The built-in parser reads the index with a
restricted unpickler and refuses paths that leave the output folder.

Supported: RPA-2.0, RPA-3.0, RPA-4.0 and other 3-field headers (HHH-1.0, ...),
ALT-1.0. Not supported: RPA-1.0 (separate .rpi index) and ZiX, which needs the
game's own loader. (The old adapter never sent ZiX / ALT / RPA-3.2 / RPA-4.0 to
``unrpa`` either: only RPA-1.0/2.0/3.0 headers went there.)

How extraction follows Ren'Py: archive names are relative to ``game/`` whatever
folder the archive sits in, a loose file always wins over an archive entry, and
when two archives hold the same name the one sorting last by file name wins.
So every archive is extracted into ``game/``, winners first, and a file that is
already there is never replaced.
"""

import logging
from pathlib import Path


class UnrpaAdapter:
    """RPA extraction adapter (name kept for existing callers)."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    @staticmethod
    def is_available() -> bool:
        """The built-in parser is always present."""
        return True

    def extract_rpa(self, rpa_path: Path, output_dir: Path) -> bool:
        """
        Extract a single RPA file to the output directory.

        Returns:
            bool: True if extraction was successful, False otherwise.
        """
        if not rpa_path.exists():
            self.logger.error(f"RPA file not found: {rpa_path}")
            return False
        return self._extract_native(rpa_path, output_dir)

    def _extract_native(self, rpa_path: Path, output_dir: Path) -> bool:
        """Extract using native RPA parser (PyInstaller compatible)."""
        try:
            self.logger.info(f"Extracting {rpa_path} with native parser...")
            
            from src.utils.rpa_parser import RPAParser
            
            parser = RPAParser()
            result = parser.extract_archive(rpa_path, output_dir)
            
            if result:
                self.logger.info(f"Successfully extracted {rpa_path.name}")
            else:
                self.logger.error(f"Native extraction failed for {rpa_path.name}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Native extraction error: {e}")
            import traceback
            self.logger.debug(traceback.format_exc())
            return False

    def extract_game(self, game_dir: Path, delete_archives: bool = True) -> bool:
        """
        Finds all .rpa files under the game directory and extracts them into it.

        Args:
            game_dir: The 'game' directory of the Ren'Py project.
            delete_archives: Remove each archive once it is fully extracted
                (saves disk space; the extracted files are what Ren'Py then
                uses). Off keeps every archive untouched.

        Returns:
            bool: True if every archive was fully extracted or none were found.
        """
        if not game_dir.exists():
            self.logger.error(f"Game directory not found: {game_dir}")
            return False

        # Linux stays case-sensitive, so we should check both .rpa and .RPA
        rpa_files = list(game_dir.glob("**/*.rpa")) + list(game_dir.glob("**/*.RPA"))
        # De-duplicate in case of weird file systems
        rpa_files = list(set(rpa_files))
        # Ren'Py lets the archive that sorts last by name win; extracting it
        # first and never overwriting makes the result match what the game sees.
        rpa_files.sort(key=lambda p: (p.name.lower(), p.as_posix().lower()), reverse=True)

        self.logger.info(f"Found {len(rpa_files)} RPA files in {game_dir}")

        if not rpa_files:
            self.logger.info("No .rpa files found to extract.")
            return True

        success_count = 0
        for rpa_file in rpa_files:
            self.logger.info(f"Processing: {rpa_file.name}")

            if rpa_file.parent != game_dir:
                self.logger.info(f"{rpa_file.name} is in a sub-folder; its files are extracted into {game_dir}")

            if self.extract_rpa(rpa_file, game_dir):
                success_count += 1

                if delete_archives:
                    try:
                        rpa_file.unlink()
                        self.logger.info(f"Deleted original archive {rpa_file.name} to save space.")
                    except OSError as e:
                        self.logger.warning(f"Could not delete {rpa_file}: {e}")
                else:
                    self.logger.info(f"Kept original archive {rpa_file.name}.")
            else:
                self.logger.warning("Extraction incomplete; original archive kept: %s", rpa_file)

        self.logger.info(f"Extraction complete: {success_count}/{len(rpa_files)} archives")
        return success_count == len(rpa_files)
