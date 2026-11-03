import contextlib
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

import check_gemini_key as check  # noqa: E402

SECRET = "AIza-this-is-a-fake-test-key"


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def opener_returning(payload):
    def opener(request, timeout=0):
        assert request.get_header("X-goog-api-key") == SECRET
        assert SECRET not in request.full_url
        return FakeResponse(payload)
    return opener


def opener_failing(code):
    def opener(request, timeout=0):
        raise urllib.error.HTTPError(request.full_url, code, "x", {}, io.BytesIO(b"{}"))
    return opener


MODELS = {"models": [
    {"name": "models/gemini-3.6-flash", "supportedGenerationMethods": ["generateContent"]},
    {"name": "models/gemini-3.1-flash-live-preview", "supportedGenerationMethods": ["generateContent"]},
    {"name": "models/gemini-embedding-001", "supportedGenerationMethods": ["embedContent"]},
    {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]},
]}


class KeyCheckTests(unittest.TestCase):
    def test_key_comes_from_the_environment_before_the_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "key"
            path.write_text("from-file\n", encoding="utf-8")
            self.assertEqual(check.read_key(path, {"GEMINI_API_KEY": " from-env "}), "from-env")
            self.assertEqual(check.read_key(path, {}), "from-file")
            self.assertIsNone(check.read_key(Path(tmp) / "missing", {}))

    def test_lists_only_stable_flash_models_that_can_generate(self) -> None:
        status, names = check.flash_models(SECRET, opener_returning(MODELS))
        self.assertEqual((status, names), (200, ["gemini-3.6-flash", "gemini-3.8-flash"]))

    def test_try_model_returns_the_reply_text(self) -> None:
        reply = {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]}
        self.assertEqual(check.try_model(SECRET, "gemini-3.6-flash", opener_returning(reply)), (200, "OK"))

    def test_http_errors_become_status_codes(self) -> None:
        self.assertEqual(check.try_model(SECRET, "old-model", opener_failing(404))[0], 404)
        self.assertEqual(check.flash_models(SECRET, opener_failing(403)), (403, []))

    def test_main_never_prints_the_key(self) -> None:
        out = io.StringIO()
        with mock.patch.dict("os.environ", {"GEMINI_API_KEY": SECRET}), \
                mock.patch.object(check, "flash_models", return_value=(200, ["gemini-3.6-flash"])), \
                mock.patch.object(check, "try_model", return_value=(200, "OK")), \
                contextlib.redirect_stdout(out):
            self.assertEqual(check.main([]), 0)
        self.assertNotIn(SECRET, out.getvalue())
        self.assertIn("gemini-3.6-flash", out.getvalue())

        out = io.StringIO()
        with mock.patch.dict("os.environ", {"GEMINI_API_KEY": SECRET}), \
                mock.patch.object(check, "flash_models", return_value=(404, [])), \
                contextlib.redirect_stdout(out):
            self.assertEqual(check.main([]), 1)
        self.assertNotIn(SECRET, out.getvalue())
        self.assertIn("404", out.getvalue())


if __name__ == "__main__":
    unittest.main()
