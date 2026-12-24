import 'dart:io';

import 'package:career_path/data/bookmark_repository.dart';
import 'package:career_path/data/local_database.dart';
import 'package:career_path/models/career_node.dart';
import 'package:career_path/models/stream_model.dart';
import 'package:career_path/screens/institute_detail_screen.dart';
import 'package:career_path/screens/resource_list_screen.dart';
import 'package:career_path/screens/search_screen.dart';
import 'package:career_path/services/api_client.dart';
import 'package:career_path/services/bookmark_service.dart';
import 'package:career_path/services/career_data_service.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:career_path/services/location_service.dart';
import 'package:career_path/widgets/institute_listing_card.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/app_wrapper.dart';

void main() {
  sqfliteFfiInit();
  late Directory tmp;
  late LocalDatabase db;
  late InstituteCatalogService catalog;
  late SearchScreen screen;

  // The bundled database: which rows a search reaches is what matters here.
  setUpAll(() async {
    tmp = await Directory.systemTemp.createTemp('career_path_db');
    final copy = await File(
      'assets/data/career_path.db',
    ).copy('${tmp.path}/career_path.db');
    db = LocalDatabase.withDatabase(
      await databaseFactoryFfi.openDatabase(
        copy.path,
        options: OpenDatabaseOptions(readOnly: true, singleInstance: false),
      ),
    );
    catalog = InstituteCatalogService(
      db.getInstituteCatalog,
      taxonomy: db,
      locations: LocationService(
        loadStates: db.getStates,
        loadCities: db.getInstituteCities,
        loadDistricts: db.getDistricts,
        loadPlaces: db.getPlaces,
        loadPlaceAliases: db.getPlaceAliases,
      ),
    );
    await catalog.ensureLocationsLoaded();
    await catalog.displayInfo(1);
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    screen = SearchScreen(
      careerDataService: CareerDataService(ApiClient())
        ..initializeWithData(const <StreamModel>[], {
          'eng': CareerNode(id: 'eng', name: 'Engineering', childIds: const []),
        }),
      bookmarkService: BookmarkService(BookmarkRepository(prefs)),
      instituteCatalog: catalog,
    );
  });

  // A cached asset never completes in the next test's fake clock.
  setUp(rootBundle.clear);

  tearDownAll(() async {
    await db.close();
    await tmp.delete(recursive: true);
  });

  Future<void> search(WidgetTester tester, String text) async {
    await tester.enterText(find.byType(TextField), text);
    await tester.pump(const Duration(milliseconds: 350));
    await pumpLoaded(tester);
  }

  List<InstituteListing> shown(WidgetTester tester) => [
    for (final card in tester.widgetList<InstituteListingCard>(
      find.byType(InstituteListingCard),
    ))
      card.listing,
  ];

  testWidgets('a name with no career still lists its institutes', (
    tester,
  ) async {
    await pumpApp(tester, screen, size: const Size(400, 2000));
    await search(tester, 'bharati');
    expect(find.text('Institutes'), findsOneWidget);
    expect(shown(tester), isNotEmpty);
    expect(
      shown(tester).every((l) => l.name.toLowerCase().contains('bharati')),
      isTrue,
    );
    expect(find.text('No results'), findsNothing);

    await tester.tap(find.byType(InstituteListingCard).first);
    await pumpLoaded(tester);
    expect(find.byType(InstituteDetailScreen), findsOneWidget);
  });

  for (final (query, name) in const [
    ('iit', 'Indian Institute of Technology'),
    ('nit', 'National Institute of Technology'),
    ('aiims', 'All India Institute of Medical Sciences'),
  ]) {
    testWidgets('"$query" lists the real ones first, each once', (
      tester,
    ) async {
      await pumpApp(tester, screen, size: const Size(400, 6000));
      await search(tester, query);
      expect(shown(tester), hasLength(5));
      for (final listing in shown(tester)) {
        expect(listing.name, contains(name));
      }

      await tester.tap(find.text('Show more'));
      await pumpLoaded(tester);
      expect(find.byType(ResourceListScreen<InstituteListing>), findsOneWidget);
      final all = shown(tester);
      expect(all.length, inInclusiveRange(6, 20));
      expect(all.map((l) => l.instituteId).toSet(), hasLength(all.length));
      for (final listing in all) {
        final row = listing.classification;
        expect(row?.isFamilyRecord, isNot(true), reason: listing.name);
        expect(row?.listed, isNot(false), reason: listing.name);
        expect(row?.parentInstituteId, isNull, reason: listing.name);
      }
    });
  }

  testWidgets('a ranked subject starts with its best college', (tester) async {
    await pumpApp(tester, screen, size: const Size(400, 3000));
    await search(tester, 'engineering colleges in delhi');
    expect(shown(tester).first.name, endsWith('Technology Delhi'));
  });

  testWidgets('results of an older search never show under a newer one', (
    tester,
  ) async {
    await pumpApp(tester, screen, size: const Size(400, 3000));
    await tester.enterText(find.byType(TextField), 'iit');
    await tester.pump(const Duration(milliseconds: 310));
    await tester.enterText(find.byType(TextField), 'qqqq');
    for (var turn = 0; turn < 40; turn++) {
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 2)),
      );
      await tester.pump();
    }
    expect(shown(tester), isEmpty);
    await search(tester, 'qqqq');
    expect(find.text('No results'), findsOneWidget);
  });

  testWidgets('careers come first; nothing found and cleared say so', (
    tester,
  ) async {
    await pumpApp(tester, screen, size: const Size(400, 2000));
    await search(tester, 'engineering');
    expect(
      tester.getTopLeft(find.text('Engineering')).dy,
      lessThan(tester.getTopLeft(find.text('Institutes')).dy),
    );

    await tester.enterText(find.byType(TextField), 'qqqq');
    await tester.pump();
    expect(find.text('No results'), findsNothing);
    await search(tester, 'qqqq');
    expect(find.text('No results'), findsOneWidget);

    await tester.tap(find.byIcon(Icons.close_rounded));
    await pumpLoaded(tester);
    expect(find.text('Search careers'), findsOneWidget);
  });

  testWidgets('fits large text, dark mode and other languages', (tester) async {
    for (final layout in strictLayouts) {
      await pumpApp(
        tester,
        screen,
        language: layout.language,
        dark: layout.dark,
        textScale: layout.textScale,
        size: const Size(360, 800),
      );
      await search(tester, 'iit');
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    }
  });
}
