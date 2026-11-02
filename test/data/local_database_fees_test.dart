import 'package:career_path/data/local_database.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// The fee and NGO tables from tooling/fees_ngos_schema.py, trimmed to the
/// columns the queries read, plus the course table they join.
const _schema = [
  'CREATE TABLE institute_courses (id INTEGER PRIMARY KEY, '
      'institute_id INTEGER, name TEXT)',
  'CREATE TABLE course_fees (id INTEGER PRIMARY KEY AUTOINCREMENT, '
      'course_id INTEGER, academic_year TEXT, fee_type TEXT, amount_inr INTEGER, '
      "per TEXT, category TEXT DEFAULT 'all', seat_type TEXT DEFAULT '', "
      'source_url TEXT, source_kind TEXT, verified_at TEXT, confidence TEXT, '
      'notes TEXT)',
  'CREATE TABLE institute_fees (id INTEGER PRIMARY KEY AUTOINCREMENT, '
      'institute_id INTEGER, academic_year TEXT, fee_type TEXT, '
      'amount_inr INTEGER, per TEXT, source_url TEXT, source_kind TEXT, '
      'verified_at TEXT, confidence TEXT, notes TEXT)',
  'CREATE TABLE ngos (id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT, '
      'name TEXT, kind TEXT, registration_id TEXT, website TEXT, states TEXT, '
      'description TEXT, source_url TEXT, verified_at TEXT, confidence TEXT)',
  'CREATE TABLE ngo_programmes (id INTEGER PRIMARY KEY AUTOINCREMENT, '
      'ngo_id INTEGER, name TEXT, type TEXT, education_level TEXT, '
      'eligibility TEXT, benefit TEXT, amount_inr INTEGER, '
      'application_url TEXT, deadline_text TEXT, states TEXT, source_url TEXT, '
      'verified_at TEXT)',
  'CREATE TABLE ngo_programme_career_nodes (programme_id INTEGER, '
      'node_id INTEGER, PRIMARY KEY (programme_id, node_id))',
];

const _seed = [
  "INSERT INTO institute_courses VALUES (1, 10, 'B.Tech'), (2, 10, 'M.Tech'), "
      "(3, 11, 'MBBS')",
  // Course 1: two years; the newer year has a general and an SC fee.
  "INSERT INTO course_fees (course_id, academic_year, fee_type, amount_inr, per, "
      "category, source_url, source_kind, verified_at, confidence) VALUES "
      "(1, '2024-25', 'tuition', 100000, 'year', 'all', 'u', 'institute', 'd', 'high'), "
      "(1, '2025-26', 'tuition', 110000, 'year', 'general', 'u', 'institute', 'd', 'high'), "
      "(1, '2025-26', 'tuition', 0, 'year', 'sc', 'u', 'institute', 'd', 'high'), "
      "(2, '2025-26', 'tuition', 150000, 'year', 'all', 'u', 'institute', 'd', 'high'), "
      "(3, '2025-26', 'programme_total', 600000, 'programme', 'all', 'u', 'regulator', 'd', 'high')",
  "INSERT INTO institute_fees (institute_id, academic_year, fee_type, amount_inr, "
      "per, source_url, source_kind, verified_at, confidence) VALUES "
      "(10, '2025-26', 'hostel', 3000, 'month', 'u', 'institute', 'd', 'medium'), "
      "(10, '2024-25', 'hostel', 2800, 'month', 'u', 'institute', 'd', 'medium')",
  "INSERT INTO ngos (slug, name, kind, states, source_url, verified_at, confidence) "
      "VALUES ('b-trust', 'B Trust', 'scholarship', 'Rajasthan, Madhya Pradesh', 'u', 'd', 'high'), "
      "('a-national', 'A National', 'coaching', NULL, 'u', 'd', 'high'), "
      "('c-up', 'C UP', 'scholarship', 'Uttar Pradesh', 'u', 'd', 'high')",
  "INSERT INTO ngo_programmes (ngo_id, name, type, source_url, verified_at) VALUES "
      "(1, 'Merit scholarship', 'scholarship', 'u', 'd'), "
      "(1, 'Alumni mentoring', 'mentoring', 'u', 'd'), "
      "(2, 'Free NEET coaching', 'free_coaching', 'u', 'd')",
  'INSERT INTO ngo_programme_career_nodes VALUES (1, 100), (3, 100), (3, 200)',
];

Future<LocalDatabase> _open(List<String> statements) async {
  final database = await databaseFactoryFfi.openDatabase(
    inMemoryDatabasePath,
    options: OpenDatabaseOptions(singleInstance: false),
  );
  for (final sql in statements) {
    await database.execute(sql);
  }
  return LocalDatabase.withDatabase(database);
}

void main() {
  setUpAll(sqfliteFfiInit);

  group('with the fee and NGO tables', () {
    late LocalDatabase localDb;

    setUp(() async => localDb = await _open([..._schema, ..._seed]));
    tearDown(() => localDb.close());

    test('getCourseFees lists a course newest year first', () async {
      final fees = await localDb.getCourseFees(1);
      expect(fees.map((f) => '${f.academicYear} ${f.category}'), [
        '2025-26 general',
        '2025-26 sc',
        '2024-25 all',
      ]);
      expect(fees.first.label, '₹1,10,000 per year');
    });

    test('getCourseFees is empty for a course with no fees', () async {
      expect(await localDb.getCourseFees(999), isEmpty);
    });

    test('getCourseFeesForInstitute joins through the institute', () async {
      final all = await localDb.getCourseFeesForInstitute(10);
      expect(all.map((f) => f.courseId).toSet(), {1, 2});
      expect(all, hasLength(4));

      final latest = await localDb.getCourseFeesForInstitute(
        10,
        latestYearOnly: true,
      );
      expect(latest.map((f) => f.academicYear).toSet(), {'2025-26'});
      expect(latest, hasLength(3));

      expect(await localDb.getCourseFeesForInstitute(11), hasLength(1));
      expect(await localDb.getCourseFeesForInstitute(12), isEmpty);
    });

    test('getInstituteFees lists hostel fees newest year first', () async {
      final fees = await localDb.getInstituteFees(10);
      expect(fees.map((f) => f.amountInr), [3000, 2800]);
      expect(await localDb.getInstituteFees(11), isEmpty);
    });

    test('getNgos orders by name and filters by kind', () async {
      expect((await localDb.getNgos()).map((n) => n.name), [
        'A National',
        'B Trust',
        'C UP',
      ]);
      expect(
        (await localDb.getNgos(kind: 'scholarship')).map((n) => n.slug),
        ['b-trust', 'c-up'],
      );
    });

    test('getNgos by state keeps that state and national NGOs', () async {
      expect((await localDb.getNgos(state: 'Rajasthan')).map((n) => n.slug), [
        'a-national',
        'b-trust',
      ]);
      // Case-insensitive, and a state matches whole names only.
      expect(
        (await localDb.getNgos(state: 'madhya pradesh')).map((n) => n.slug),
        ['a-national', 'b-trust'],
      );
      expect((await localDb.getNgos(state: 'Pradesh')).map((n) => n.slug), [
        'a-national',
      ]);
      expect(
        (await localDb.getNgos(state: 'Rajasthan', kind: 'coaching')).map(
          (n) => n.slug,
        ),
        ['a-national'],
      );
    });

    test('programmes load per NGO and per career node', () async {
      expect((await localDb.getNgoProgrammes(1)).map((p) => p.name), [
        'Alumni mentoring',
        'Merit scholarship',
      ]);
      expect(await localDb.getNgoProgrammes(3), isEmpty);

      expect((await localDb.getNgoProgrammesForNode(100)).map((p) => p.name), [
        'Free NEET coaching',
        'Merit scholarship',
      ]);
      expect((await localDb.getNgoProgrammesForNode(200)).single.name,
          'Free NEET coaching');
      expect(await localDb.getNgoProgrammesForNode(300), isEmpty);
    });
  });

  test('every query is empty when the tables are not in the DB', () async {
    final localDb = await _open(const []);
    addTearDown(localDb.close);

    expect(await localDb.getCourseFees(1), isEmpty);
    expect(await localDb.getCourseFeesForInstitute(10), isEmpty);
    expect(await localDb.getInstituteFees(10), isEmpty);
    expect(await localDb.getNgos(), isEmpty);
    expect(await localDb.getNgos(state: 'Rajasthan'), isEmpty);
    expect(await localDb.getNgoProgrammes(1), isEmpty);
    expect(await localDb.getNgoProgrammesForNode(100), isEmpty);
  });
}
