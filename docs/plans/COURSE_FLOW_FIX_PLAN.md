# Course and institute flow fix: plan and technical document

> **Status:** proposed 2026-12-24. Nothing implemented. Needs the decisions in §9; Q1 comes first.
> **Companion to:** `INSTITUTION_HIERARCHY_PLAN.md` (groups, tiers, UGC rules) and `DATA_EXPANSION_PLAN.md`.
> **Measured on:** commit `b4e3faf`, `assets/data/career_path.db` (30.2 MB, `user_version` 9).
> **Mockups:** `course-flow/mockups.html`. Task numbers here are F0 to F18, so they do not clash with the other plans.

## 1. Summary

The imports added 64 institutes and 1,711 courses. No row was lost. The problem is that the app has nowhere to show
them, and an earlier navigation change made it worse.

| What a student sees today | Cause | Fixed by |
|---|---|---|
| MCA says "84 institutes" and opens a different list of 12, of which only 4 are linked to MCA | `4a92910` sent this button to the subject-wide College ladder | F6 |
| B.Com, BCA, B.Tech and BBA show no institutes at all, though B.Com has 116 with 206 courses | Pages with sub-options never load institutes | F6 |
| No course appears on any screen | `institute_courses` is read only by search and the AI Guide | F4, F5 |
| None of the 64 new institutes appears in any list | They have no classification or ladder tier, and the ladder is the only list | F6 for 59 of them; F10 for the 5 with no career link |
| After pull-to-refresh, "Science" or "B.Tech" options open as dead ends | Refresh rebuilds each page without its children | F1 |
| Choosing a state empties the ladder in 28 of 33 states | The filter reads only `campuses`, and 762 of 1,014 institutes have none | F2 |

**The plan:** one list of institutes per career, used by every page, count, Compare and Share. Add an institute page and
a course sheet. Then fix search and AI answers, then the data. Nineteen tasks, one commit each.

**Release A** (F0 to F7, F11 to F13) makes every linked institute and its courses reachable. **Release B** (F8 to F10,
F14) fixes search and AI answers. **Release C** (F15 to F18) completes the data.

**Terms.** *Endpoint*: a career page with no further options. *College ladder*: the existing list of a subject's colleges,
grouped into tiers. *Classification*: our record of an institute's type (government, private, department and so on).
*Campus row*: a location matched to the official place list. *Family row*: a summary such as "IITs", not a college.
*Low-confidence link*: a guessed match between a course and a career. *Hit rate*: the share of test questions for which
the AI Guide finds the right record; *held-out* questions were not used for tuning. *NIRF* is the government ranking,
*NAAC* a quality grade, *UGC* the university regulator.

### Today

![Current screens: MCA page, the list it opens, B.Com page, CA in Practice](course-flow/current-screens.png)

Left to right: MCA promises 84 institutes; the list it opens has 12; B.Com has no institutes; CA in Practice opens
exam steps instead of its 5 institutes. These are the app's real screens, rendered by a widget test with the real database.

## 2. Evidence

### 2.1 What the imports changed

| Table | Before | Now | Note |
|---|---:|---:|---|
| `institutes` | 950 | 1,014 | 48 from `bcc644d`, 16 from `b4e3faf` |
| `institute_courses` | 8,274 | 9,985 | at 310 institutes; 704 have none |
| `course_career_nodes` | 9,396 | 10,962 | 590 links are low confidence |
| `node_institutes` | 6,184 | 6,883 | 3,751 on pages with sub-options, 3,132 on endpoints |
| `campuses` | 230 | 252 | |
| `institute_classification` | 707 | **707** | none of the 64 new institutes |
| `institute_domain_tiers` | 600 | **600** | not rebuilt since 2 October |
| `state_institute_*` (6 tables) | 0 | 18.6 MB | review data; no screen reads it |

### 2.2 Root causes

1. **Wrong destination.** `_openInstitutes` in `sub_option_screen.dart` asks for a route by slug. Every endpoint has one,
   so it always opens `InstituteLadderScreen` for the whole subject. Of 2,941 links on degree endpoints, 765 (26%) are
   visible there. The correct list code below it is never reached.
2. **Institutes load only on endpoints.** `getLeafDetails` runs only when a page has no children, and 7,159 of 9,985
   courses are linked only to pages that do have children.
3. **Refresh drops children.** `fetchStreamCategories` and `fetchChildrenOf` rebuild `CareerNode` without `childIds`, but
   leave the "already fetched" marker in place. Reproduced with the real service and database: after a refresh, all 5
   Science roots, all 5 Commerce roots, 6 of 7 Arts roots and all 10 B.Tech options come back empty. This is older than
   the imports.
4. **Campus-only location rule.** `LocationService.matchesFilter` returns false for any institute with no campus row
   whenever the service is created with a places loader, which `main.dart` always does (`hasCampusScopedLocationData`).
   `_listing` hides the stored city by the same rule, so IIT Delhi reads "Location data is unavailable."
5. **Importers skip two steps.** They neither rebuild tiers nor report institutes left without a classification.
6. **Duplicates.** Name matching was exact, so 6 institutes were added twice. In the three pairs checked in full, the
   old row has the classification and no courses, and the new row has the courses and no classification.

### 2.3 Check results today

| Check | Result |
|---|---|
| `flutter analyze` | clean |
| `flutter test` | 460 pass, 1 fails: `research/eval/questions.json` was deleted in `b4e3faf` |
| Same eval with the file recovered | passes; hit rate 0.968 |
| `tooling/tests` | 213 run, 7 failures, 11 errors; most need deleted `research/` files |
| iOS simulator build | fails on this Mac: Swift Package Manager cannot read a cached Firebase package |
| App on a device | **not run** |

## 3. Target flow

```
Category ─► Page with sub-options (B.Com) ─► Endpoint (MCA)
                     │                            │
                     └──► Institutes and courses ◄┘          Search ──┐   AI Guide chip ──┐
                          one list for this career                    │                   │
                                     └────────────► Institute page ◄──┴───────────────────┘
                                                         │      ▲
                                                         │      └── College ladder card
                                                         └► Course sheet ─► official source (browser)
```

Three rules hold everywhere:

1. **The number on a card is the full list for that career, all India.** Both come from the same query result. If a saved
   state is active, the list opens filtered and says so: "10 of 84 institutes", with the state shown as a removable chip.
2. **Every institute shown can be tapped**, and opens the same institute page. Departments open their parent. Family rows and
   `listed = 0` rows have no page and never appear in career lists, the ladder or the search screen.
3. **Missing data is left out or labelled, never guessed.** No "Not stated" lines and no invented rank or approval.

The College ladder stays. It answers a different question ("the best Computing colleges in India"), so its card
now names the subject. It holds only classified colleges, so until F15 it can be shorter than a career's own list.

## 4. UI changes

![Proposed screens S1 to S8](course-flow/proposed-screens.png)

The teal outline in S1 and S2 only marks the changed card. S2 leaves out the header, Save and Share, which do not change.
Cards leave out the group line and the per-card NIRF top-100 badge to save space; both stay. Names and numbers are real rows.

| Screen | File | Change |
|---|---|---|
| **S1** page with sub-options | `sub_option_screen.dart` | New first card "Institutes and courses", "116 institutes · 206 courses". With no courses it shows "6 institutes" only. Hidden when the career has no institutes. |
| **S2** endpoint | `sub_option_screen.dart` | "Top Institutes" becomes "Institutes and courses" and opens S3. The list is not a ranking, so "Top" goes. Same hiding and count rules as S1. |
| **S3** career list | new `career_institutes_screen.dart` | Search, state filter, study-level filter. Institutes with courses first, then "No course listed for this career yet". |
| **S4** institute page | new `institute_detail_screen.dart` | Location, rank, approval, website, this career's courses, then all courses by level. |
| **S5** course sheet | new `widgets/course_sheet.dart` | Full title, level, duration, mode, eligibility, official source. |
| **S6** nothing in this state | S3 and the ladder | Names the state and offers "Show all India". |
| **S7** search | `search_screen.dart` | "Institutes" section below careers: the first 5, then "Show more", which opens up to 20 in `ResourceListScreen`. "No results" only when both sections are empty. |
| **S8** dark mode | all new screens | Theme colours only, no fixed colours. |
| Ladder card | `institute_ladder_screen.dart` | Tappable; shows the stored city and state. |
| AI Guide chip | `ai_chat_tab.dart`, `home_screen.dart` | The chip still opens its summary sheet. For an institute or ranking source, the button reads "Open institute page" and opens S4. For a family or `listed = 0` row it stays "Open in Explore". |
| Compare, Share | `compare_screen.dart`, `sub_option_screen.dart` | Heading "Institutes" instead of "Top Institutes". |

### 4.1 S3: career list

- **Order:** institutes with a course for this career first, then by the rank shown on the card, NAAC grade and name, as on
  the ladder (`_compareListings` with no tier). The rank shown is the subject's NIRF category when it has one (Commerce does
  not), else a general NIRF list. A Law rank never lifts a college in a Commerce list. NAAC has no data yet.
- **Card:** extend the existing `InstituteListingCard` with three optional values: `onTap`, `courseCount` and
  `showLocationNote` (default true). Do not build a second card.
- **Approval badge:** "Approval status not checked" appears only when the institute has no `institute_classification` row
  (300 of the 853). Classified government colleges show no badge. Classified private colleges keep the UGC badge.
- **Location note:** S3 passes `showLocationNote: false` and shows the existing note once, above the list.
- **State filter:** the ladder's picker and saved choice (`institute_location_filter`), so both lists agree. Make
  `_StateFilterPage` public and keep its widget keys. It only returns the choice, so S3 must save it as the ladder does.
  Do not use `showInstituteLocationFilterSheet`: it also offers district and city, which §5.4 does not support.
- **Study level:** multi-select, shown only when the list has more than one level. A chosen level hides institutes
  that have no course at that level. It offers only the six `CourseLevels` present in the list; a postgraduate diploma
  matches both Postgraduate and Diploma.
- **Nothing found:** if only a state is chosen, show S6. If a search word or level is also active, show
  `search_noResultsTitle` with "Clear filters", which clears all three.
- **Loading and failure:** `SkeletonList`, then `ErrorState` with retry.

### 4.2 S4: institute page

- The full name is the first line of the page and wraps without a limit. The app bar repeats it, shortened: 292 names are
  longer than 45 characters.
- "For {career}" shows the first 5 courses, then "Show all". One institute has 45 courses for a single career.
- Institutes with no courses show one line, "Course details not available yet", and the website button. No empty sections.
- Level rows open the existing `ResourceListScreen`, which already has search. One institute has 286 courses, so the
  page itself never lists them all.
- Opened from search, the ladder or the AI Guide there is no career, so the "For …" section is absent.
- A parent institute includes its departments' courses; the `institute_classification.parent_institute_id` rows supply them.

### 4.3 S5: course sheet

- Rows without a value are left out. If a row is `verified_programme_family`, show the label "Group of programmes".
- "Official source" opens the browser, not `WebViewScreen`: 138 links are plain `http` and 1,534 are PDFs. Use the
  label "Official source (PDF)" for a PDF.
- The institute website button follows the same rule for the 79 `http` sites. It is hidden for the 16 without a website.
- The sheet is at most 90% of the screen height and its content scrolls. The close and "Official source" buttons stay visible.
- Lists, institute pages and course sheets work offline. If a link cannot open, show `common_linkFailed`.
- Fees are left out: this database has no fee table. `FeeService` can fill a section here when it does.

### 4.4 Accessibility and layout

- Touch targets are at least 48 dp. A whole row is one button with one spoken label, for example "MCA, postgraduate, 2 years".
- Titles wrap to 2 lines and then end in "…"; the full text is in the sheet. 1,006 titles are longer than 60 characters.
- Check at 200% text size, at 360 dp width, and in Hindi and Tamil. Badges wrap and never clip.
- Rank and approval are always words. Colour is never the only signal.
- Lists use `ListView.builder` (the largest has 122 institutes).

### 4.5 Text

Every new key goes into all 11 `app_*.arb` files in the task that uses it, with plural forms.

| Key | English |
|---|---|
| `sub_institutesAndCourses` / `institute_heading` | Institutes and courses / Institutes |
| `sub_institutesCoursesCount` | {institutes} institutes · {courses} courses. With no courses, use the existing `sub_institutesCount`, and give it plural forms (today it would say "1 institutes"). |
| `institute_courseCount` / `institute_coursesForCareer` | {count} courses / {count} courses for this career |
| `institute_ladderForDomain` | {domain} colleges by group and rank |
| `institute_searchHint`, `institute_stateChip`, `institute_studyLevel` | Search institutes or courses; State: {state}; Study level |
| `institute_shownOfTotal` | {shown} of {total} institutes |
| `institute_withCourses` / `institute_withoutCourses` | With course details ({count}) / No course listed for this career yet ({count}) |
| `institute_forCareer` / `institute_allCourses` | For {career} ({count}) / All courses ({count}) |
| `institute_showAll` / `institute_showMore` / `institute_noCourseDetails` | Show all {count} / Show more / Course details not available yet |
| `institute_approvalNotChecked` / `institute_locationNotVerified` | Approval status not checked / location not verified |
| `institute_noneInState` | No institutes listed in {state} |
| `institute_noneInStateHint` / `institute_noneInStateLadderHint` | {count} institutes for this career are listed in other states. / {count} colleges are listed in other states. |
| `institute_showAllIndia` / `institute_clearFilters` | Show all India / Clear filters |
| `course_level`, `course_duration`, `course_mode`, `course_eligibility` | Level, Duration, Study mode, Eligibility |
| `course_levelUg`, `…Integrated`, `…Pg`, `…PgDiploma`, `…Fellowship`, `…Doctoral`, `…Diploma`, `…Certificate`, `…Other` | Undergraduate, Integrated, Postgraduate, Postgraduate diploma, Fellowship or super-speciality, Doctoral, Diploma, Certificate, Other courses |
| `course_modeOnline` and 6 more; `course_years`, `course_months` | Online, Distance, Blended, Part-time, Full-time, Evening, On campus; {count} years, {count} months |
| `course_officialSource` / `course_officialSourcePdf` | Official source / Official source (PDF) |
| `course_programmeFamily` / `course_checkOfficial` | Group of programmes / Check eligibility, fees and dates on the official page. |
| `ai_openInstitute`, `common_linkFailed` | Open institute page; This link could not be opened. Check your connection. |
| `app_dataOpenFailed` (F13) | CareerPath could not open its data. Free some storage and try again. |

Change `search_hint` to "Search careers or institutes…" and `search_emptySubtitle` to match (F10).
Also translate the seven `resource_filter*` keys, which are English in ten languages, and remove the phone number
written into `explore_serverDown` and `sub_serverDownError` in all 11 files (F7).

## 5. Technical design

No new state management, package, table or index. Screens stay `StatefulWidget` with services passed from `main.dart`.

### 5.1 One rule for "institutes of this career"

Replace the institutes query in `LocalDatabase.getNodeDetails`:

```sql
SELECT i.id, i.source_id, i.name, i.city, i.district, i.state,
       i.institution_type, i.website, i.description,
       GROUP_CONCAT(DISTINCT CASE WHEN x.confidence <> 'low' THEN x.course_id END) AS course_ids
FROM node_institutes ni
LEFT JOIN institute_classification k ON k.institute_id = ni.institute_id
JOIN institutes i ON i.id = COALESCE(k.parent_institute_id, ni.institute_id)
LEFT JOIN institute_courses c ON c.institute_id = ni.institute_id
LEFT JOIN course_career_nodes x ON x.course_id = c.id AND x.node_id = ni.node_id
WHERE ni.node_id = ?
  AND COALESCE(k.is_family_record, 0) = 0
  AND COALESCE(k.listed, 1) = 1
GROUP BY i.id
HAVING course_ids IS NOT NULL OR COUNT(x.course_id) = 0
ORDER BY course_ids IS NULL, i.name
```

| Rule | Reason |
|---|---|
| Leave out family rows | "IITs" and "NITs" are summaries, not colleges (108 links) |
| Leave out `listed = 0` | Research labs and staff academies; the earlier plan already hides them (65 links) |
| Show a department as its parent | The earlier plan, decision 3 (69 rows) |
| Leave out institutes whose only courses here are low-confidence links | They would claim a course that is a guess |
| Keep unclassified institutes | Otherwise all 64 new institutes and most private colleges disappear |

Tested on the shipped database: 6,528 rows over all careers, 853 different institutes, 0.12 ms median and 5.6 ms worst
(Mac, Python). One career becomes empty, `junior_engineer`, because its 5 links are all family rows; its card is hidden
and its ladder card remains. 91 careers have institutes but no courses.

| Career | Links now | Shown | With a course | Courses |
|---|---:|---:|---:|---:|
| B.Com | 116 | 116 | 116 | 206 |
| BCA | 96 | 94 | 94 | 193 |
| B.Tech | 112 | 106 | 23 | 43 |
| MCA | 84 | 84 | 79 | 117 |
| M.Com | 55 | 55 | 50 | 64 |
| MBA (general) | 106 | 106 | 75 | 151 |
| CA in Practice | 5 | 5 | 0 | 0 |
| Army Officer | 7 | 6 | 0 | 0 |

These counts are before F11. If Q4 is accepted, CA in Practice keeps 1 institute (ICAI), and 11 more careers have none:
IAS, IPS, IFS, IRS, PCS, Income Tax Officer, Customs Officer, SSC Inspector, Drone Pilot and both Agniveer pages. Ten of
them keep their steps card; Drone Pilot keeps its College ladder card. Tests must not hard-code these numbers.

Older databases and some tests have no `institute_classification`, `institute_courses` or `course_career_nodes`. Keep
the present simple query behind the existing `_hasTables` check. That check sees tables, not columns, and the shared
fixture `test/support/taxonomy_db.dart` lacks `institute_courses.verification_status`, `course_career_nodes.confidence` and
the `node_*` tables. Add them in F3, or every test that loads the catalog fails.

### 5.2 Code contracts

```dart
// models/institute.dart: one new field, read in fromJson.
final List<int> courseIds; // default const []; older saved bookmarks have no value
// Institute has no toJson. LeafDetails.toJson (models/leaf_details.dart) writes institutes field by
// field for the bookmark cache, so add 'course_ids' there. getNodeDetails splits the SQL text into a list.

// models/institute_catalog.dart: InstituteCourse.verificationStatus; getInstituteCatalog selects it.

// services/institute_catalog_service.dart, next to InstituteListing
class CareerInstitute { final InstituteListing listing; final List<InstituteCourse> courses; }

/// Cards for [institutes] (from LeafDetails), ranked for [domainSlug], each with its courses for that career.
Future<List<CareerInstitute>> careerInstitutes(List<Institute> institutes, {String? domainSlug});

/// Own courses plus those of its departments.
List<InstituteCourse> coursesOf(int instituteId);

/// The institute to open for [id]: its parent for a department, null for a family or unlisted row.
int? publicInstituteId(int id);
```

- `CareerInstitute` is built in memory and never stored, so it needs no JSON methods.
- Search, the ladder and AI chips all go through `publicInstituteId`. `find()` itself has no such filter, so it
  also returns family rows and single departments.
- `careerInstitutes` makes one pass with the already loaded taxonomy. Do not call `displayInfo` in a loop: it runs up to two
  queries per institute.
- `SubOptionScreen` calls `getLeafDetails` on every page, not only endpoints. The children must not wait for it.
- `instituteCatalog` is optional in the constructors. Without it, S3 falls back to `InstituteTile`.

### 5.3 Course display rules

New `lib/services/course_display.dart`, pure functions with table tests. The database values are not changed. It returns a
level key, a mode key and a number with a unit; the widget turns them into translated text. A duration it cannot read is
shown as stored.

| Field | Rule | Result on 9,985 rows |
|---|---|---|
| Title | Collapse spaces. Add " - specialization" unless the name already contains it. Keep capitals as stored. | 8 rows still look repeated |
| Level group | Treat `_`, `-` and `/` as spaces, then join "post graduate" and "under graduate" into one word, as `CourseLevels.ofCourse` does. First match: integrated, dual; super special, fellowship; phd, doctor, research; diploma with pg or postgraduate (PG diploma); diploma; certificate, skill, vocational, short, value added, add on, executive education, training, bridge, career oriented, minor, non degree, preparatory; pg, postgraduate, master; ug, undergraduate, graduate, bachelor; then the degree in the name; else Other | About 3,531 undergraduate, 3,767 postgraduate, 670 certificate, 14 Other |
| Mode | Online, Distance, Blended, Part-time, Full-time, Evening; else "On campus" for campus/regular/residential; else nothing | 5,416 rows are placeholders |
| Duration | "03 Years" becomes "3 years". Hide empty, "not …", "as per …" and bare numbers. | 5,286 shown |
| Eligibility | Hide empty and "not stated" | 6,464 are empty |
| Credential, relation, `mapping_gap` | Never shown | internal |

`CourseLevels.ofCourse` stays the rule for filtering, because one course can answer two levels. 228 courses match no level
today. Add: bachelor(s) → ug; master(s) → pg; doctorate → doctoral; short, "add", "added" → certificate (text is split at
hyphens, so "add" catches "add-on"); specialty → pg; executive, training, bridge, career, minor, non and preparatory →
certificate, only when no other word matches. About 18 stay without a level.

### 5.4 Location

- `matchesFilter`: with no campus rows, a **state** filter compares `institutes.state`. District and city filters
  stay campus-only, because their text match ignores the state and Bilaspur exists in two states.
- `_listing`: always pass the stored city, district and state. The existing "not independently verified" note already applies.
- Effect: ladder institutes that a state choice can find go from 26 to 391 of 391. State text matches `states.name` in all
  989 filled rows.

### 5.5 Refresh

When `isLocal` is true, `fetchStreamCategories` and `fetchChildrenOf` ignore `forceRefresh`. The bundled database cannot
change while the app runs.

### 5.6 Search and AI Guide

| Problem | Change (in `InstituteCatalogService` unless named) |
|---|---|
| In 8 states, a few mapped campuses hide every other college | `find()`: a place matches a campus, or the stored text when there is no campus |
| "Engineering" counts as a place word through `institution_type` | Move it from the place text to the name text, in the same commit |
| Unrelated colleges are listed when the subject has no match | Clear the results once a place is resolved; add "universities" and "there" to the stop words |
| "iit" finds a drone school, IITRAM and 3 others, but no IIT except Kharagpur's law school: the IITs' stored type is "iit", so the word counts as a place | The same move fixes it (tested: Madras, Roorkee, Bombay and Delhi come first) |
| Ladder answers leave out colleges not on the ladder | In `LocalAiGroundingService.retrieve`: ladder hits first, then `find()` hits with their courses, without repeats, up to the same limit |

The place, type and clearing changes were tested together in a scratch copy: the held-out hit rate rises from 0.850 to 0.894 and the main set
stays at 0.968. Also change the "none offer what was asked" sentence in `_coverageNote` to "CareerPath has no course data for
this": 704 institutes have no course data.

The AI Guide reads a career's institute list only for endpoints. Its college answers still come from search and the ladder,
so they can differ from the career page. It can also still name family rows and hidden coaching centres.

**Search screen (F10):** expand the query with `SearchAliases` first, as the AI Guide does. Without it "nit" finds only the
summary row and "aiims" finds 2 institutes. Ask `find()` for all matches, map each through `publicInstituteId`, drop nulls and
repeats, and only then cut to 20. Do not show a total: "iit" expands to 209 institutes with loosely similar names.

### 5.7 Database file and startup

- `local_database_platform_io.dart` rewrites the whole file on every launch before `runApp`. A failed write stops the
  app and destroys the last good copy. Write to a temporary file and rename it. If that fails, open the old copy.
  If there is none, show a retry screen. `main()` opens the database before `runApp`, so it must catch the failure and run
  a small app with `ErrorState`, whose button repeats the setup.
- Remove the six `state_institute_*` tables from the shipped file: 30.2 MB becomes 11.2 MB. They also contain a working
  spreadsheet link, a developer's folder path and contact-like text. The full database is kept once as an archive (§9, Q2). From F12 on, every task
  edits only the shipped file, and the archive is only read.
- Exclude the file from Android backup. At 30 MB it is probably over the 25 MB limit, which would also stop the backup of
  profiles and bookmarks.

## 6. Order that must not change

| Do first | Then | If reversed |
|---|---|---|
| F2 state fallback | F6 career list | The new list is empty for most states |
| F5 institute page | F6, F7, F10 | They have nothing to open |
| F11 merge duplicates | Release A | Two institutes appear twice in one list. All six are split: courses on one copy, other careers on the copy without them |
| Q2 answered, master saved | F12 slim the file | After the `research/` deletion, these tables are the only current copy |
| F8 place rule | F16 add campuses | 182 other Delhi and Maharashtra institutes vanish from place answers |
| F12 archive saved | F17 researched courses | They are no longer in the shipped file |
| F9 combined answers | F14 rebuild tiers | "Law in Rajasthan" drops from 8 colleges to 1 |

## 7. Tasks

One commit each, through the pipeline in `CLAUDE.md`. Size: S is under about 100 lines, M under about 300, L is more.

### Release A: make it reachable

| # | Task | Files | Done when | Size |
|---|---|---|---|---|
| **F0** | Restore the needed `research/` files (Q1) | From `b4e3faf~1`: `eval`, `official_lists`, `batches`, `state_data`, `legacy_group_batches`, `rajasthan_institution_verifications.json`, `rajasthan_nirf_master_inventory.json`, `rajasthan_agent_assignments.json`, `location_review.csv`. Also edit `tooling/tests/test_export_dataset.py`: it expects 950 institutes; read the number from the database | `flutter test` is green; each remaining `tooling/tests` failure is listed with its cause | S |
| **F1** | Refresh keeps children | `career_data_service.dart` and its test | After a forced refresh every root and every B.Tech option still has its children | S |
| **F2** | State filter and city use stored text | `location_service.dart`, `institute_catalog_service.dart`, `institute_catalog_location_test.dart` | §5.4 holds; the "cascading" test expects `[1,2,4]` for a state and still `[1]` for district and city; its last lines (156-159) now expect the stored city and state | S |
| **F3** | One institute rule | `local_database.dart`, `institute.dart`, `institute_catalog.dart`, `leaf_details.dart`, `institute_catalog_service.dart`, `taxonomy_db.dart`, tests | Tests cover each §5.1 rule, a database without the tables, `publicInstituteId`, a bookmark round trip and an old bookmark without the field; the eval does not drop | L |
| **F4** | Course display rules | new `course_display.dart`, `course_levels.dart`, tests | One test row for each §5.3 rule, including an 802-character name; "Post Graduate" is Postgraduate and "POST GRADUATE DIPLOMA" is PG diploma | M |
| **F5** | Institute page and course sheet | `institute_detail_screen.dart`, `course_sheet.dart`, 11 `.arb`, tests | Tests: with courses, without, no career, 45 courses for one career, 286 in all, a 104-character name, the 802-character course, `http`, PDF and failed links, each approval case; no overflow at 360 dp, 200% text, Tamil and dark | L |
| **F6** | Career list on every page | `career_institutes_screen.dart`, `sub_option_screen.dart`, `institute_ladder_screen.dart`, 11 `.arb`, tests | Tests open an endpoint **and** a page with sub-options. With no filter, the list length equals the card; with a saved state, {total} equals the card and {shown} the rows. No "0 courses" or "1 institutes"; no card for `junior_engineer`; both empty cases work; same layout checks as F5 | L |
| **F7** | Ladder cards, AI chips, Compare, Share | `institute_ladder_screen.dart`, `ai_chat_tab.dart`, `home_screen.dart`, `compare_screen.dart`, `sub_option_screen.dart` (the share heading is fixed English text), 11 `.arb` | A card opens S4; ids are read from `institute:<id>`, `institute:<id>:<year>` and `ranking:<id>:…`; a department chip opens its parent; a family or `listed = 0` chip keeps "Open in Explore"; Compare and Share say "Institutes" in the app language; the ladder card names its subject; an empty state on the ladder offers "Show all India"; no phone number in any `.arb` | M |
| **F11** | Merge 6 duplicates, clean names | tooling and DB | Pairs 175/1069, 148/1070, 768/1071, 209/1088, 1033/1095, 987/1111 merged into the older id; importers warn on near matches; name and `source_id` of id 685 (both contain a phone number) and name of id 673 fixed; each confirmed coaching centre gets a **new** classification row: `G10b`, `listed = 0`, `ownership` NULL, because the table refuses a private row without a UGC value (Q4) | M |
| **F12** | Slim the shipped database | tooling, DB, `local_database.dart`, `import_india_state_research.py`, `import_india_website_cross_check.py` | File about 11 MB; the two unused `getStateInstitute*` methods removed; the two importers need an explicit archive path, so they cannot refill the shipped file; the audit fails on any `state_institute_*` table and on contact-like text, except in course ids and web addresses (29 long numbers there today) | M |
| **F13** | Safe database copy | `local_database_platform_io.dart`, `main.dart`, Android backup rules, 11 `.arb`, test | A failed write opens the previous copy; with no copy, a retry screen appears | M |

### Release B: search and AI answers

| # | Task | Files | Done when | Size |
|---|---|---|---|---|
| **F8** | Place rule | `institute_catalog_service.dart`, `local_ai_grounding_service.dart` (wording), 3 tests that assert the old rule, 2 that assert the old sentence | Held-out hit rate at least 0.89; "engineering colleges in Delhi" returns 4, not 0 | M |
| **F9** | Ladder plus course answers | `local_ai_grounding_service.dart`, `institute_catalog_service.dart`, grounding tests | "Law in Rajasthan" does not shrink when tiers are rebuilt | M |
| **F10** | Institutes in search | `search_screen.dart`, `.arb`, new test | "bharati" (no career match) lists its institutes; careers stay first; "iit", "nit" and "aiims" list real ones first, each once, with no family, `listed = 0` or department row; the filter is in the screen, so AI results do not change | M |
| **F14** | Rebuild tiers, prevent a repeat | 3 importers, `audit_database.py`, DB | `assign_tiers` runs in every importer; the audit compares stored tiers with a rebuild; 1,158 rows before the merges, 1,164 after | M |

### Release C: complete the data

| # | Task | Done when | Size |
|---|---|---|---|
| **F15** | Classify the 58 remaining imports and the 230 reviewed private rows | Each one with UGC evidence, or that is not private, has a group and source. A private institute without evidence gets no row, because the table refuses one, so it keeps "Approval status not checked". Never store "No" for "not checked", and never leave `ownership` empty to get round the rule | L |
| **F16** | Campuses for the 48 Delhi and Maharashtra institutes | Each has a source link; 11 district names corrected | M |
| **F17** | Add researched courses for institutes already listed (Q3) | Reads the archive from Q2; only approved rows; partial lists are labelled | M |
| **F18** | Review 103 unmapped courses; link the 5 new institutes that have courses but no career (ids 1062, 1110, 1112, 1113, 1116); refresh eval answer keys | Each is mapped or has a reason; old scores stay labelled with their database | M |

**Every commit that changes the database** also bumps `pubspec.yaml`, runs `tooling/build_search_aliases.py`, and updates
`docs/context/VOICE_AGENT_CONTEXT.md`, which still says 951 institutes and 231 campuses. Review new aliases first: "ipi"
and "dsy" are noise.

## 8. Testing and release

**Gate for every commit:** `flutter analyze` clean and `flutter test` green. For F2, F3, F4, F8, F9 and any database change, also run
the retrieval eval and `python3 -m unittest discover -s tooling/tests`.

**One guard test (F6) against the real database.** For every career, with no filter, the card count equals the list length, no family or
`listed = 0` row appears, and every course id resolves. The next import that breaks this will fail the test run.

**By hand, on one Android phone and one iPhone, before each release:**

1. Science → pull to refresh → open any option. It still has its sub-options.
2. All India selected: B.Com → Institutes and courses. The list has the number the card promised.
3. MCA → Bharati Vidyapeeth → a course → official source opens in the browser.
4. On MCA choose Maharashtra → "10 of 84 institutes". Choose Kerala → empty message → Show all India.
5. CA in Practice → a list opens (only ICAI after F11), not the exam steps. The steps card still works.
6. Repeat 2 and 3 in Hindi and Tamil, in dark mode and at 200% text size.
7. Update over the previous version. Bookmarks, profile and saved state are kept.
8. Time the first launch on a low-cost Android phone with the old and the new file.

**Rollback:** app code and database ship together, so the previous build restores both. No saved user data changes format.

### Risks

| Risk | Handling |
|---|---|
| New lists mix reviewed and unreviewed colleges | "Approval status not checked" and one location note |
| F3 changes what the AI Guide receives | Run the eval in the same commit |
| Some course links are approximate: 5,045 are medium confidence | Show each course's own level; hide low-confidence links |
| Translations in ten languages | A speaker reviews them before Release A |
| Links not tested: no course URL was opened | Sample 50 before Release A |

## 9. Decisions needed

| # | Question | Recommendation |
|---|---|---|
| **Q1** | `b4e3faf` deleted all 4,502 `research/` files. Restore? | **Restore the five folders and four files in F0.** The tests, the importers and F15 read them. Everything else stays recoverable from git history. |
| **Q2** | Where does the full 30 MB database live once the app ships the slim one? | **Outside `assets/`, in Git LFS or shared storage.** It contains the internal link and contact-like text, already in the pushed history. Check who can open that spreadsheet. |
| **Q3** | 481 researched courses belong to 64 institutes the app already lists, but those records are still "manual review". Show them? | **Not until reviewed.** The code says to publish only verified records. |
| **Q4** | 41 coaching and private training centres (Navkar, Drishti IAS, defence, fitness, animation and drone schools) would appear in the new lists. Hide them? | **Yes**, as decided on 2026-10-01, but confirm the names first (group `G10b` in `legacy_group_batches/legacy-group-all-439.json`). The cost: 11 careers, including IAS and IPS, then have no institute list. Ten keep their exam steps; Drone Pilot keeps the aviation ladder. The AI Guide can still mention the centres. |
| **Q5** | Show the stored city and state when no campus is verified? Today this is hidden on purpose. | **Yes, with the note.** Otherwise 762 institutes have no location. |
| **Q6** | Show institutes with no course details? | **Yes, in their own section**, below those with courses. |

**Q1 comes first:** until F0 lands, one test fails and no commit can pass the gate. After that F1 needs no decision.
F2 needs Q5; F3 and F6 need Q6; F11 needs Q4; F12 needs Q2; F17 needs Q3.

## 10. Not in this plan

- Fees, seats and cut-offs; "near me"; filtering by online or distance.
- New career pages for the 284 courses with no matching career.
- Course names in the search screen. The AI Guide already finds courses.
- **Seen nearby, separate fix:** returning users get a home screen without recently viewed, language switch, feedback
  and rating, because `main.dart` builds it in two places.
