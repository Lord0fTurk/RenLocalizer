"""
Adapter for RPA archive extraction in Ren'Py games.

Extraction always goes through the built-in ``rpa_parser``. The third-party
``unrpa`` package used to be tried first, but it unpickles the archive index
with a bare ``pickle.loads`` and joins the stored file names onto the output
folder without a containment check: a crafted .rpa could run code or write
outside the game folder. The built-in parser reads the index with a
restricted unpickler and refuses paths that leave the output folder.

Not supported (they were only reachable through ``unrpa``): RPA-1.0 and the
ZiX / ALT / RPA-3.2 / RPA-4.0 variants that need a game-specific loader.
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

    def extract_game(self, game_dir: Path) -> bool:
        """
        Finds all .rpa files in the game directory and extracts them.
        
        Args:
            game_dir: The 'game' directory of the Ren'Py project.
            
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
        # Prioritize script archives first so game dialogues and code are extracted early
        rpa_files.sort(key=lambda p: (0 if 'script' in p.name.lower() else 1, p.name.lower()))
        
        self.logger.info(f"Found {len(rpa_files)} RPA files in {game_dir}")
        
        if not rpa_files:
            self.logger.info("No .rpa files found to extract.")
            return True

        success_count = 0
        for rpa_file in rpa_files:
            self.logger.info(f"Processing: {rpa_file.name}")
            
            if self.extract_rpa(rpa_file, rpa_file.parent):
                success_count += 1
                
                # Delete the rpa file to save space and avoid Ren'Py archive conflict
                try:
                    rpa_file.unlink()
                    self.logger.info(f"Deleted original archive {rpa_file.name} to save space.")
                except OSError as e:
                    self.logger.warning(f"Could not delete {rpa_file}: {e}")
            else:
                self.logger.warning("Extraction incomplete; original archive kept: %s", rpa_file)

        self.logger.info(f"Extraction complete: {success_count}/{len(rpa_files)} archives")
        return success_count == len(rpa_files)


