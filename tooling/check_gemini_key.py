#!/usr/bin/env python3
"""Check that a Gemini API key works, without ever printing it.

The key is read from the GEMINI_API_KEY environment variable, or from a file given with
--key-file (keep that file outside the repository, readable only by you). It lists the models
the key can call and sends one tiny request. Only HTTP status codes and model names are printed.

  export GEMINI_API_KEY="..."            # or: --key-file ~/.careerpath_gemini_key
  python3 tooling/check_gemini_key.py [--model gemini-3.6-flash]

Exit code 0 means the key worked for the tested model.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

BASE = "https://generativelanguage.googleapis.com/v1beta"
MEANING = {
    400: "the key was rejected or the request was malformed (wrong or revoked key?)",
    401: "the key was not accepted",
    403: "the key is valid but not allowed (API not enabled, or key restricted)",
    404: "that model is not available to this key (retired, or no access)",
    429: "quota exhausted or billing not set up",
}


def read_key(key_file: Path | None, environ: dict[str, str] | None = None) -> str | None:
    environ = os.environ if environ is None else environ
    key = environ.get("GEMINI_API_KEY", "").strip()
    if not key and key_file is not None and key_file.is_file():
        key = key_file.read_text(encoding="utf-8").strip()
    return key or None


def call(key: str, url: str, body: dict[str, Any] | None = None,
         opener: Callable[..., Any] = urllib.request.urlopen) -> tuple[int, dict[str, Any]]:
    """(HTTP status, parsed JSON or {}). The key travels only in a header."""
    request = urllib.request.Request(
        url, data=None if body is None else json.dumps(body).encode("utf-8"),
        headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    try:
        with opener(request, timeout=30) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read().decode("utf-8"))
        except (ValueError, OSError):
            return error.code, {}
    except urllib.error.URLError:
        return 0, {}


def flash_models(key: str, opener: Callable[..., Any] = urllib.request.urlopen
                 ) -> tuple[int, list[str]]:
    status, payload = call(key, f"{BASE}/models?pageSize=200", None, opener)
    names = [m["name"].removeprefix("models/") for m in payload.get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])
             and "flash" in m["name"]
             and not any(bad in m["name"] for bad in ("live", "tts", "image", "audio", "preview"))]
    return status, sorted(names)


def try_model(key: str, model: str, opener: Callable[..., Any] = urllib.request.urlopen
              ) -> tuple[int, str]:
    body = {"contents": [{"role": "user", "parts": [{"text": "Reply with the single word OK."}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 16}}
    status, payload = call(key, f"{BASE}/models/{model}:generateContent", body, opener)
    parts = ((payload.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
    return status, "".join(p.get("text", "") for p in parts).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--key-file", type=Path, default=None)
    parser.add_argument("--model", default=None, help="model to test (default: last stable flash model listed)")
    args = parser.parse_args(argv)

    key = read_key(args.key_file)
    if key is None:
        print("No key found. Set GEMINI_API_KEY or pass --key-file.", file=sys.stderr)
        return 2
    status, models = flash_models(key)
    if status != 200:
        print(f"Listing models failed: HTTP {status or 'no response'}: {MEANING.get(status, 'unexpected')}")
        return 1
    print(f"Key accepted. Stable flash models this key can call: {', '.join(models) or 'none found'}")
    model = args.model or (models[-1] if models else None)
    if model is None:
        print("No flash model to test; pass --model.")
        return 1
    status, text = try_model(key, model)
    if status != 200:
        print(f"Model {model}: HTTP {status or 'no response'}: {MEANING.get(status, 'unexpected')}")
        return 1
    print(f"Model {model}: OK (reply: {text!r}). Use --model {model} for the ablation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
