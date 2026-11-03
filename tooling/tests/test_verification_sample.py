import csv
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tooling import verification_sample as vs  # noqa: E402

DATABASE = REPO_ROOT / "assets/data/career_path.db"


class WilsonTests(unittest.TestCase):
    def test_interval_brackets_the_proportion(self):
        low, high = vs.wilson(90, 100)
        self.assertLess(low, 0.9)
        self.assertGreater(high, 0.9)
        self.assertGreater(low, 0.8)

    def test_edges_stay_inside_zero_and_one(self):
        self.assertEqual(vs.wilson(0, 0), (0.0, 0.0))
        low, high = vs.wilson(10, 10)
        self.assertLessEqual(high, 1.0)
        self.assertGreater(low, 0.6)


class ScoreTests(unittest.TestCase):
    def _sheet(self, directory, rows):
        path = Path(directory) / "links.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["node_id", "stratum", "v_relevant"])
            writer.writeheader()
            writer.writerows(rows)
        return path

    def test_scores_checked_rows_and_counts_cannot_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._sheet(tmp, [
                {"node_id": 1, "stratum": "all_links", "v_relevant": "correct"},
                {"node_id": 2, "stratum": "all_links", "v_relevant": "Correct"},
                {"node_id": 3, "stratum": "all_links", "v_relevant": "incorrect"},
                {"node_id": 4, "stratum": "all_links", "v_relevant": "cannot_check"},
                {"node_id": 5, "stratum": "all_links", "v_relevant": ""},
            ])
            text = "\n".join(vs.score_sheet(path, ("v_relevant",)))
        self.assertIn("precision 0.667", text)
        self.assertIn("from 3 checked", text)
        self.assertIn("1 cannot_check", text)

    def test_blank_sheet_reports_not_filled_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._sheet(tmp, [{"node_id": 1, "stratum": "all_links", "v_relevant": ""}])
            self.assertIn("not filled in yet", vs.score_sheet(path, ("v_relevant",))[0])

    def test_unknown_verdict_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._sheet(tmp, [{"node_id": 9, "stratum": "all_links", "v_relevant": "yes"}])
            with self.assertRaises(ValueError):
                vs.score_sheet(path, ("v_relevant",))


@unittest.skipUnless(DATABASE.exists(), "bundled database not present")
class SampleTests(unittest.TestCase):
    def test_sample_is_reproducible_blank_and_leaves_the_database_alone(self):
        before = DATABASE.stat().st_mtime_ns
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            vs.sample(DATABASE, Path(first), 20)
            vs.sample(DATABASE, Path(second), 20)
            for name, columns in vs.SHEETS.items():
                one = (Path(first) / f"{name}.csv").read_text(encoding="utf-8")
                two = (Path(second) / f"{name}.csv").read_text(encoding="utf-8")
                self.assertEqual(one, two, name)
                with (Path(first) / f"{name}.csv").open(newline="", encoding="utf-8") as handle:
                    rows = list(csv.DictReader(handle))
                self.assertEqual(len(rows), 20)
                for row in rows:
                    for column in columns:
                        self.assertEqual(row[column], "")
        self.assertEqual(DATABASE.stat().st_mtime_ns, before)

    def test_institute_sample_covers_both_strata(self):
        with tempfile.TemporaryDirectory() as tmp:
            vs.sample(DATABASE, Path(tmp), 20)
            with (Path(tmp) / "institutes.csv").open(newline="", encoding="utf-8") as handle:
                strata = {row["stratum"] for row in csv.DictReader(handle)}
        self.assertEqual(strata, {"agent_researched", "legacy"})


if __name__ == "__main__":
    unittest.main()
