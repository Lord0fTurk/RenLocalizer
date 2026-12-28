"""The AI libraries take seconds to import: they load when an AI service is used, not at start-up."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SCRIPT = """
import sys
import src.backend.app_backend, src.cli_main
print(sorted(set(sys.modules) & {"openai", "google.genai"}))
from src.translation.ai_translator import GeminiTranslator, OpenAITranslator
OpenAITranslator(api_key="sk-test")
GeminiTranslator(api_key="test-key")
print(sorted(set(sys.modules) & {"openai", "google.genai"}))
"""


def test_ai_libraries_load_only_when_an_ai_service_is_built(tmp_path):
    env = {**__import__("os").environ, "APPDATA": str(tmp_path), "XDG_DATA_HOME": str(tmp_path),
           "RENLOCALIZER_NO_KEYRING": "1"}
    done = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True,
                          timeout=120)
    assert done.returncode == 0, done.stderr[-2000:]
    assert done.stdout.splitlines()[-2:] == ["[]", "['google.genai', 'openai']"]
