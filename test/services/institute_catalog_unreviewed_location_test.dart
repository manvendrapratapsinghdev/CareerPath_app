import 'package:career_path/data/local_database.dart';
import 'package:career_path/models/career_node.dart';
import 'package:career_path/models/institute_catalog.dart';
import 'package:career_path/models/stream_model.dart';
import 'package:career_path/services/api_client.dart';
import 'package:career_path/services/career_data_service.dart';
import 'package:career_path/services/local_ai_grounding_service.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:career_path/services/location_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/taxonomy_db.dart';

// Mumbai institutes have a mapped campus; Pune and Goa ones are legacy rows
// (city/state text only), which is the case for 720 of the 951 real rows.
const _seed = [
  "INSERT INTO states VALUES ('IN-DL', 7, 'IN', 'Delhi', 'state', 'north'), "
      "('IN-MH', 27, 'IN', 'Maharashtra', 'state', 'west'), "
      "('IN-GA', 30, 'IN', 'Goa', 'state', 'west'), "
      "('IN-KL', 32, 'IN', 'Kerala', 'state', 'south')",
  "INSERT INTO districts VALUES (1, 'IN-MH', 'Mumbai Suburban'), "
      "(5, 'IN-MH', 'Pune'), (6, 'IN-DL', 'New Delhi')",
  "INSERT INTO places VALUES (10, 1, 'Mumbai', 'city', 0)",
  'INSERT INTO institutes (id, name, city, district, state) VALUES '
      "(1, 'IIT Bombay', 'Mumbai', 'Mumbai Suburban', 'Maharashtra'), "
      "(2, 'Pune Engineering College', 'Pune', NULL, 'Maharashtra'), "
      "(3, 'Pune Law School', 'Pune', NULL, 'Maharashtra'), "
      "(4, 'Goa Institute of Management', 'Panaji', NULL, 'Goa'), "
      "(5, 'Nagpur Medical College', 'Nagpur', NULL, 'Maharashtra'), "
      "(6, 'Mumbai Law Institute', 'Mumbai', 'Mumbai Suburban', 'Maharashtra'), "
      "(7, 'Delhi Arts College', 'New Delhi', NULL, 'Delhi'), "
      "(8, 'Delhi Science College', 'New Delhi', NULL, 'Delhi')",
  "INSERT INTO campuses VALUES (1, 1, NULL, 10, 1, NULL, NULL)",
  // A domain ladder that only knows IIT Bombay, so "engineering colleges in
  // Pune" finds an empty ladder although a Pune engineering college exists.
  "INSERT INTO institution_groups VALUES ('G1', 'National flagship', NULL, 1)",
  "INSERT INTO families VALUES ('iit', 'IITs', 'G1', 'MoE', NULL, NULL, NULL)",
  'INSERT INTO institute_classification (institute_id, group_code, '
      "family_slug, ownership, confidence) VALUES (1, 'G1', 'iit', "
      "'central_govt', 'high')",
  "INSERT INTO domains VALUES ('engineering', 'Engineering', 'degree', "
      "'AICTE', 'JEE Main', 1)",
  "INSERT INTO domain_tiers VALUES ('engineering', 1, 'Flagship', 'G1', "
      "'iit', 'JEE Advanced')",
  "INSERT INTO institute_domain_tiers VALUES (1, 'engineering', 1)",
];

void main() {
  sqfliteFfiInit();

  late LocalDatabase local;
  late InstituteCatalogService catalog;
  late LocalAiGroundingService grounding;
  late LocationService locations;

  setUp(() async {
    local = await openTaxonomyDb(_seed);
    locations = LocationService(
      loadStates: local.getStates,
      loadCities: local.getInstituteCities,
      loadDistricts: local.getDistricts,
      loadPlaces: local.getPlaces,
      loadPlaceAliases: local.getPlaceAliases,
    );
    catalog = InstituteCatalogService(
      local.getInstituteCatalog,
      taxonomy: local,
      locations: locations,
    );
    await catalog.ensureLoaded();
    await catalog.ensureLocationsLoaded();
    grounding = LocalAiGroundingService(
      CareerDataService(ApiClient())..initializeWithData(
        const <StreamModel>[],
        const <String, CareerNode>{},
      ),
      catalog: catalog,
    );
  });

  tearDown(() => local.close());

  test('a district is matched by its stored city, never by state alone', () {
    // Pune is a district here, as in the bundled data; a Nagpur college with
    // no district must not count as being in it just because the state agrees.
    final found = catalog.find('colleges in Pune');
    expect(
      found.hits.map((hit) => hit.record.institute.id),
      isNot(contains(5)),
    );
    expect(found.inPlace, 2);
  });

  test('a city with no mapped campus falls back to the stored city', () {
    final found = catalog.find('colleges in Pune');
    expect(found.place, 'Pune');
    expect(found.hits.map((hit) => hit.record.institute.id).toSet(), {2, 3});
    expect(found.inPlace, 2);
    expect(found.unreviewedLocation, isTrue);
  });

  test('the fallback still applies the subject words', () {
    final found = catalog.find('engineering colleges in Pune');
    expect(found.hits.map((hit) => hit.record.institute.id), [2]);
    expect(found.unreviewedLocation, isTrue);
  });

  test('a named institute is found through its stored city', () {
    final found = catalog.find('Pune Law School');
    expect(found.hits.first.record.institute.id, 3);
  });

  test('a state with no mapped campus falls back to the stored state', () {
    final found = catalog.find('colleges in Goa');
    expect(found.hits.map((hit) => hit.record.institute.id), [4]);
    expect(found.unreviewedLocation, isTrue);
  });

  test('a few mapped campuses do not hide the other colleges there', () {
    final found = catalog.find('colleges in Mumbai');
    expect(found.hits.map((hit) => hit.record.institute.id).toSet(), {1, 6});
    expect(found.inPlace, 2);
    expect(found.unreviewedLocation, isFalse);
  });

  test('a place with no institutes at all stays empty', () {
    final found = catalog.find('colleges in Kerala');
    expect(found.place, 'Kerala');
    expect(found.inPlace, 0);
    expect(found.hits, isEmpty);
    expect(found.unreviewedLocation, isFalse);
  });

  test('describe shows the stored location of an unmapped institute', () {
    final record = catalog.recordById(2)!;
    final text = InstituteCatalogService.describe(record);
    expect(
      text,
      contains(
        'Listed location (from the existing institute record, not reviewed): '
        'Pune, Maharashtra',
      ),
    );
    final mapped = InstituteCatalogService.describe(catalog.recordById(1)!);
    expect(mapped, isNot(contains('not reviewed): ')));
  });

  test(
    'grounding cites unmapped institutes and says their place is unreviewed',
    () async {
      final result = await grounding.retrieve(query: 'colleges in Pune');
      expect(result.text, contains('SOURCE institute:2'));
      expect(result.text, contains('COVERAGE:'));
      expect(result.text, contains('not been reviewed'));
      expect(result.text, isNot(contains('has no institutes in Pune')));
    },
  );

  test('grounding gives no unreviewed note when a campus is mapped', () async {
    final result = await grounding.retrieve(query: 'colleges in Mumbai');
    expect(result.text, contains('IIT Bombay'));
    expect(result.text, isNot(contains('not been reviewed')));
  });

  test('grounding still reports a place that has nothing', () async {
    final result = await grounding.retrieve(query: 'colleges in Kerala');
    expect(result.sources.where((s) => s.sourceType == 'institute'), isEmpty);
    expect(result.text, contains('has no institutes in Kerala'));
  });

  test('a subject nobody matched lists no unreviewed institute', () {
    final found = catalog.find('B.Tech colleges in Goa');
    expect(found.inPlace, 1);
    expect(found.totalInstitutes, 0);
    expect(found.hits, isEmpty);
  });

  test(
    'grounding says none of the institutes there offer that subject',
    () async {
      final result = await grounding.retrieve(query: 'B.Tech colleges in Goa');
      expect(result.sources.where((s) => s.sourceType == 'institute'), isEmpty);
      expect(result.text, contains('no course data there for what was asked'));
    },
  );

  test(
    'an empty domain ladder falls back to the course and name search',
    () async {
      final result = await grounding.retrieve(
        query: 'engineering colleges in Pune',
      );
      expect(result.text, contains('SOURCE institute:2'));
      expect(
        result.text,
        isNot(contains('does not currently list matching institutes')),
      );
    },
  );

  test(
    'an empty domain ladder still reports a gap when nothing matches',
    () async {
      final result = await grounding.retrieve(
        query: 'engineering colleges in Kerala',
      );
      expect(result.sources.where((s) => s.sourceType == 'institute'), isEmpty);
      expect(
        result.text,
        contains('does not currently list matching institutes'),
      );
    },
  );

  test('a place named with two words still lists its institutes', () {
    // "new" is part of the place, not a subject nobody matched.
    final found = catalog.find('colleges in New Delhi');
    expect(found.hits.map((hit) => hit.record.institute.id).toSet(), {7, 8});
  });

  test('a named institute without a campus is found where others have one', () {
    final found = catalog.find('tell me about Mumbai Law Institute');
    expect(found.hits.first.record.institute.id, 6);
  });

  test('a subject nobody matched lists nothing in a mapped place either', () {
    final found = catalog.find('B.Tech colleges in Mumbai');
    expect(found.inPlace, 2);
    expect(found.hits, isEmpty);
  });

  test('a mapped campus decides over the stored city', () {
    // Stored in Mumbai, mapped to a campus in Pune.
    final record = InstituteRecord.fromJson({
      'id': 9,
      'name': 'Moved College',
      'city': 'Mumbai',
      'state': 'Maharashtra',
      'campuses': const [
        {
          'id': 9,
          'institute_id': 9,
          'place_id': 50,
          'place_name': 'Pune',
          'district_lgd': 5,
          'district_name': 'Pune',
          'state_code': 'IN-MH',
          'state_name': 'Maharashtra',
          'is_main': 1,
        },
      ],
    });
    final moved = InstituteCatalogService.withRecords([
      record,
    ], locations: locations);
    expect(moved.find('colleges in Mumbai').hits, isEmpty);
    expect(moved.find('colleges in Maharashtra').hits, hasLength(1));
  });

  test('the institution type is a subject, not a place', () {
    final typed = InstituteCatalogService.withRecords([
      InstituteRecord.fromJson(const {
        'id': 1,
        'name': 'Indian Institute of Technology Madras',
        'city': 'Chennai',
        'institution_type': 'iit',
      }),
      InstituteRecord.fromJson(const {
        'id': 2,
        'name': 'IIT Drone School',
        'city': 'Ropar',
        'institution_type': 'other',
      }),
    ]);
    expect(
      typed.find('iit').hits.map((hit) => hit.record.institute.id).toSet(),
      {1, 2},
    );
  });
}
