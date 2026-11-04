import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "notebook"))

import build_notebook  # noqa: E402

FILES = {  # repository place -> real source, copied into a scratch checkout
    "tooling/eval_gemini_ablation.py": REPO_ROOT / "tooling/eval_gemini_ablation.py",
    "research/eval/heldout/questions.json": REPO_ROOT / "research/eval/heldout/questions.json",
    "research/eval/heldout/results/contexts_heldout_2026-11-03.json":
        REPO_ROOT / "research/eval/heldout/results/contexts_heldout_2026-11-03.json",
}


class NotebookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = build_notebook.build(Path(self.tmp.name) / "out")
        self.notebook = json.loads(self.path.read_text(encoding="utf-8"))
        self.code = ["".join(c["source"]) for c in self.notebook["cells"] if c["cell_type"] == "code"]
        self.repo = Path(self.tmp.name) / "repo"
        for place, source in FILES.items():
            (self.repo / place).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / place).write_bytes(source.read_bytes())

    def test_notebook_is_valid_compiles_and_is_vs_code_only(self) -> None:
        self.assertEqual(self.notebook["nbformat"], 4)
        for source in self.code:
            compile(source, "<cell>", "exec")
        text = self.path.read_text(encoding="utf-8").lower()
        self.assertNotIn("colab", text)
        self.assertNotIn("aiza", text)

    def run_cells(self, make_client, limit: str = "None") -> tuple[dict, str]:
        namespace: dict = {}
        out = io.StringIO()
        previous = os.getcwd()
        os.chdir(self.repo)
        importlib.invalidate_caches()
        try:
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}), contextlib.redirect_stdout(out):
                exec(compile(self.code[0].replace("LIMIT = None", f"LIMIT = {limit}"), "<cell1>", "exec"), namespace)
                namespace["ab"].GeminiClient = make_client
                with mock.patch.object(namespace["ab"].time, "sleep"):
                    for source in self.code[1:]:
                        exec(compile(source, "<cell>", "exec"), namespace)
        finally:
            os.chdir(previous)
            sys.path[:] = [p for p in sys.path if not p.endswith("repo/tooling")]
            sys.modules.pop("eval_gemini_ablation", None)
        return namespace, out.getvalue()

    def test_cells_run_end_to_end_and_save_every_answer(self) -> None:
        class Client:
            def __init__(self, key, model):
                assert key == "fake-key"

            def generate(self, system, prompt):
                return {"text": "an answer", "finish_reason": "STOP"}

        namespace, printed = self.run_cells(Client)
        rows = [json.loads(line) for line in namespace["OUT"].read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), len(namespace["questions"]) * 2)
        self.assertEqual({r["arm"] for r in rows}, {"ungrounded", "grounded"})
        self.assertEqual(namespace["OUT_DIR"].resolve(),
                         (self.repo / "research/eval/heldout/gemini").resolve())
        self.assertTrue(json.loads((namespace["OUT_DIR"] / "run_meta.json").read_text())["complete"])
        self.assertIn("Complete.", printed)
        self.assertNotIn("fake-key", printed)

    def test_limit_runs_a_two_request_trial(self) -> None:
        class Client:
            calls = 0

            def __init__(self, key, model):
                pass

            def generate(self, system, prompt):
                Client.calls += 1
                return {"text": "an answer", "finish_reason": "STOP"}

        namespace, _ = self.run_cells(Client, limit="1")
        self.assertEqual(len(namespace["OUT"].read_text(encoding="utf-8").splitlines()), 2)
        self.assertEqual(Client.calls, 3)  # one preflight and two answers

    def test_a_quota_error_stops_cleanly_and_keeps_the_saved_answers(self) -> None:
        class Client:
            calls = 0

            def __init__(self, key, model):
                pass

            def generate(self, system, prompt):
                Client.calls += 1
                if Client.calls > 21:  # one preflight and 20 answers, like the free tier
                    raise RuntimeError("Gemini request failed with HTTP 429")
                return {"text": "an answer", "finish_reason": "STOP"}

        namespace, printed = self.run_cells(Client)
        self.assertEqual(len(namespace["OUT"].read_text(encoding="utf-8").splitlines()), 20)
        self.assertIn("Stopped", printed)
        self.assertIn("Not complete yet", printed)


if __name__ == "__main__":
    unittest.main()
