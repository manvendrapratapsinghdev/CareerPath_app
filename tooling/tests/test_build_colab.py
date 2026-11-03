import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "colab"))

import build_colab  # noqa: E402


def fake_colab(zip_bytes: bytes, downloads: list[str]) -> dict[str, types.ModuleType]:
    """Stand-ins for google.colab: upload returns the zip, userdata has a key, Drive is not available."""
    google, colab = types.ModuleType("google"), types.ModuleType("google.colab")
    files = types.SimpleNamespace(upload=lambda: {"ablation_inputs.zip": zip_bytes},
                                  download=downloads.append)
    userdata = types.SimpleNamespace(get=lambda name: "fake-key")

    def no_drive(*args, **kwargs):
        raise RuntimeError("no drive in tests")

    colab.files, colab.userdata, colab.drive = files, userdata, types.SimpleNamespace(mount=no_drive)
    google.colab = colab
    return {"google": google, "google.colab": colab}


class NotebookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.nb_path, self.zip_path = build_colab.build(Path(self.tmp.name) / "out")
        self.notebook = json.loads(self.nb_path.read_text(encoding="utf-8"))
        self.code = ["".join(c["source"]) for c in self.notebook["cells"] if c["cell_type"] == "code"]

    def test_notebook_is_valid_and_every_code_cell_compiles(self) -> None:
        self.assertEqual(self.notebook["nbformat"], 4)
        for source in self.code:
            compile(source, "<cell>", "exec")

    def test_zip_holds_the_questions_the_records_and_the_script(self) -> None:
        with zipfile.ZipFile(self.zip_path) as archive:
            self.assertEqual(sorted(archive.namelist()),
                             ["contexts.json", "eval_gemini_ablation.py", "questions.json"])
            questions = json.loads(archive.read("questions.json"))["questions"]
            contexts = json.loads(archive.read("contexts.json"))
        grounded = [q for q in questions if q["category"] != "guardrail"]
        self.assertTrue(all(q["id"] in contexts for q in grounded))

    def test_the_key_is_never_written_into_the_notebook(self) -> None:
        text = self.nb_path.read_text(encoding="utf-8")
        self.assertNotIn("AIza", text)
        self.assertIn("userdata.get", text)

    def fake_repo(self) -> Path:
        """A minimal checkout (the three input files in their repository places) for VS Code mode."""
        repo = Path(self.tmp.name) / "repo"
        for place, source in {
            "tooling/eval_gemini_ablation.py": build_colab.INPUTS["eval_gemini_ablation.py"],
            "research/eval/heldout/questions.json": build_colab.INPUTS["questions.json"],
            "research/eval/heldout/results/contexts_heldout_2026-11-03.json": build_colab.INPUTS["contexts.json"],
        }.items():
            (repo / place).parent.mkdir(parents=True, exist_ok=True)
            (repo / place).write_bytes(source.read_bytes())
        return repo

    def run_cells(self, make_client, colab: bool = True) -> tuple[dict, list[str], str]:
        downloads: list[str] = []
        namespace: dict = {}
        out = io.StringIO()
        previous = os.getcwd()
        if colab:
            stubs, workdir = fake_colab(self.zip_path.read_bytes(), downloads), Path(self.tmp.name)
        else:  # like a Mac: importing google.colab fails, the key is in the environment
            stubs, workdir = {"google.colab": None}, self.fake_repo()
        os.chdir(workdir)
        sys.path_importer_cache.pop("inputs", None)  # a relative path entry is cached across tests
        importlib.invalidate_caches()
        try:
            with mock.patch.dict(sys.modules, stubs), \
                    mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}), \
                    contextlib.redirect_stdout(out):
                exec(compile(self.code[0], "<cell1>", "exec"), namespace)
                namespace["ab"].GeminiClient = make_client
                with mock.patch.object(namespace["ab"].time, "sleep"):
                    for source in self.code[1:]:
                        exec(compile(source, "<cell>", "exec"), namespace)
        finally:
            os.chdir(previous)
            sys.path[:] = [p for p in sys.path if p != "inputs" and not p.endswith("repo/tooling")]
            sys.modules.pop("eval_gemini_ablation", None)
        for name in ("OUT", "OUT_DIR"):  # relative to the temp dir the cells ran in
            namespace[name] = Path(self.tmp.name) / namespace[name]
        return namespace, downloads, out.getvalue()

    def test_cells_run_end_to_end_and_save_every_answer(self) -> None:
        class Client:
            def __init__(self, key, model):
                self.key = key

            def generate(self, system, prompt):
                return {"text": "an answer", "finish_reason": "STOP"}

        namespace, downloads, printed = self.run_cells(Client)
        rows = [json.loads(line) for line in namespace["OUT"].read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), len(namespace["questions"]) * 2)
        self.assertEqual({r["arm"] for r in rows}, {"ungrounded", "grounded"})
        self.assertEqual(len(downloads), 2)
        self.assertTrue(json.loads((namespace["OUT_DIR"] / "run_meta.json").read_text())["complete"])
        self.assertNotIn("fake-key", printed)

    def test_cells_also_run_outside_colab_and_save_into_the_repository(self) -> None:
        class Client:
            def __init__(self, key, model):
                assert key == "fake-key"

            def generate(self, system, prompt):
                return {"text": "an answer", "finish_reason": "STOP"}

        namespace, downloads, printed = self.run_cells(Client, colab=False)
        self.assertFalse(namespace["IN_COLAB"])
        self.assertEqual(namespace["OUT_DIR"].resolve(),
                         (Path(self.tmp.name) / "repo/research/eval/heldout/gemini").resolve())
        rows = namespace["OUT"].read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), len(namespace["questions"]) * 2)
        self.assertEqual(downloads, [])
        self.assertIn("Complete.", printed)
        self.assertNotIn("fake-key", printed)

    def test_a_quota_error_stops_cleanly_and_keeps_the_saved_answers(self) -> None:
        class Client:
            calls = 0

            def __init__(self, key, model):
                pass

            def generate(self, system, prompt):
                Client.calls += 1
                if Client.calls > 21:  # 1 preflight + 20 answers, like the free tier
                    raise RuntimeError("Gemini request failed with HTTP 429")
                return {"text": "an answer", "finish_reason": "STOP"}

        namespace, downloads, printed = self.run_cells(Client)
        rows = namespace["OUT"].read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 20)
        self.assertIn("Stopped", printed)
        self.assertEqual(downloads, [])
        self.assertIn("Not complete yet", printed)


if __name__ == "__main__":
    unittest.main()
