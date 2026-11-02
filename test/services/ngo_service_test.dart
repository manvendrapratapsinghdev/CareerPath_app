import 'package:career_path/services/ngo_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/fees_db.dart';

const _seed = [
  "INSERT INTO ngos (slug, name, kind, states, source_url, verified_at, confidence) "
      "VALUES ('b-trust', 'B Trust', 'scholarship', 'Rajasthan', 'u', 'd', 'high'), "
      "('a-national', 'A National', 'coaching', NULL, 'u', 'd', 'high')",
  "INSERT INTO ngo_programmes (ngo_id, name, type, source_url, verified_at) VALUES "
      "(1, 'Merit scholarship', 'scholarship', 'u', 'd'), "
      "(1, 'Alumni mentoring', 'mentoring', 'u', 'd'), "
      "(2, 'Free NEET coaching', 'free_coaching', 'u', 'd')",
  'INSERT INTO ngo_programme_career_nodes VALUES (1, 100), (2, 100), (3, 100)',
];

void main() {
  setUpAll(sqfliteFfiInit);

  test('lists NGOs by state and kind', () async {
    final localDb = await openFeesDb([...feesSchema, ..._seed]);
    addTearDown(localDb.close);
    final service = NgoService(localDb);

    expect((await service.ngos()).map((n) => n.slug), ['a-national', 'b-trust']);
    expect((await service.ngos(state: 'Rajasthan')).map((n) => n.slug), [
      'a-national',
      'b-trust',
    ]);
    expect((await service.ngos(state: 'Goa')).map((n) => n.slug), [
      'a-national',
    ]);
    expect((await service.ngos(kind: 'coaching')).single.slug, 'a-national');
  });

  test('loads programmes per NGO and per career node', () async {
    final localDb = await openFeesDb([...feesSchema, ..._seed]);
    addTearDown(localDb.close);
    final service = NgoService(localDb);

    expect((await service.programmesForNgo(1)).map((p) => p.name), [
      'Alumni mentoring',
      'Merit scholarship',
    ]);
    expect((await service.programmesForNode('100')).map((p) => p.name), [
      'Alumni mentoring',
      'Free NEET coaching',
      'Merit scholarship',
    ]);
    expect(
      (await service.scholarshipsForNode('100')).single.name,
      'Merit scholarship',
    );
  });

  test('a non-numeric or unknown node id has no programmes', () async {
    final localDb = await openFeesDb([...feesSchema, ..._seed]);
    addTearDown(localDb.close);
    final service = NgoService(localDb);

    expect(await service.programmesForNode('not-a-number'), isEmpty);
    expect(await service.programmesForNode('999'), isEmpty);
    expect(await service.scholarshipsForNode('999'), isEmpty);
  });

  test('works against a DB without the NGO tables', () async {
    final localDb = await openFeesDb(const []);
    addTearDown(localDb.close);
    final service = NgoService(localDb);

    expect(await service.ngos(), isEmpty);
    expect(await service.programmesForNgo(1), isEmpty);
    expect(await service.programmesForNode('100'), isEmpty);
  });
}
