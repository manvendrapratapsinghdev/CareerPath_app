#!/usr/bin/env python3
"""Read-only audit of the bundled career_path.db (integrity, coverage, quality).

The database is opened with SQLite's ``mode=ro`` and its SHA-256 is compared
before and after, so the shipped asset cannot change. The script proposes
nothing and fixes nothing: it writes a report for a human to act on.

Each finding has an id, severity (high / medium / low / info), a count and
sample rows. Fixes belong in the tooling/ scripts that build the DB (see
docs/context/VOICE_AGENT_CONTEXT.md §8.6), never in the asset by hand.

Usage:
  python3 tooling/audit_database.py [--database path] [--out-dir research/audit]
                                    [--doc docs/context/VOICE_AGENT_CONTEXT.md] [--lib lib]

Writes, in --out-dir:
  db_audit_<date>.md    summary, table reconciliation, findings with samples
  findings.csv          one row per offending record (capped per finding)
  column_profile.csv    NULL / empty rate for every column of every table
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import re
import sqlite3
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from domain_tiers import tier_rows

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_ROWS = 8        # rows shown per finding in the markdown report
CSV_ROW_CAP = 300      # rows written per finding to findings.csv
SEVERITY_ORDER = ["high", "medium", "low", "info"]
# A city that means "several places" or "online", not a location (Q8 lists these rows).
PLACEHOLDER_CITY = "(lower(city) in ('various','online','multiple','n/a','na','-') or lower(city) like 'various%')"

Rows = list[tuple[str, str]]


@dataclass
class Finding:
    id: str
    section: str
    severity: str
    title: str
    impact: str
    rows: Rows = field(default_factory=list)


# --------------------------------------------------------------------------- helpers

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalise(text: str) -> str:
    """Lowercase, strip accents and everything that is not a letter or digit."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", folded.lower())


def variant_key(text: str) -> str:
    """Same rule the app uses for messy enums: lower + collapse _ - space."""
    return re.sub(r"[_\-\s]+", " ", text.strip().lower())


def query(db: sqlite3.Connection, sql: str) -> Rows:
    return [(str(a), str(b)) for a, b in db.execute(sql).fetchall()]


def tables(db: sqlite3.Connection) -> list[str]:
    return [r[0] for r in db.execute(
        "select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name")]


def table_exists(db: sqlite3.Connection, name: str) -> bool:
    return name in set(tables(db))


def row_count(db: sqlite3.Connection, table: str) -> int:
    return db.execute(f"select count(*) from {table}").fetchone()[0]


# --------------------------------------------------------------------------- checks

def check_integrity(db: sqlite3.Connection) -> list[Finding]:
    result = [r[0] for r in db.execute("pragma integrity_check")]
    fk = db.execute("pragma foreign_key_check").fetchall()
    return [
        Finding("I1", "Integrity", "high", "PRAGMA integrity_check reports problems",
                "Corrupt pages can crash the app on open.",
                [] if result == ["ok"] else [("integrity_check", r) for r in result]),
        Finding("I2", "Integrity", "high", "Foreign-key violations",
                "Dangling links make joins silently drop rows.",
                [(f"{r[0]}#{r[1]}", f"-> {r[2]}") for r in fk]),
    ]


def duplicate_names(db: sqlite3.Connection, table: str, column: str, finding_id: str,
                    severity: str, strip_parens: bool = False) -> Finding:
    groups: dict[str, list[tuple[int, str]]] = defaultdict(list)
    # Rows already linked to a parent institute are deliberate department rows, not duplicates.
    linked = ("and id not in (select institute_id from institute_classification "
              "where parent_institute_id is not null)"
              if table == "institutes" and strip_parens else "")
    for row_id, name in db.execute(
            f"select id, {column} from {table} where {column} is not null {linked}"):
        text = re.sub(r"\s*\([^)]*\)", "", name) if strip_parens else name
        key = normalise(text)
        if key:
            groups[key].append((row_id, name))
    rows = [(f"{table}#" + ",".join(str(i) for i, _ in g), " | ".join(n for _, n in g))
            for g in groups.values() if len(g) > 1]
    kind = ("after removing '(Dept)' parts, excluding rows already linked to a parent"
            if strip_parens else "after case/punctuation folding")
    return Finding(finding_id, "Integrity", severity,
                   f"{table}.{column} near-duplicates {kind}",
                   "Duplicate or department rows not yet linked to a parent split links, rankings and "
                   "search hits across several rows.", rows)


def check_structure(db: sqlite3.Connection) -> list[Finding]:
    out = [
        duplicate_names(db, "institutes", "name", "I3", "medium"),
        duplicate_names(db, "institutes", "name", "I4", "info", strip_parens=True),
        duplicate_names(db, "books", "title", "I5", "low"),
        duplicate_names(db, "job_sectors", "name", "I6", "low"),
        Finding("I7", "Integrity", "medium", "career_nodes whose stream differs from their parent's",
                "A node shown under the wrong stream in Explore.",
                query(db, """select c.id, c.name || ' (stream ' || c.stream_id || ') under ' || p.name
                             || ' (stream ' || p.stream_id || ')'
                             from career_nodes c join career_nodes p on p.id = c.parent_id
                             where c.stream_id <> p.stream_id""")),
        Finding("I8", "Integrity", "medium", "URLs that are not http(s)",
                "Links that cannot open in the in-app web view.",
                query(db, """select 'institutes#' || id, 'website=' || website from institutes
                             where website is not null and website <> '' and website not like 'http%'
                             union all
                             select 'books#' || id, 'url=' || url from books
                             where url is not null and url <> '' and url not like 'http%'
                             union all
                             select 'institute_courses#' || id, 'official_course_url=' || official_course_url
                             from institute_courses where official_course_url not like 'http%'""")),
        Finding("I9", "Integrity", "low", "Ranking rows with no rank and no band, or a non-positive rank",
                "Ranking shows as blank or wrong in the ladder.",
                query(db, """select institute_id || '/' || year || '/' || category,
                             'rank=' || ifnull(rank,'NULL') || ' band=' || ifnull(rank_band,'NULL')
                             from institute_rankings
                             where (rank is null and rank_band is null) or rank <= 0""")),
        Finding("I10", "Integrity", "low", "Date columns not in ISO yyyy-mm-dd form",
                "Free-form dates cannot be sorted or compared.",
                query(db, """select 'institute_verifications#' || institute_id, 'verified_at=' || verified_at
                             from institute_verifications
                             where verified_at not glob '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*'
                             union all
                             select 'institute_classification#' || institute_id, 'verified_at=' || verified_at
                             from institute_classification
                             where verified_at is not null
                               and verified_at not glob '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*'""")),
    ]
    if table_exists(db, "nirf_2025_institute_matches"):
        out.append(Finding("I11", "Integrity", "medium", "NIRF source matches with weak scores (< 0.9)",
                           "A weak name/city match may have attached another college's rank.",
                           query(db, """select m.institute_id || '<-' || s.id,
                                        i.name || ' ~ ' || s.name || ' (score ' || round(m.match_score,2)
                                        || ', ' || m.match_method || ')'
                                        from nirf_2025_institute_matches m
                                        join nirf_2025_source_records s on s.id = m.source_record_id
                                        join institutes i on i.id = m.institute_id
                                        where m.match_score < 0.9 order by m.match_score""")))
    return out


def check_coverage(db: sqlite3.Connection) -> list[Finding]:
    leaf = ("(select id from career_nodes where id not in "
            "(select parent_id from career_nodes where parent_id is not null))")
    out = []
    for fid, junction, label in [("C1", "node_books", "books"),
                                 ("C2", "node_institutes", "institutes"),
                                 ("C3", "node_job_sectors", "job sectors")]:
        out.append(Finding(fid, "Coverage", "medium", f"Leaf career nodes with no {label}",
                           f"The leaf screen shows an empty {label} tab.",
                           query(db, f"""select n.id, n.name from career_nodes n
                                         where n.id in {leaf}
                                           and n.id not in (select node_id from {junction}) order by n.id""")))
    nirf_unmatched: Rows = []
    if table_exists(db, "nirf_2025_source_records"):
        nirf_unmatched = query(db, """select id, category || ': ' || name || ' (' || ifnull(city,'?') || ')'
                                      from nirf_2025_source_records
                                      where id not in (select source_record_id from nirf_2025_institute_matches)
                                      order by id""")
    out += [
        Finding("C4", "Coverage", "low", "Institutes not linked to any career node",
                "Reachable only by search, never by browsing a career path.",
                query(db, """select id, name from institutes
                             where id not in (select institute_id from node_institutes) order by id""")),
        Finding("C5", "Coverage", "info", "Institutes with no courses",
                "Course and level questions cannot be answered for them (only researched states have courses).",
                query(db, """select id, name || ' [' || ifnull(state,'?') || ']' from institutes
                             where id not in (select institute_id from institute_courses) order by id""")),
        Finding("C6", "Coverage", "info", "Institutes with no taxonomy classification",
                "Not on any ladder, and skipped by group/family/ownership filters.",
                query(db, """select id, name from institutes
                             where id not in (select institute_id from institute_classification) order by id""")),
        Finding("C7", "Coverage", "medium", "Institutes with a state but no campus/place record",
                "The district/place filter and place-scoped search cannot find them.",
                query(db, """select id, name || ' [' || state || ', ' || ifnull(city,'?') || ']' from institutes
                             where state is not null and state <> ''
                               and id not in (select institute_id from campuses) order by state, id""")),
        Finding("C8", "Coverage", "medium", "Institutes with no state (national family records excluded)",
                "Excluded from every state filter. A chain or online provider with a placeholder city "
                "('Various', 'Online') has no single state by design and is left out (Q8 lists it).",
                query(db, f"""select id, name || ' [city=' || ifnull(city,'NULL') || ']' from institutes i
                              where (state is null or state = '')
                                and not ifnull({PLACEHOLDER_CITY}, 0)
                                and not exists (select 1 from institute_classification c
                                                where c.institute_id = i.id and c.is_family_record = 1)
                              order by id""")),
        Finding("C9", "Coverage", "info", "States/UTs with no institute",
                "The state picker offers a place with nothing in it.",
                query(db, """select code, name from states
                             where lower(name) not in (select lower(state) from institutes where state is not null)
                             order by name""")),
        Finding("C10", "Coverage", "low", "Books and job sectors linked to no career node",
                "Unreachable content that still ships in the DB.",
                query(db, """select 'books#' || id, title from books where id not in (select book_id from node_books)
                             union all
                             select 'job_sectors#' || id, name from job_sectors
                             where id not in (select job_sector_id from node_job_sectors)""")),
        Finding("C11", "Coverage", "info", "Districts with no place rows",
                "Expected while places are seeded only where institutes have campuses; "
                "matters if the district picker lists them.",
                query(db, """select lgd_code, name from districts
                             where lgd_code not in (select district_lgd from places) order by lgd_code""")),
        Finding("C12", "Coverage", "info", "NIRF source records with no matched institute",
                "Ranked colleges the app does not list (or failed to match).", nirf_unmatched),
    ]
    return out


def check_quality(db: sqlite3.Connection) -> list[Finding]:
    out = [
        Finding("Q1", "Quality", "low", "Institutes with NULL institution_type",
                "Type-based filters and descriptions skip them.",
                query(db, "select id, name from institutes where institution_type is null order by id")),
        Finding("Q2", "Quality", "medium", "institutes.state not in the states table (after case folding)",
                "State filters match by name, so these never match.",
                query(db, """select id, name || ' [state=' || state || ']' from institutes
                             where state is not null and state <> ''
                               and lower(state) not in (select lower(name) from states) order by state, id""")),
        Finding("Q3", "Quality", "medium", "Campus place lies in a different state than institutes.state",
                "Two location truths for one college; filters disagree.",
                query(db, """select i.id, i.name || ' [institutes.state=' || i.state || ', campus state=' || s.name || ']'
                             from campuses c join institutes i on i.id = c.institute_id
                             join places p on p.id = c.place_id
                             join districts d on d.lgd_code = p.district_lgd
                             join states s on s.code = d.state_code
                             where i.state is not null and lower(i.state) <> lower(s.name)""")),
        Finding("Q4", "Quality", "low", "Campus district differs from institutes.district",
                "District filter and the district text on the card can disagree.",
                query(db, """select i.id, i.name || ' [institutes.district=' || i.district
                             || ', campus district=' || d.name || ']'
                             from campuses c join institutes i on i.id = c.institute_id
                             join places p on p.id = c.place_id
                             join districts d on d.lgd_code = p.district_lgd
                             where i.district is not null and lower(i.district) <> lower(d.name)""")),
    ]

    # Messy enum-like columns: several raw spellings that collapse to one value.
    enum_columns = [
        ("institute_courses", "level"), ("institute_courses", "mode"),
        ("institute_courses", "credential"), ("institute_courses", "verification_status"),
        ("course_career_nodes", "relation"), ("course_career_nodes", "mapping_status"),
        ("course_career_nodes", "confidence"),
        ("institutes", "institution_type"), ("institutes", "institution_type_confidence"),
        ("institute_categories", "category"), ("institute_rankings", "category"),
        ("institute_classification", "ownership"),
    ]
    variant_rows: Rows = []
    for table, column in enum_columns:
        groups: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for value, n in db.execute(
                f"select {column}, count(*) from {table} where {column} is not null group by {column}"):
            groups[variant_key(value)][value] += n
        for key, raw in groups.items():
            if len(raw) > 1:
                detail = ", ".join(f"'{v}' x{n}" for v, n in sorted(raw.items(), key=lambda kv: -kv[1]))
                variant_rows.append((f"{table}.{column}: {key}", detail))
    out.append(Finding("Q5", "Quality", "low", "Enum-like values spelled several ways",
                       "The app normalises level via CourseLevels; any new SQL or filter on level, mode or "
                       "relation must normalise too, or it misses rows.",
                       variant_rows))

    # Look-alike letters from other scripts inside Latin names, and stray whitespace.
    lookalike = re.compile(r"[Ͱ-ϿЀ-ӿ]")
    name_columns = [("institutes", "name"), ("institutes", "city"), ("books", "title"), ("books", "author"),
                    ("job_sectors", "name"), ("career_nodes", "name"), ("institute_courses", "name"),
                    ("institute_courses", "specialization")]
    script_rows: Rows = []
    space_rows: Rows = []
    for table, column in name_columns:
        for key, value in db.execute(f"select rowid, {column} from {table} where {column} is not null"):
            if lookalike.search(value) and re.search(r"[A-Za-z]", value):
                script_rows.append((f"{table}.{column}#{key}", value))
            if value != value.strip() or "  " in value:
                space_rows.append((f"{table}.{column}#{key}", repr(value)))
    out += [
        Finding("Q6", "Quality", "medium", "Cyrillic/Greek letters mixed into Latin text",
                "Look-alike characters defeat search and spell correction (e.g. Cyrillic 'у' in 'Therapу').",
                script_rows),
        Finding("Q7", "Quality", "low", "Leading/trailing or doubled whitespace in names",
                "Breaks exact matching and sorting.", space_rows),
        Finding("Q8", "Quality", "low", "Institute city is a placeholder ('Various', 'Online', 'Multiple')",
                "Cannot be placed on a map, campus or city filter.",
                query(db, f"""select id, name || ' [city=' || city || ']' from institutes
                              where {PLACEHOLDER_CITY} order by id""")),
    ]
    return out


def ancestors(parent: dict[int, int | None], node: int | None) -> list[int]:
    chain: list[int] = []
    seen: set[int] = set()
    while node is not None and node not in seen:
        seen.add(node)
        chain.append(node)
        node = parent.get(node)
    return chain


def check_taxonomy(db: sqlite3.Connection) -> list[Finding]:
    parent = {i: p for i, p in db.execute("select id, parent_id from career_nodes")}
    names = {i: n for i, n in db.execute("select id, name from career_nodes")}
    domain_of = {n: d for n, d in db.execute("select node_id, domain_slug from domain_nodes")}
    has_children = {p for p in parent.values() if p is not None}
    stored_tiers = set(db.execute("select institute_id, domain_slug, tier from institute_domain_tiers"))
    current_tiers = set(tier_rows(db)[0])
    no_domain: Rows = [
        (str(node), names[node]) for node in sorted(parent)
        if node not in has_children and not any(a in domain_of for a in ancestors(parent, node))
    ]
    group_codes = {r[0] for r in db.execute("select code from institution_groups")}
    family_slugs = {r[0] for r in db.execute("select slug from families")}
    bad_groups: Rows = [
        (f"{slug}/{tier}", code)
        for slug, tier, codes in db.execute("select domain_slug, tier, group_codes from domain_tiers")
        for code in (c.strip() for c in codes.split(",")) if code and code not in group_codes]
    bad_families: Rows = [
        (f"{slug}/{tier}", fam)
        for slug, tier, fams in db.execute(
            "select domain_slug, tier, family_slugs from domain_tiers where family_slugs is not null")
        for fam in (f.strip() for f in fams.split(",")) if fam and fam not in family_slugs]

    listed_top = "ic.listed = 1 and ic.is_family_record = 0 and ic.parent_institute_id is null"
    return [
        Finding("T1", "Taxonomy", "medium", "Leaf career nodes with no domain (own or ancestor's)",
                "The node has no career route or tier ladder.", no_domain),
        Finding("T2", "Taxonomy", "info", "Listed top-level classified institutes with no domain tier",
                "Classified but absent from every ladder (no career node link, or a domain without tiers).",
                query(db, f"""select i.id, i.name || ' [' || ic.group_code || ']' from institute_classification ic
                              join institutes i on i.id = ic.institute_id
                              where {listed_top}
                                and ic.institute_id not in (select institute_id from institute_domain_tiers)
                              order by i.id""")),
        Finding("T3", "Taxonomy", "high", "institute_domain_tiers rows for an unclassified institute",
                "The tier table is derived from classification; this means it is stale.",
                query(db, """select institute_id, domain_slug || ' tier ' || tier from institute_domain_tiers
                             where institute_id not in (select institute_id from institute_classification)""")),
        Finding("T4", "Taxonomy", "medium", "Families with more listed institutes than national_count",
                "The recorded national total is wrong or a duplicate row was loaded.",
                query(db, """select f.slug, f.name || ': listed ' || count(*) || ' > national ' || f.national_count
                             from families f join institute_classification ic on ic.family_slug = f.slug
                             where f.national_count is not null and ic.listed = 1
                               and ic.is_family_record = 0 and ic.parent_institute_id is null
                             group by f.slug having count(*) > f.national_count""")),
        Finding("T5", "Taxonomy", "medium", "Department/child rows whose parent is itself a child or is unclassified",
                "Rolls up to nothing on the ladder.",
                query(db, """select c.institute_id, ci.name || ' -> parent ' || ifnull(pi.name,'?')
                             from institute_classification c
                             join institutes ci on ci.id = c.institute_id
                             left join institutes pi on pi.id = c.parent_institute_id
                             left join institute_classification p on p.institute_id = c.parent_institute_id
                             where c.parent_institute_id is not null
                               and (p.institute_id is null or p.parent_institute_id is not null)""")),
        Finding("T13", "Taxonomy", "high", "institute_domain_tiers rows that a rebuild would change",
                "The college ladders miss or misplace these institutes. Fix: domain_tiers.assign_tiers.",
                [(str(i), f"{domain} tier {tier}: {'missing' if (i, domain, tier) in current_tiers else 'stale'}")
                 for i, domain, tier in sorted(stored_tiers ^ current_tiers)]),
        Finding("T6", "Taxonomy", "low", "domain_tiers referencing an unknown group code",
                "A tier that can never contain an institute.", bad_groups),
        Finding("T7", "Taxonomy", "low", "domain_tiers referencing an unknown family slug",
                "An apex tier that can never contain an institute.", bad_families),
        Finding("T8", "Taxonomy", "info", "Course links to a non-leaf (branch) career node",
                "Mostly by design (direct_discipline / nearest_parent link a course to its discipline); "
                "check that the leaf screen lists courses linked to a branch.",
                query(db, """select ccn.course_id || '->' || ccn.node_id,
                             c.name || ' -> ' || n.name || ' (' || ccn.relation || ')'
                             from course_career_nodes ccn
                             join institute_courses c on c.id = ccn.course_id
                             join career_nodes n on n.id = ccn.node_id
                             where ccn.node_id in (select parent_id from career_nodes where parent_id is not null)""")),
        Finding("T9", "Taxonomy", "medium", "Courses with no career-node mapping and no recorded reason",
                "Course never appears under a career path, and nobody wrote down why.",
                query(db, """select id, name || ' [institute ' || institute_id || ']' from institute_courses
                             where id not in (select course_id from course_career_nodes)
                               and trim(ifnull(mapping_gap, '')) = '' order by id""")),
        Finding("T12", "Taxonomy", "info", "Courses left unmapped on purpose (the reason is in mapping_gap)",
                "Never shown under a career path. Mapping them to a wrong node would be worse; each reason names "
                "the node the tree lacks, and adding it is a content decision.",
                query(db, """select id, name || ' | ' || mapping_gap from institute_courses
                             where id not in (select course_id from course_career_nodes)
                               and trim(ifnull(mapping_gap, '')) <> '' order by id""")),
        Finding("T10", "Taxonomy", "info", "Courses with no domain/category taxonomy mapping (v_unmapped_courses)",
                "Missing from the newer taxonomy views.",
                query(db, "select course_id, course_name || ' | gap=' || ifnull(mapping_gap,'') from v_unmapped_courses")),
        Finding("T11", "Taxonomy", "medium", "course_category_map entries missing from course_domain_category_map",
                "Two category tables for the same course point at different categories.",
                query(db, """select a.course_id, 'category_map=' || a.category_slug || ' vs domain_map=' ||
                             ifnull((select group_concat(category_slug) from course_domain_category_map
                                     where course_id = a.course_id), 'none')
                             from course_category_map a
                             where not exists (select 1 from course_domain_category_map b
                                               where b.course_id = a.course_id
                                                 and b.category_slug = a.category_slug)""")),
    ]


PERSONAL_CONTACT = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    # Indian mobile numbers, with or without +91 and a space/dash in the middle (98765 43210).
    "phone": re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)"),
    # STD landlines such as 011-26591234.
    "landline": re.compile(r"(?<!\d)0\d{2,4}[\s-]\d{6,8}(?!\d)"),
}
NGO_TEXT_COLUMNS = (
    ("ngos", ("name", "description", "website", "registration_id", "states")),
    ("ngo_programmes", ("name", "eligibility", "benefit", "application_url", "deadline_text", "states")),
)


def _is_amount_range(match: re.Match[str]) -> bool:
    """'60000-75000' or '70000 80000': two round 5-digit amounts, not a mobile number (98765 43210)."""
    digits = re.sub(r"\D", "", match.group())[-10:]
    return digits[:5].endswith("000") and digits[5:].endswith("000")


def personal_contact_kind(text: str) -> str | None:
    """Which kind of personal contact detail ('email', 'phone', 'landline') the text holds, if any."""
    for kind, pattern in PERSONAL_CONTACT.items():
        for match in pattern.finditer(text):
            if kind == "phone" and _is_amount_range(match):
                continue
            return kind
    return None


def redact(text: str) -> str:
    """Replace anything that looks like a contact detail, so reports never carry one."""
    for pattern in PERSONAL_CONTACT.values():
        text = pattern.sub("[redacted]", text)
    return text


def find_personal_contacts(db: sqlite3.Connection) -> Rows:
    """(table.column#id, kind) for NGO text that holds a contact detail. The value is never returned."""
    found: Rows = []
    for table, columns in NGO_TEXT_COLUMNS:
        for column in columns:
            for key, value in db.execute(f"select id, {column} from {table} where {column} is not null"):
                kind = personal_contact_kind(str(value))
                if kind:
                    found.append((f"{table}.{column}#{key}", kind))
    return found


def check_shipped_file(db: sqlite3.Connection) -> list[Finding]:
    """Research material that must stay in the full archive. Contact values are never returned."""
    contacts: Rows = []
    for table in tables(db):
        # NGO text is F2's job; review tables are reported whole by S1.
        if table.startswith(("state_institute_", "ngo")):
            continue
        for column in (row[1] for row in db.execute(f"pragma table_info({table})")):
            # Long numbers here are document ids, not telephones.
            if column.endswith(("url", "website")) or (table, column) == ("institute_courses", "source_id"):
                continue
            for key, value in db.execute(f"select rowid, {column} from {table} where typeof({column}) = 'text'"):
                kind = personal_contact_kind(value)
                if kind:
                    contacts.append((f"{table}.{column}#{key}", kind))
    return [
        Finding("S1", "Shipped file", "high", "Research review tables in the app's database",
                "They make every install about 19 MB larger and hold internal links.",
                [(t, f"{row_count(db, t)} rows") for t in tables(db) if t.startswith("state_institute_")]),
        Finding("S2", "Shipped file", "high", "Text that looks like a phone number or e-mail",
                "A person's contact details may be shown to students.", contacts),
    ]


MAX_PLAUSIBLE_TUITION = 5_000_000        # INR per year; above this is a parse error until proven otherwise
STALE_YEARS = 2                          # a fee this many academic years behind the newest is stale


def check_fees_ngos(db: sqlite3.Connection) -> list[Finding]:
    """Checks for the tables from tooling/fees_ngos_schema.py; empty until they exist."""
    required = ("course_fees", "institute_fees", "ngos", "ngo_programmes", "ngo_programme_career_nodes")
    if not all(table_exists(db, table) for table in required):
        return []
    not_http = "(%s is not null and %s <> '' and %s not like 'http://%%' and %s not like 'https://%%')"
    bad = lambda column: not_http % ((column,) * 4)  # noqa: E731
    # Personal contact details must never be stored (organisation-level public facts only).
    # Only the location and kind are reported: the value itself must not reach the report files.
    contact_rows = [(ref, f"{kind} number or address (value withheld)") for ref, kind in find_personal_contacts(db)]
    odd_years: Rows = []
    for table, key in (("course_fees", "id"), ("institute_fees", "id")):
        for row_id, year in db.execute(f"select {key}, academic_year from {table}"):
            start, end = year.split("-")
            if (int(start) + 1) % 100 != int(end):
                odd_years.append((f"{table}#{row_id}", f"academic_year {year} is not consecutive"))

    newest_year = db.execute("select max(substr(academic_year, 1, 4)) from course_fees").fetchone()[0]
    # "2+ years behind": 2025-26 is newest, so 2023-24 is stale (2024-25 is not).
    stale_before = f"{int(newest_year) - STALE_YEARS + 1}" if newest_year else "0"
    return [
        Finding("F1", "Fees & NGOs", "high", "Fees or NGO sources that are not http(s) URLs",
                "A number the app cannot trace to its source must not be shown.",
                query(db, f"""select 'course_fees#' || id, source_url from course_fees where {bad('source_url')}
                              union all
                              select 'institute_fees#' || id, source_url from institute_fees where {bad('source_url')}
                              union all
                              select 'ngos#' || id, source_url from ngos where {bad('source_url')}
                              union all
                              select 'ngos.website#' || id, website from ngos where {bad('website')}
                              union all
                              select 'ngo_programmes#' || id, source_url from ngo_programmes where {bad('source_url')}
                              union all
                              select 'ngo_programmes.application_url#' || id, application_url
                              from ngo_programmes where {bad('application_url')}""")),
        Finding("F2", "Fees & NGOs", "high", "Personal contact details (e-mail or mobile number) in NGO text",
                "Only organisation-level public facts may be stored; contact details are personal data.",
                contact_rows),
        Finding("F3", "Fees & NGOs", "medium", "Zero tuition for general/all-category seats",
                "Usually a parse failure; a genuinely free course needs a note.",
                query(db, """select f.id, c.name || ' [' || f.academic_year || '] ' || f.category
                             from course_fees f join institute_courses c on c.id = f.course_id
                             where f.fee_type = 'tuition' and f.amount_inr = 0
                               and f.category in ('all', 'general') and ifnull(f.notes, '') = ''""")),
        Finding("F4", "Fees & NGOs", "medium", f"Yearly tuition above INR {MAX_PLAUSIBLE_TUITION:,}",
                "Usually a programme total or a unit error recorded as a yearly fee.",
                query(db, f"""select f.id, c.name || ': ' || f.amount_inr || ' per year [' || f.academic_year || ']'
                              from course_fees f join institute_courses c on c.id = f.course_id
                              where f.fee_type = 'tuition' and f.per = 'year'
                                and f.amount_inr > {MAX_PLAUSIBLE_TUITION}""")),
        Finding("F5", "Fees & NGOs", "low", f"Courses whose newest fee is {STALE_YEARS}+ academic years old",
                "A stale fee misleads; the app should show the year or hide it.",
                query(db, f"""select course_id, 'newest fee ' || max(academic_year) from course_fees
                              group by course_id having substr(max(academic_year), 1, 4) < '{stale_before}'""")),
        Finding("F6", "Fees & NGOs", "medium", "NGOs with neither a registration id nor a website",
                "Cannot be verified as a real organisation.",
                query(db, """select id, name from ngos
                             where registration_id is null and (website is null or website = '')""")),
        Finding("F7", "Fees & NGOs", "low", "NGOs with no programmes",
                "A listing the student cannot act on.",
                query(db, """select id, name from ngos
                             where id not in (select ngo_id from ngo_programmes)""")),
        Finding("F8", "Fees & NGOs", "low", "Programmes linked to no career node",
                "Never shown under a career path.",
                query(db, """select id, name from ngo_programmes
                             where id not in (select programme_id from ngo_programme_career_nodes)""")),
        Finding("F10", "Fees & NGOs", "medium", "Academic years that are not consecutive (e.g. 2025-99)",
                "Breaks newest-year ordering, so the app could show the wrong year's fee.", odd_years),
        Finding("F9", "Fees & NGOs", "info", "Institutes with courses but no published course fee",
                "Fee coverage gap: the app shows 'fee not listed' for these.",
                query(db, """select i.id, i.name from institutes i
                             where i.id in (select institute_id from institute_courses)
                               and i.id not in (select c.institute_id from institute_courses c
                                                join course_fees f on f.course_id = c.id)
                             order by i.id""")),
    ]


def check_app_impact(db: sqlite3.Connection, lib: Path) -> list[Finding]:
    source = "\n".join(p.read_text(errors="ignore") for p in lib.rglob("*.dart")) if lib.is_dir() else ""
    unused = [t for t in tables(db) if not re.search(rf"\b{re.escape(t)}\b", source)]
    empty = [t for t in tables(db) if row_count(db, t) == 0]
    return [
        Finding("A1", "App impact", "info", "Tables never named in lib/ (shipped but not read directly by the app)",
                "The asset carries data the running app never queries (build-time tables, or work not yet wired). "
                "A table reached only through a view or join still shows here; a human decides.",
                [(t, f"{row_count(db, t)} rows") for t in unused]),
        Finding("A2", "App impact", "medium", "Empty tables",
                "Features reading them show nothing (e.g. NAAC grades come from institute_accreditations).",
                [(t, "0 rows") for t in empty]),
    ]


# --------------------------------------------------------------------------- profiling & reconciliation

def profile_columns(db: sqlite3.Connection) -> list[dict]:
    out = []
    for table in tables(db):
        total = row_count(db, table)
        for _, column, ctype, *_ in db.execute(f"pragma table_info({table})").fetchall():
            nulls = db.execute(f"select count(*) from {table} where {column} is null").fetchone()[0]
            textual = not ctype or "CHAR" in ctype.upper() or "TEXT" in ctype.upper()
            empty = (db.execute(f"select count(*) from {table} where {column} = ''").fetchone()[0]
                     if textual else 0)
            out.append({"table": table, "column": column, "type": ctype, "rows": total,
                        "nulls": nulls, "empty": empty,
                        "null_pct": round(100 * nulls / total, 1) if total else 0,
                        "empty_pct": round(100 * empty / total, 1) if total else 0})
    return out


def doc_counts(doc: Path) -> dict[str, int]:
    """Parse the 'Row counts verified …' paragraph of the context doc (§8)."""
    if not doc.exists():
        return {}
    text = doc.read_text()
    start = text.find("Row counts verified")
    end = text.find("### 8.1", start)
    if start < 0 or end < 0:
        return {}
    block = re.sub(r"\s+", " ", text[start:end].replace("·", " "))
    return {name: int(re.sub(r"\D", "", num))
            for name, num in re.findall(r"([a-z_]+) (\d{1,3}(?: \d{3})+|\d+)(?= |\.|$)", block)}


def reconcile(db: sqlite3.Connection, doc: Path) -> tuple[Rows, Rows]:
    documented = doc_counts(doc)
    doc_text = doc.read_text() if doc.exists() else ""
    drift: Rows = []
    undocumented: Rows = []
    for table in tables(db):
        actual = row_count(db, table)
        if table in documented and documented[table] != actual:
            drift.append((table, f"doc {documented[table]} vs actual {actual}"))
        if table not in documented and not re.search(rf"\b{re.escape(table)}\b", doc_text):
            undocumented.append((table, f"{actual} rows, not mentioned in the context doc"))
    return drift, undocumented


# --------------------------------------------------------------------------- report

def md_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join(lines)


def run_checks(db: sqlite3.Connection, lib: Path) -> list[Finding]:
    return (check_integrity(db) + check_structure(db) + check_coverage(db)
            + check_quality(db) + check_taxonomy(db) + check_fees_ngos(db)
            + check_shipped_file(db) + check_app_impact(db, lib))


def sorted_findings(findings: list[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda f: (SEVERITY_ORDER.index(f.severity), f.id))


def render_report(db_name: str, digest: str, unchanged: bool, table_count: int, findings: list[Finding],
                  drift: Rows, undocumented: Rows, profile: list[dict]) -> str:
    active = sorted_findings([f for f in findings if f.rows])
    clean = sorted([f for f in findings if not f.rows], key=lambda f: f.id)
    lines = [
        f"# Database audit — {db_name}",
        "",
        f"- Generated: {datetime.date.today().isoformat()} by `tooling/audit_database.py` (read-only, `mode=ro`)",
        f"- SHA-256: `{digest}` ({'unchanged by the run' if unchanged else 'CHANGED DURING RUN — investigate'})",
        f"- Tables: {table_count} · findings with rows: {len(active)} · checks clean: {len(clean)}",
        "",
        "## Summary",
        "",
        md_table(["ID", "Severity", "Count", "Finding"],
                 [[f.id, f.severity, len(f.rows), f.title] for f in active]),
        "",
        "Clean checks: " + (", ".join(f.id for f in clean) or "none") + ".",
        "",
        "## Row counts vs `docs/context/VOICE_AGENT_CONTEXT.md` §8",
        "",
        "Counts that differ from the doc:" if drift else "All documented counts match.",
        "",
    ]
    if drift:
        lines += [md_table(["Table", "Difference"], [list(r) for r in drift]), ""]
    if undocumented:
        lines += ["Tables present in the DB but not mentioned in the doc:", "",
                  md_table(["Table", "Note"], [list(r) for r in undocumented]), ""]

    lines += ["## Findings", ""]
    for f in active:
        lines += [f"### {f.id} · {f.severity.upper()} · {f.title} ({len(f.rows)})", "",
                  f"**Impact:** {f.impact}", ""]
        lines += [f"- `{ref}` — {detail}" for ref, detail in f.rows[:SAMPLE_ROWS]]
        if len(f.rows) > SAMPLE_ROWS:
            more = len(f.rows) - SAMPLE_ROWS
            cap = f" (first {CSV_ROW_CAP} written)" if len(f.rows) > CSV_ROW_CAP else ""
            lines.append(f"- … {more} more in `findings.csv`{cap}")
        lines.append("")

    sparse = [p for p in profile if p["rows"] and (p["null_pct"] + p["empty_pct"]) >= 50]
    lines += ["## Sparse columns (≥ 50% NULL or empty)", "",
              md_table(["Table.column", "Rows", "NULL", "Empty", "Missing %"],
                       [[f"{p['table']}.{p['column']}", p["rows"], p["nulls"], p["empty"],
                         round(p["null_pct"] + p["empty_pct"], 1)]
                        for p in sorted(sparse, key=lambda p: -(p["null_pct"] + p["empty_pct"]))]),
              "", "Full per-column numbers: `column_profile.csv`.", ""]
    return "\n".join(lines)


def audit(database: Path, out_dir: Path, doc: Path, lib: Path) -> tuple[list[Finding], bool]:
    """Run every check, write the three output files, return findings and 'DB unchanged'."""
    before = sha256(database)
    db = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        findings = run_checks(db, lib)
        for finding in findings:
            if finding.section == "Fees & NGOs":  # these list free text (names, descriptions)
                finding.rows = [(redact(ref), redact(detail)) for ref, detail in finding.rows]
        drift, undocumented = reconcile(db, doc)
        profile = profile_columns(db)
        table_count = len(tables(db))
    finally:
        db.close()
    after = sha256(database)

    out_dir.mkdir(parents=True, exist_ok=True)
    report = render_report(database.name, after, before == after, table_count, findings,
                           drift, undocumented, profile)
    (out_dir / f"db_audit_{datetime.date.today().isoformat()}.md").write_text(report)
    with (out_dir / "findings.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "severity", "title", "ref", "detail"])
        for f in sorted_findings(findings):
            for ref, detail in f.rows[:CSV_ROW_CAP]:
                writer.writerow([f.id, f.severity, f.title, ref, detail])
    with (out_dir / "column_profile.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(profile[0].keys()))
        writer.writeheader()
        writer.writerows(profile)
    return findings, before == after


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--database", type=Path, default=ROOT / "assets/data/career_path.db")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "research/audit")
    parser.add_argument("--doc", type=Path, default=ROOT / "docs/context/VOICE_AGENT_CONTEXT.md")
    parser.add_argument("--lib", type=Path, default=ROOT / "lib")
    args = parser.parse_args()

    findings, unchanged = audit(args.database, args.out_dir, args.doc, args.lib)
    for f in sorted_findings(findings):
        print(f"{f.id:<4}{f.severity:<7}{len(f.rows):>6}  {f.title}")
    print(f"\nDB unchanged: {unchanged}")
    return 0 if unchanged else 1


if __name__ == "__main__":
    sys.exit(main())
