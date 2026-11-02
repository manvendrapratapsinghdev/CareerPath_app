import 'package:career_path/data/local_database.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// The fee and NGO tables from tooling/fees_ngos_schema.py, trimmed to the
/// columns the queries read, plus the course table they join.
const feesSchema = [
  'CREATE TABLE institute_courses (id INTEGER PRIMARY KEY, '
      'institute_id INTEGER, name TEXT)',
  'CREATE TABLE course_fees (id INTEGER PRIMARY KEY AUTOINCREMENT, '
      'course_id INTEGER, academic_year TEXT, fee_type TEXT, amount_inr INTEGER, '
      "per TEXT, category TEXT DEFAULT 'all', seat_type TEXT DEFAULT '', "
      "label TEXT DEFAULT '', "
      'source_url TEXT, source_kind TEXT, verified_at TEXT, confidence TEXT, '
      'notes TEXT)',
  'CREATE TABLE institute_fees (id INTEGER PRIMARY KEY AUTOINCREMENT, '
      'institute_id INTEGER, academic_year TEXT, fee_type TEXT, '
      "amount_inr INTEGER, per TEXT, label TEXT DEFAULT '', source_url TEXT, "
      'source_kind TEXT, verified_at TEXT, confidence TEXT, notes TEXT)',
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

/// A fresh in-memory database with [statements] applied, wrapped in a
/// [LocalDatabase]. Call [sqfliteFfiInit] once per test file, and close the
/// result when done.
Future<LocalDatabase> openFeesDb(List<String> statements) async {
  final database = await databaseFactoryFfi.openDatabase(
    inMemoryDatabasePath,
    options: OpenDatabaseOptions(singleInstance: false),
  );
  for (final sql in statements) {
    await database.execute(sql);
  }
  return LocalDatabase.withDatabase(database);
}
