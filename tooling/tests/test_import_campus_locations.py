"""Tests for adding campuses from the verified state research."""

from __future__ import annotations

import json
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from import_campus_locations import (  # noqa: E402
    DEFAULT_DATABASE, DEFAULT_SOURCE, add_campuses, address_page, official_district)


class CampusLocationsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        source = sqlite3.connect(DEFAULT_DATABASE)
        source.backup(self.db)
        source.close()
        self.payload = json.loads(DEFAULT_SOURCE.read_text(encoding="utf-8"))

    def test_the_shipped_database_has_every_verified_campus_with_a_link(self) -> None:
        self.assertEqual(add_campuses(self.db, self.payload), [])
        for record in self.payload["institutions"]:
            rows = self.db.execute(
                "SELECT d.name, i.district, c.source_url FROM institutes i JOIN campuses c ON c.institute_id = i.id "
                "JOIN places p ON p.id = c.place_id JOIN districts d ON d.lgd_code = p.district_lgd "
                "WHERE i.source_id = ?", (record["id"],)).fetchall()
            self.assertTrue(any(name == district and str(url).startswith("http") for name, district, url in rows),
                            record["id"])

    def test_adds_a_missing_campus_once_and_corrects_the_district(self) -> None:
        self.db.execute("DELETE FROM campuses WHERE institute_id = 1055")
        self.db.execute("UPDATE institutes SET district = 'West Delhi' WHERE id = 1055")
        self.assertEqual([row[:3] for row in add_campuses(self.db, self.payload)], [(1055, "New Delhi", "West")])
        self.assertEqual(self.db.execute("SELECT district FROM institutes WHERE id = 1055").fetchone()[0], "West")
        self.assertEqual(add_campuses(self.db, self.payload), [])

    def test_an_unknown_district_stops_the_run(self) -> None:
        self.db.execute("DELETE FROM campuses WHERE institute_id = 1055")
        for record in self.payload["institutions"]:
            record["district"] = "Nowhere"
        with self.assertRaisesRegex(ValueError, "not an official district"):
            add_campuses(self.db, self.payload)

    def test_names_and_address_pages(self) -> None:
        self.assertEqual([official_district(n) for n in ("South West Delhi", "New Delhi", "Mumbai City", "Pune")],
                         ["South West", "New Delhi", "Mumbai", "Pune"])
        home = {"type": "homepage", "url": "https://a.example/", "supports": ["identity"]}
        feed = {"type": "list", "url": "https://ugc.example/Getuniversity_details?x", "supports": ["address"]}
        about = {"type": "about", "url": "https://a.example/about", "supports": ["Campus address"]}
        contact = {"type": "official_contact_page", "url": "https://a.example/contact", "supports": ["phone"]}
        pick = lambda *s: address_page({"official_website": "https://a.example/", "verification_sources": list(s)})["url"]  # noqa: E731
        self.assertEqual(pick(home, feed, about, contact), contact["url"])
        self.assertEqual(pick(home, feed, about), about["url"])
        self.assertEqual(pick(home, feed), "https://a.example/")


if __name__ == "__main__":
    unittest.main()
