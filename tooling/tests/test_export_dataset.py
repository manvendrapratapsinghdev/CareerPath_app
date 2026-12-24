"""Tests for the dataset export."""

from __future__ import annotations

import csv
import json
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tooling"))

from export_dataset import allowed_confidences, export_dataset, sha256_file  # noqa: E402
from fees_ngos_schema import apply as apply_fees_ngos  # noqa: E402
from load_family_batch import DEFAULT_DATABASE  # noqa: E402


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class ExportDatasetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "career_path.db"
        shutil.copyfile(DEFAULT_DATABASE, self.db_path)
        self.out_dir = self.root / "dataset"

    def _seed_fees_and_ngos(self) -> None:
        db = sqlite3.connect(self.db_path)
        db.execute("PRAGMA foreign_keys = ON")
        apply_fees_ngos(db)
        course = db.execute("select id from institute_courses order by id limit 1").fetchone()[0]
        for year, amount, confidence in (("2025-26", 100000, "high"), ("2024-25", 90000, "low")):
            db.execute(
                "insert into course_fees (course_id, academic_year, fee_type, amount_inr, per, source_url,"
                " source_kind, verified_at, confidence) values (?, ?, 'tuition', ?, 'year',"
                " 'https://www.example.edu/fees', 'institute', '2026-11-02', ?)",
                (course, year, amount, confidence))
        for slug, confidence in (("good-ngo", "high"), ("shaky-ngo", "low")):
            db.execute(
                "insert into ngos (slug, name, kind, source_url, verified_at, confidence)"
                " values (?, ?, 'scholarship', 'https://ngodarpan.gov.in/', '2026-11-02', ?)",
                (slug, slug, confidence))
        for ngo_slug in ("good-ngo", "shaky-ngo"):
            db.execute(
                "insert into ngo_programmes (ngo_id, name, type, source_url, verified_at)"
                " select id, 'Programme of ' || slug, 'scholarship', 'https://example.org', '2026-11-02'"
                " from ngos where slug = ?", (ngo_slug,))
        db.commit()
        db.close()

    def test_exports_every_existing_table_and_skips_missing_ones(self) -> None:
        manifest = export_dataset(self.db_path, self.out_dir, "test")
        target = self.out_dir / "career_path_test"
        db = sqlite3.connect(self.db_path)
        institutes = db.execute("select count(*) from institutes").fetchone()[0]
        db.close()

        self.assertGreater(institutes, 0)
        self.assertEqual(manifest["tables"]["institutes"]["rows"], institutes)
        self.assertEqual(len(_read_csv(target / "institutes.csv")), institutes)
        self.assertEqual(len(json.loads((target / "institutes.json").read_text())), institutes)
        self.assertIn("course_fees", manifest["skipped_tables"])
        self.assertIn("ngos", manifest["skipped_tables"])
        self.assertTrue((target / "README.md").exists())

    def test_manifest_counts_and_hashes_match_the_files(self) -> None:
        self._seed_fees_and_ngos()
        manifest = export_dataset(self.db_path, self.out_dir, "test")
        target = self.out_dir / "career_path_test"
        on_disk = json.loads((target / "manifest.json").read_text())

        self.assertEqual(on_disk, manifest)
        for name, info in manifest["tables"].items():
            self.assertEqual(len(_read_csv(target / f"{name}.csv")), info["rows"], name)
            self.assertEqual(sha256_file(target / f"{name}.csv"), info["csv_sha256"], name)
        self.assertEqual(manifest["database_sha256"], sha256_file(self.db_path))

    def test_drops_and_counts_rows_below_the_confidence_floor(self) -> None:
        self._seed_fees_and_ngos()
        manifest = export_dataset(self.db_path, self.out_dir, "test", min_confidence="medium")
        target = self.out_dir / "career_path_test"

        fees = _read_csv(target / "course_fees.csv")
        self.assertEqual([row["academic_year"] for row in fees], ["2025-26"])
        self.assertEqual(manifest["tables"]["course_fees"]["excluded_below_min_confidence"], 1)

        self.assertEqual([row["slug"] for row in _read_csv(target / "ngos.csv")], ["good-ngo"])
        self.assertEqual([row["name"] for row in _read_csv(target / "ngo_programmes.csv")],
                         ["Programme of good-ngo"])
        self.assertEqual(manifest["tables"]["ngo_programmes"]["excluded_below_min_confidence"], 1)

        everything = export_dataset(self.db_path, self.out_dir, "all", min_confidence="low")
        self.assertEqual(everything["tables"]["course_fees"]["rows"], 2)

    def test_every_exported_fee_and_ngo_has_a_source_url(self) -> None:
        self._seed_fees_and_ngos()
        export_dataset(self.db_path, self.out_dir, "test", min_confidence="low")
        target = self.out_dir / "career_path_test"
        for name in ("course_fees", "ngos", "ngo_programmes"):
            for row in _read_csv(target / f"{name}.csv"):
                self.assertTrue(row["source_url"].startswith("http"), (name, row))

    def test_leaves_the_database_untouched_and_refuses_to_overwrite(self) -> None:
        before = sha256_file(self.db_path)
        export_dataset(self.db_path, self.out_dir, "test")
        self.assertEqual(sha256_file(self.db_path), before)

        with self.assertRaises(FileExistsError):
            export_dataset(self.db_path, self.out_dir, "test")
        export_dataset(self.db_path, self.out_dir, "test", force=True)

    def test_link_rows_of_excluded_programmes_are_not_exported(self) -> None:
        self._seed_fees_and_ngos()
        db = sqlite3.connect(self.db_path)
        node = db.execute("select id from career_nodes order by id limit 1").fetchone()[0]
        db.execute("insert into ngo_programme_career_nodes (programme_id, node_id)"
                   " select id, ? from ngo_programmes", (node,))
        db.commit()
        db.close()

        manifest = export_dataset(self.db_path, self.out_dir, "test", min_confidence="medium")
        target = self.out_dir / "career_path_test"
        programme_ids = {row["id"] for row in _read_csv(target / "ngo_programmes.csv")}
        links = _read_csv(target / "ngo_programme_career_nodes.csv")
        self.assertEqual(len(links), 1)
        self.assertEqual({row["programme_id"] for row in links}, programme_ids)
        self.assertEqual(manifest["tables"]["ngo_programme_career_nodes"]["excluded_below_min_confidence"], 1)

    def test_force_replaces_the_export_instead_of_overlaying_it(self) -> None:
        self._seed_fees_and_ngos()
        export_dataset(self.db_path, self.out_dir, "test")
        stale = self.out_dir / "career_path_test" / "stale_leftover.csv"
        stale.write_text("old\n")
        export_dataset(self.db_path, self.out_dir, "test", force=True)
        self.assertFalse(stale.exists())

    def test_refuses_to_export_ngo_text_with_contact_details(self) -> None:
        self._seed_fees_and_ngos()
        db = sqlite3.connect(self.db_path)
        db.execute("update ngos set description = 'Call 98765 43210 or mail info@ngo.example' where slug = 'good-ngo'")
        db.commit()
        db.close()

        with self.assertRaises(ValueError) as caught:
            export_dataset(self.db_path, self.out_dir, "test")
        self.assertIn("ngos.description#", str(caught.exception))
        self.assertNotIn("98765", str(caught.exception))
        self.assertFalse((self.out_dir / "career_path_test").exists())

    def test_allowed_confidences(self) -> None:
        self.assertEqual(allowed_confidences("high"), ["high"])
        self.assertEqual(set(allowed_confidences("medium")), {"medium", "high"})
        self.assertEqual(set(allowed_confidences("low")), {"low", "medium", "high"})


if __name__ == "__main__":
    unittest.main()
