"""
Native RPA Archive Parser for Ren'Py games.

The only RPA reader RenLocalizer uses (the third-party ``unrpa`` package was
dropped: it unpickles the index unrestricted and does not contain file names to
the output folder).

Supported: RPA-2.0, RPA-3.0 and any archive with the same 3-field header (RPA-4.0,
HHH-1.0 with its SHA-256 obfuscated index, ...), plus ALT-1.0. Not supported:
RPA-1.0 (separate .rpi index), ZiX and variants that need the game's own loader.

Extraction never overwrites a file that already exists: Ren'Py reads loose files
in ``game/`` before any archive, so a loose patch file must keep winning.
"""

import pickle
import zlib
import hashlib
import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple, Optional, BinaryIO


# ============================================================================
# RESTRICTED UNPICKLING (Security hardening)
# ============================================================================
# RPA archive indexes are simple data structures:
#   { filename: [(offset, length, prefix), ...] }
# They only need basic container/primitive types. Using raw pickle.loads on
# untrusted game archives is a code-execution attack surface. We mirror the
# proven allowlist pattern from src/core/rpyc_reader.py (RenpyUnpickler). There is
# no fallback to an unrestricted pickle: an index that needs more than the
# allowlist is refused.

logger = logging.getLogger(__name__)

# Allowlist of harmless builtins sufficient to reconstruct an RPA index.
_RPA_SAFE_BUILTINS: Dict[Tuple[str, str], type] = {
    ("builtins", "dict"): dict,
    ("builtins", "list"): list,
    ("builtins", "tuple"): tuple,
    ("builtins", "set"): set,
    ("builtins", "frozenset"): frozenset,
    ("builtins", "str"): str,
    ("builtins", "bytes"): bytes,
    ("builtins", "bytearray"): bytearray,
    ("builtins", "int"): int,
    ("builtins", "float"): float,
    ("builtins", "bool"): bool,
    # Python 2 pickled archives (older games)
    ("__builtin__", "dict"): dict,
    ("__builtin__", "list"): list,
    ("__builtin__", "tuple"): tuple,
    ("__builtin__", "set"): set,
    ("__builtin__", "frozenset"): frozenset,
    ("__builtin__", "str"): str,
    ("__builtin__", "unicode"): str,
    ("__builtin__", "bytes"): bytes,
    ("__builtin__", "int"): int,
    ("__builtin__", "long"): int,
    ("__builtin__", "float"): float,
    ("__builtin__", "bool"): bool,
}


def _rpa_latin1_encode(text, encoding="utf-8"):
    """``_codecs.encode`` as Python 3 writes ``bytes`` into protocol-2 pickles.

    Only the latin-1 spelling is accepted; anything else is not an RPA index.
    """
    if not isinstance(text, str) or str(encoding).lower().replace("_", "-") not in (
        "latin1", "latin-1", "iso-8859-1",
    ):
        raise pickle.UnpicklingError("Unsupported _codecs.encode call in RPA index")
    return text.encode("latin-1")


_RPA_SAFE_BUILTINS[("_codecs", "encode")] = _rpa_latin1_encode  # type: ignore[assignment]


class _RestrictedRPAUnpickler(pickle.Unpickler):
    """Unpickler that only resolves safe builtin types for RPA indexes.

    Any attempt to resolve a disallowed global (e.g. os.system) raises
    UnpicklingError, blocking arbitrary code execution during deserialization.
    """

    def find_class(self, module: str, name: str) -> type:
        key = (module, name)
        if key in _RPA_SAFE_BUILTINS:
            return _RPA_SAFE_BUILTINS[key]
        raise pickle.UnpicklingError(f"Disallowed global in RPA index: {module}.{name}")


def _safe_loads_rpa_index(data: bytes):
    """Deserialize an RPA index safely using restricted unpickling.

    Only allowlisted container and primitive types are resolved.
    Any attempt to resolve disallowed globals (e.g. executable callables)
    strictly raises pickle.UnpicklingError without insecure fallback.
    """
    import io
    # encoding="bytes": Python 2 ``str`` names/prefixes may hold non-ASCII bytes;
    # the default ASCII decoding rejected the whole archive.
    return _RestrictedRPAUnpickler(io.BytesIO(data), encoding="bytes").load()


def _archive_index_keystream(key: int, length: int) -> bytes:
    """
    Derives a `length`-byte keystream from `key` using SHA-256 blocks.
    Used by games (e.g. Harem Corruption / HHH-1.0 and similar obfuscated archives)
    to deobfuscate the compressed archive index.
    """
    seed = key.to_bytes(8, "big") if isinstance(key, int) else key
    out = bytearray()
    counter = 0
    while len(out) < length:
        out += hashlib.sha256(seed + counter.to_bytes(4, "big")).digest()
        counter += 1
    return bytes(out[:length])


def _archive_index_xor(data: bytes, key: int) -> bytes:
    """XORs data with SHA-256 derived keystream."""
    ks = _archive_index_keystream(key, len(data))
    n = len(data)
    return (int.from_bytes(data, "big") ^ int.from_bytes(ks, "big")).to_bytes(n, "big")


# Real indexes are a few MB even for 100k files. Anything bigger is a wrong
# offset (a header we misread) and would otherwise be read and XOR-ed in full.
MAX_INDEX_BYTES = 64 * 1024 * 1024
_COPY_CHUNK = 1024 * 1024
ALT1_KEY_MASK = 0xDABE8DF0


@dataclass
class ExtractResult:
    """What one archive extraction did."""
    extracted: int = 0
    skipped_existing: int = 0
    errors: int = 0


def _decode_name(name) -> str:
    if isinstance(name, bytes):
        try:
            return name.decode("utf-8")
        except UnicodeDecodeError:
            return name.decode("latin-1")
    return name


class RPAParser:
    """Native RPA archive parser: RPA-2.0, RPA-3.0 and the 3-field variants, ALT-1.0."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.last_result = ExtractResult()

    def extract_archive(self, rpa_path: Path, output_dir: Path, overwrite: bool = False) -> bool:
        """
        Extract all files from an RPA archive.

        Args:
            rpa_path: Path to the .rpa file
            output_dir: Directory to extract files to (archive names are relative to it)
            overwrite: Replace files that already exist. Off by default because
                Ren'Py uses the loose file over the one in an archive.

        Returns:
            bool: True when every entry was extracted or already present (an empty
            archive counts); details are in ``last_result``.
        """
        self.last_result = ExtractResult()
        if not rpa_path.exists():
            self.logger.error(f"RPA file not found: {rpa_path}")
            return False

        try:
            with open(rpa_path, 'rb') as f:
                header = f.readline(256)
                return self._extract_from_header(f, header, output_dir, overwrite)

        except Exception as e:
            self.logger.error(f"Error extracting {rpa_path}: {e}")
            import traceback
            self.logger.debug(traceback.format_exc())
            return False

    def _extract_from_header(self, f: BinaryIO, header: bytes, output_dir: Path,
                             overwrite: bool = False) -> bool:
        """Parse header and delegate to the appropriate extraction method."""
        parts = header.decode('utf-8', errors='replace').strip().split()

        # ALT-1.0: "ALT-1.0 <KEY ^ 0xDABE8DF0> <OFFSET>" (key and offset swapped vs RPA-3.0)
        if len(parts) >= 3 and parts[0] == "ALT-1.0":
            try:
                key = int(parts[1], 16) ^ ALT1_KEY_MASK
                offset = int(parts[2], 16)
                return self._extract_rpa3_parsed(f, offset, key, output_dir, overwrite)
            except ValueError:
                pass

        # 3-part header: <MAGIC> <OFFSET_HEX> <KEY_HEX>
        # Matches RPA-3.0, RPA-4.0, HHH-1.0 and any custom 3-parameter RPA archive
        if len(parts) >= 3:
            try:
                offset = int(parts[1], 16)
                key = int(parts[2], 16)
                return self._extract_rpa3_parsed(f, offset, key, output_dir, overwrite)
            except ValueError:
                pass

        # 2-part header: <MAGIC> <OFFSET_HEX>
        # Matches RPA-2.0 and 2-parameter RPA archives
        if len(parts) >= 2:
            try:
                offset = int(parts[1], 16)
                return self._extract_rpa2_parsed(f, offset, output_dir, overwrite)
            except ValueError:
                pass

        self.logger.error(f"Unknown RPA format: {header[:20]}")
        return False

    def _read_index_bytes(self, f: BinaryIO, offset: int) -> bytes:
        """Read the raw index, refusing offsets that cannot hold a real one."""
        f.seek(0, os.SEEK_END)
        size = f.tell()
        if offset < 0 or offset >= size:
            raise ValueError(f"Index offset {offset:#x} is outside the archive")
        if size - offset > MAX_INDEX_BYTES:
            raise ValueError(f"Index larger than {MAX_INDEX_BYTES // (1024 * 1024)} MB: not an RPA index")
        f.seek(offset)
        return f.read()

    def _read_index_rpa3(self, f: BinaryIO, offset: int, key: int) -> Optional[Dict]:
        """
        Read index with multi-stage deobfuscation and decompression:
        1. Standard zlib decompressed pickle
        2. SHA-256 keystream XOR deobfuscated + zlib decompressed pickle (HHH-1.0, etc.)
        3. SHA-256 keystream XOR deobfuscated raw pickle
        4. Raw uncompressed pickle fallback
        """
        index_data = self._read_index_bytes(f, offset)

        # Stage 1: Standard zlib decompression
        try:
            return _safe_loads_rpa_index(zlib.decompress(index_data))
        except Exception:
            pass

        # Stage 2: Keystream XOR + zlib (HHH-1.0 and custom obfuscated archives)
        try:
            xored = _archive_index_xor(index_data, key)
            return _safe_loads_rpa_index(zlib.decompress(xored))
        except Exception:
            pass

        # Stage 3: Keystream XOR raw pickle
        try:
            xored = _archive_index_xor(index_data, key)
            return _safe_loads_rpa_index(xored)
        except Exception:
            pass

        # Stage 4: Raw uncompressed pickle fallback
        try:
            return _safe_loads_rpa_index(index_data)
        except Exception:
            pass

        return None

    def _extract_rpa3_parsed(self, f: BinaryIO, offset: int, key: int, output_dir: Path,
                             overwrite: bool = False) -> bool:
        """Extract RPA-3.0 or custom 3-part archive using parsed offset and key."""
        try:
            index = self._read_index_rpa3(f, offset, key)
            if index is None:
                self.logger.error(f"Failed to decompress or parse RPA index at offset {offset:#x}")
                return False
            return self._extract_files(f, index, output_dir, key, data_end=offset, overwrite=overwrite)
        except Exception as e:
            self.logger.error(f"RPA-3.0 extraction error: {e}")
            return False

    def _extract_rpa2_parsed(self, f: BinaryIO, offset: int, output_dir: Path,
                             overwrite: bool = False) -> bool:
        """Extract RPA-2.0 or custom 2-part archive using parsed offset."""
        try:
            index_data = self._read_index_bytes(f, offset)
            try:
                index = _safe_loads_rpa_index(zlib.decompress(index_data))
            except Exception:
                index = _safe_loads_rpa_index(index_data)
            return self._extract_files(f, index, output_dir, key=0, data_end=offset, overwrite=overwrite)
        except Exception as e:
            self.logger.error(f"RPA-2.0 extraction error: {e}")
            return False

    def _extract_files(self, f: BinaryIO, index: Dict, output_dir: Path, key: int = 0, *,
                       data_end: int, overwrite: bool = False) -> bool:
        """Extract files from index to output directory."""
        output_dir.mkdir(parents=True, exist_ok=True)
        output_dir_resolved = output_dir.resolve()
        result = ExtractResult()
        self.last_result = result

        for filename, data_list in index.items():
            try:
                filename = _decode_name(filename)

                # Get file info - format: [(offset, length, prefix), ...]
                if len(data_list) != 1:
                    raise ValueError("Expected one data record per file")

                file_data = data_list[0]

                if len(file_data) >= 2:
                    offset = file_data[0] ^ key
                    length = file_data[1] ^ key
                    prefix = file_data[2] if len(file_data) > 2 else b''
                else:
                    raise ValueError("Incomplete file record")

                # Handle prefix (may be bytes or string)
                if isinstance(prefix, str):
                    prefix = prefix.encode('latin-1')

                # Prevent path traversal (Zip Slip vulnerability)
                clean_filename = Path(filename.replace('\\', '/')).as_posix().lstrip('/')
                out_path = (output_dir / clean_filename).resolve()
                if not out_path.is_relative_to(output_dir_resolved):
                    self.logger.warning(f"Skipping dangerous path traversal file in RPA: {filename}")
                    result.errors += 1
                    continue

                # Ren'Py reads the loose file before the archive: keep it.
                if not overwrite and out_path.is_file():
                    result.skipped_existing += 1
                    continue

                out_path.parent.mkdir(parents=True, exist_ok=True)

                read_len = length - len(prefix)
                if read_len < 0:
                    self.logger.warning(f"Skipping malformed RPA entry (prefix longer than length): {filename}")
                    result.errors += 1
                    continue
                if offset < 0 or offset + read_len > data_end:
                    raise ValueError("File data extends past the archive body")

                temporary = tempfile.NamedTemporaryFile(dir=out_path.parent, suffix=".tmp", delete=False)
                temp_path = Path(temporary.name)
                try:
                    with temporary:
                        temporary.write(prefix)
                        f.seek(offset)
                        remaining = read_len
                        while remaining > 0:
                            chunk = f.read(min(_COPY_CHUNK, remaining))
                            if not chunk:
                                raise OSError("Unexpected end of archive")
                            temporary.write(chunk)
                            remaining -= len(chunk)
                    os.replace(temp_path, out_path)
                finally:
                    temp_path.unlink(missing_ok=True)

                result.extracted += 1

            except Exception as e:
                self.logger.warning(f"Failed to extract {filename}: {e}")
                result.errors += 1

        self.logger.info(
            f"Extracted {result.extracted} files, {result.skipped_existing} already present, "
            f"{result.errors} errors"
        )
        return result.errors == 0


# Convenience function
def extract_rpa(rpa_path: Path, output_dir: Path, overwrite: bool = False) -> bool:
    """Extract an RPA archive using native parser."""
    parser = RPAParser()
    return parser.extract_archive(rpa_path, output_dir, overwrite=overwrite)
