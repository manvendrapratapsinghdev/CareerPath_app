import 'package:career_path/data/local_database.dart';
import 'package:career_path/models/institute.dart';
import 'package:career_path/models/leaf_details.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/taxonomy_db.dart';

/// Career 1 (MCA) links one row per rule; career 2 links only a family row.
const _seed = [
  "INSERT INTO career_nodes VALUES (1, 'mca', 1, NULL, 'MCA', NULL), "
      "(2, 'junior', 1, NULL, 'Junior Engineer', NULL)",
  "INSERT INTO institutes (id, name) VALUES (1, 'IITs'), (2, 'Lab'), "
      "(3, 'Big University'), (4, 'Big University CS Department'), "
      "(5, 'New Private College'), (6, 'Guessed College'), "
      "(7, 'A College Without Courses'), (8, 'Ranked College')",
  'INSERT INTO institute_classification (institute_id, group_code, '
      'is_family_record, listed, parent_institute_id, confidence) VALUES '
      "(1, 'G1', 1, 1, NULL, 'high'), (2, 'G1', 0, 0, NULL, 'high'), "
      "(3, 'G1', 0, 1, NULL, 'high'), (4, 'G1', 0, 1, 3, 'high')",
  'INSERT INTO node_institutes VALUES (1, 1), (1, 2), (1, 4), (1, 5), (1, 6), '
      '(1, 7), (1, 8), (2, 1)',
  'INSERT INTO institute_courses (id, institute_id, name, level) VALUES '
      "(30, 3, 'B.A.', 'UG'), (40, 4, 'MCA', 'PG'), (41, 4, 'M.Tech', 'PG'), "
      "(50, 5, 'MCA', 'PG'), (51, 5, 'MCA (Lateral)', 'PG'), "
      "(60, 6, 'M.Sc', 'PG'), (80, 8, 'MCA', 'PG')",
  'INSERT INTO course_career_nodes VALUES '
      "(40, 1, 'high'), (50, 1, 'medium'), (51, 1, 'high'), (60, 1, 'low'), "
      "(80, 1, 'high')",
  'INSERT INTO institute_rankings (institute_id, system, year, category, rank) '
      "VALUES (8, 'NIRF', 2025, 'Overall', 12)",
];

void main() {
  sqfliteFfiInit();
  late LocalDatabase db;
  late InstituteCatalogService catalog;

  setUp(() async {
    db = await openTaxonomyDb(_seed);
    catalog = InstituteCatalogService(db.getInstituteCatalog, taxonomy: db);
  });
  tearDown(() => db.close());

  Future<LeafDetails> details(int node) async =>
      LeafDetails.fromJson(await db.getNodeDetails(node));

  test('a career lists real institutes, those with a course first', () async {
    final institutes = (await details(1)).institutes;

    // Not listed: 1 (family), 2 (unlisted), 6 (only a low-confidence link).
    // The department (4) counts as its parent (3); 5 is unclassified.
    expect(institutes.map((i) => i.id), [3, 5, 8, 7]);
    expect(institutes.first.name, 'Big University');
    expect(institutes.first.courseIds, [40]);
    expect(institutes[1].courseIds, unorderedEquals([50, 51]));
    expect(institutes.last.courseIds, isEmpty);
  });

  test('a career with only a family row lists nothing', () async {
    expect((await details(2)).institutes, isEmpty);
  });

  test('a database without the course tables lists every linked row', () async {
    await db.db.execute('DROP TABLE course_career_nodes');
    final institutes = (await details(1)).institutes;
    expect(institutes, hasLength(7));
    expect(institutes.every((i) => i.courseIds.isEmpty), isTrue);
  });

  test('cards carry their courses, best rank first', () async {
    final cards = await catalog.careerInstitutes((await details(1)).institutes);

    expect(cards.map((c) => c.listing.instituteId), [8, 3, 5, 7]);
    expect(cards[1].courses.map((c) => c.id), [40]);
    expect(cards.last.courses, isEmpty);
    expect(cards[2].listing.classification, isNull);
  });

  test('opens a parent for a department and no page for a summary', () async {
    await catalog.ensureLoaded();
    expect(catalog.publicInstituteId(4), 3);
    expect(catalog.publicInstituteId(5), 5);
    expect(catalog.publicInstituteId(1), isNull);
    expect(catalog.publicInstituteId(2), isNull);
    expect(catalog.publicInstituteId(999), isNull);
    expect(
      catalog.coursesOf(3).map((c) => c.id),
      unorderedEquals([30, 40, 41]),
    );
    expect(catalog.coursesOf(3).first.verificationStatus, 'verified');
  });

  test('saved bookmarks keep the course ids; old ones still load', () async {
    final saved = (await details(1)).toJson();
    final restored = LeafDetails.fromJson(saved);
    expect(restored.institutes.first.courseIds, [40]);

    expect(
      Institute.fromJson(const {'id': 1, 'name': 'Old'}).courseIds,
      isEmpty,
    );
  });
}
