import 'package:career_path/data/local_database.dart';
import 'package:career_path/l10n/app_localizations.dart';
import 'package:career_path/models/institute_location_filter.dart';
import 'package:career_path/screens/institute_detail_screen.dart';
import 'package:career_path/screens/institute_ladder_screen.dart';
import 'package:career_path/screens/institute_location_filter_sheet.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:career_path/services/location_service.dart';
import 'package:career_path/services/route_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/app_wrapper.dart';
import '../support/taxonomy_db.dart';

const _seed = [
  "INSERT INTO states VALUES ('IN-MH', 27, 'IN', 'Maharashtra', 'state', 'west')",
  "INSERT INTO districts VALUES (1, 'IN-MH', 'Mumbai Suburban')",
  "INSERT INTO places VALUES (10, 1, 'Mumbai', 'city', 0)",
  "INSERT INTO institutes (id, name, city, district, state) "
      "VALUES (1, 'IIT Bombay', 'Mumbai', 'Mumbai Suburban', 'Maharashtra')",
  "INSERT INTO institution_groups VALUES ('G1', 'National flagship', NULL, 1)",
  "INSERT INTO families VALUES ('iit', 'Indian Institutes of Technology', 'G1', 'MoE', NULL, 23, '2026-10-01')",
  'INSERT INTO institute_classification (institute_id, group_code, family_slug, '
      'ownership, confidence) VALUES (1, \'G1\', \'iit\', \'central_govt\', \'high\')',
  "INSERT INTO institute_rankings (institute_id, system, year, category, rank, source_url) "
      "VALUES (1, 'NIRF', 2025, 'Engineering', 3, 'https://www.nirfindia.org/')",
  "INSERT INTO domains VALUES ('engineering', 'Engineering', 'degree', 'AICTE', 'JEE Main', 1), "
      "('ca_cma_cs', 'CA / CMA / CS', 'professional_body', 'ICAI, ICMAI, ICSI', 'Foundation, Executive', 10)",
  "INSERT INTO domain_tiers VALUES ('engineering', 1, 'Institutes of National Importance', 'G1', 'iit', 'JEE Advanced')",
  "INSERT INTO institute_domain_tiers VALUES (1, 'engineering', 1)",
  "INSERT INTO campuses VALUES (1, 1, NULL, 10, 1, NULL, NULL)",
];

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  sqfliteFfiInit();

  late LocalDatabase local;
  late InstituteCatalogService catalog;
  late LocationService locations;
  late RouteService routes;
  late SharedPreferences prefs;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    prefs = await SharedPreferences.getInstance();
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
    routes = RouteService(local);
  });

  tearDown(() => local.close());

  Future<void> pumpUntilFound(WidgetTester tester, Finder finder) async {
    for (var i = 0; i < 30; i++) {
      if (finder.evaluate().isNotEmpty) return;
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 50)),
      );
      await tester.pump();
    }
  }

  testWidgets('engineering domain opens its ranked ladder and filters', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: InstituteLadderScreen(
          domainSlug: 'engineering',
          catalog: catalog,
          locations: locations,
          routes: routes,
          prefs: prefs,
        ),
      ),
    );
    await pumpUntilFound(tester, find.byKey(const Key('ladder-overview')));
    await tester.pumpAndSettle();

    expect(find.text('College ladder'), findsOneWidget);
    expect(find.text('Engineering'), findsOneWidget);
    expect(find.text('Institutes of National Importance'), findsOneWidget);
    expect(find.text('IIT Bombay'), findsOneWidget);
    expect(find.text('#3'), findsOneWidget);
    expect(find.text('NIRF 2025 Engineering'), findsOneWidget);
    // Said once for the list, not on every college.
    expect(find.textContaining('not independently verified'), findsOneWidget);

    await tester.tap(find.byKey(const Key('ladder-state')));
    await pumpLoaded(tester);
    await tester.tap(find.byKey(const Key('state-IN-MH')));
    await pumpLoaded(tester);
    expect(find.text('Maharashtra'), findsOneWidget);
    expect(
      prefs.getString(instituteLocationPreferenceKey),
      contains('Maharashtra'),
    );

    await tester.tap(find.byKey(const Key('ladder-group')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('ladder-group-option-G1')));
    await pumpLoaded(tester);
    expect(find.text('National flagship'), findsOneWidget);
    expect(find.byKey(const Key('institute-card-1')), findsOneWidget);

    await tester.tap(find.byTooltip('Show all India'));
    await pumpLoaded(tester);
    expect(find.text('All India'), findsOneWidget);
    expect(find.text('National flagship'), findsOneWidget);
  });

  group('a long ladder', () {
    setUp(() async {
      await local.close();
      local = await openTaxonomyDb([
        ..._seed,
        "INSERT INTO domain_tiers VALUES ('engineering', 2, 'State public universities', 'G4', NULL, NULL)",
        "INSERT INTO institution_groups VALUES ('G4', 'State', NULL, 4)",
        for (var id = 11; id <= 16; id++) ...[
          "INSERT INTO institutes (id, name, city, state) VALUES ($id, 'State College $id', 'Pune', 'Maharashtra')",
          "INSERT INTO institute_classification (institute_id, group_code, ownership, confidence) VALUES ($id, 'G4', 'state_govt', 'high')",
          "INSERT INTO institute_domain_tiers VALUES ($id, 'engineering', 2)",
        ],
      ]);
      locations = LocationService(
        loadStates: local.getStates,
        loadCities: local.getInstituteCities,
      );
      catalog = InstituteCatalogService(
        local.getInstituteCatalog,
        taxonomy: local,
        locations: locations,
      );
      routes = RouteService(local);
    });

    InstituteLadderScreen ladder() => InstituteLadderScreen(
      domainSlug: 'engineering',
      catalog: catalog,
      locations: locations,
      routes: routes,
      prefs: prefs,
    );

    testWidgets('shows the first three of a step, then all with search', (
      tester,
    ) async {
      await pumpApp(tester, ladder());
      await pumpLoaded(tester);
      expect(find.textContaining('State College'), findsNWidgets(3));
      await tester.tap(find.text('Show all 6'));
      await pumpLoaded(tester);
      expect(find.textContaining('State College'), findsNWidgets(6));
      await tester.enterText(
        find.byKey(const Key('resource-list-search')),
        '14',
      );
      await tester.pumpAndSettle();
      expect(find.textContaining('State College'), findsOneWidget);
    });

    testWidgets('a step chosen on its own is shown whole', (tester) async {
      await pumpApp(tester, ladder());
      await pumpLoaded(tester);
      await tester.tap(find.byKey(const Key('ladder-group')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('ladder-group-option-G4')));
      await pumpLoaded(tester);
      expect(find.textContaining('State College'), findsNWidgets(6));
      expect(find.textContaining('Show all'), findsNothing);
    });

    for (final layout in strictLayouts) {
      testWidgets('fits 360 dp in $layout', (tester) async {
        await pumpApp(
          tester,
          ladder(),
          language: layout.language,
          dark: layout.dark,
          textScale: layout.textScale,
          size: const Size(360, 640),
        );
        await pumpLoaded(tester);
        await tester.scrollUntilVisible(
          find.byKey(const Key('ladder-all-2')),
          200,
          scrollable: find.byType(Scrollable).last,
        );
        await tester.tap(find.byKey(const Key('ladder-group')));
        await tester.pumpAndSettle();
        expect(
          find.byKey(const Key('ladder-group-option-G1')).hitTestable(),
          findsOneWidget,
        );
      });
    }
  });

  testWidgets('a card opens the institute page', (tester) async {
    await pumpApp(
      tester,
      InstituteLadderScreen(
        domainSlug: 'engineering',
        catalog: catalog,
        locations: locations,
        routes: routes,
        prefs: prefs,
      ),
    );
    await pumpUntilFound(tester, find.byKey(const Key('institute-card-1')));
    await tester.tap(find.byKey(const Key('institute-card-1')));
    await pumpLoaded(tester);
    expect(find.byType(InstituteDetailScreen), findsOneWidget);
  });

  testWidgets('a state with no college offers all India', (tester) async {
    await prefs.setString(
      instituteLocationPreferenceKey,
      const InstituteLocationFilter(
        stateCode: 'IN-GA',
        stateName: 'Goa',
      ).encode(),
    );
    await pumpApp(
      tester,
      InstituteLadderScreen(
        domainSlug: 'engineering',
        catalog: catalog,
        locations: locations,
        routes: routes,
        prefs: prefs,
      ),
    );
    await pumpUntilFound(tester, find.text('No institutes listed in Goa'));
    expect(find.text('1 college is listed in another state.'), findsOneWidget);
    await tester.tap(find.text('Show all India'));
    await pumpUntilFound(tester, find.byKey(const Key('institute-card-1')));
    expect(find.byKey(const Key('institute-card-1')), findsOneWidget);
  });

  testWidgets(
    'professional body domain shows route steps, not a college ladder',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: InstituteLadderScreen(
            domainSlug: 'ca_cma_cs',
            catalog: catalog,
            locations: locations,
            routes: routes,
            prefs: prefs,
          ),
        ),
      );
      await pumpUntilFound(tester, find.text('Steps and entry routes'));

      expect(find.text('Steps and entry routes'), findsOneWidget);
      expect(find.text('Choose the professional body'), findsOneWidget);
      expect(find.text('ICAI · ICMAI · ICSI'), findsOneWidget);
      expect(find.text('Foundation · Executive'), findsOneWidget);
      expect(
        find.textContaining('alternatives, not consecutive'),
        findsOneWidget,
      );
      expect(find.text('College ladder'), findsNothing);
    },
  );
}
