import 'package:career_path/data/local_data_source.dart';
import 'package:career_path/data/local_database.dart';
import 'package:career_path/models/breadcrumb_entry.dart';
import 'package:career_path/models/institute_location_filter.dart';
import 'package:career_path/screens/institute_detail_screen.dart';
import 'package:career_path/screens/institute_location_filter_sheet.dart';
import 'package:career_path/screens/sub_option_screen.dart';
import 'package:career_path/services/career_data_service.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:career_path/services/location_service.dart';
import 'package:career_path/services/route_service.dart';
import 'package:career_path/widgets/institute_listing_card.dart';
import 'package:career_path/widgets/resource_tiles.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/app_wrapper.dart';
import '../support/taxonomy_db.dart';

const _seed = [
  'CREATE TABLE streams (id INTEGER PRIMARY KEY, slug TEXT, name TEXT, '
      'intro TEXT)',
  "INSERT INTO streams VALUES (1, 'science', 'Science', NULL)",
  "INSERT INTO career_nodes VALUES (1, 'bca', 1, NULL, 'BCA', NULL), "
      "(2, 'mca', 1, 1, 'MCA', NULL), "
      "(3, 'junior_engineer', 1, 1, 'Junior Engineer', NULL), "
      "(4, 'officer', 1, 1, 'Army Officer', NULL)",
  "INSERT INTO states VALUES ('IN-MH', 27, 'IN', 'Maharashtra', 'state', 'west'), "
      "('IN-KA', 29, 'IN', 'Karnataka', 'state', 'south'), "
      "('IN-KL', 32, 'IN', 'Kerala', 'state', 'south'), "
      "('IN-GA', 30, 'IN', 'Goa', 'state', 'west')",
  "INSERT INTO institutes (id, name, city, state) VALUES "
      "(1, 'Alpha University', 'Pune', 'Maharashtra'), "
      "(2, 'Beta College', 'Mysuru', 'Karnataka'), "
      "(3, 'Aaa Academy', 'Mysuru', 'Karnataka'), "
      "(5, 'Beta College Goa Campus', 'Panaji', 'Goa'), "
      "(9, 'NITs', NULL, NULL)",
  "INSERT INTO institution_groups VALUES ('G1', 'State', NULL, 1)",
  'INSERT INTO institute_classification (institute_id, group_code, '
      "is_family_record, confidence) VALUES (9, 'G1', 1, 'high')",
  'INSERT INTO institute_classification (institute_id, group_code, '
      "parent_institute_id, confidence) VALUES (5, 'G1', 2, 'high')",
  'INSERT INTO node_institutes VALUES (1, 1), (1, 2), (2, 1), (2, 2), (2, 3), '
      '(3, 9), (4, 3)',
  'INSERT INTO institute_courses (id, institute_id, name, level) VALUES '
      "(1, 1, 'MCA', 'PG'), (2, 1, 'MCA Data Science', 'PG'), "
      "(3, 2, 'Diploma in Computing', 'Diploma'), (4, 1, 'BCA', 'UG')",
  'INSERT INTO course_career_nodes (course_id, node_id) VALUES '
      '(1, 2), (2, 2), (3, 2), (4, 1)',
];

void main() {
  sqfliteFfiInit();
  late LocalDatabase db;
  late CareerDataService careers;
  late InstituteCatalogService catalog;
  late LocationService locations;
  late SharedPreferences prefs;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    prefs = await SharedPreferences.getInstance();
    db = await openTaxonomyDb(_seed);
    careers = CareerDataService(LocalDataSource(db));
    await careers.ensureInitialized();
    locations = LocationService(
      loadStates: db.getStates,
      loadCities: db.getInstituteCities,
    );
    catalog = InstituteCatalogService(
      db.getInstituteCatalog,
      taxonomy: db,
      locations: locations,
    );
    await catalog.displayInfo(1);
    await locations.ensureLoaded();
  });
  tearDown(() => db.close());

  Future<void> openCareer(
    WidgetTester tester,
    String slug, {
    String language = 'en',
    bool dark = false,
    double textScale = 1,
    bool withCatalog = true,
  }) async {
    await pumpApp(
      tester,
      SubOptionScreen(
        careerDataService: careers,
        instituteCatalog: withCatalog ? catalog : null,
        locationService: locations,
        routeService: RouteService(db),
        prefs: prefs,
        nodeId: slug,
        breadcrumbs: [BreadcrumbEntry(nodeId: slug, label: slug)],
      ),
      language: language,
      dark: dark,
      textScale: textScale,
      size: const Size(360, 740),
    );
    await pumpLoaded(tester);
  }

  Future<void> openList(WidgetTester tester) async {
    await tester.tap(find.byType(ResourceSection).at(1));
    await pumpLoaded(tester);
  }

  Future<void> saveState(String code, String name) => prefs.setString(
    instituteLocationPreferenceKey,
    InstituteLocationFilter(stateCode: code, stateName: name).encode(),
  );

  testWidgets('an endpoint counts and lists the same institutes', (
    tester,
  ) async {
    await openCareer(tester, 'mca');
    expect(find.text('3 institutes · 3 courses'), findsOneWidget);
    await openList(tester);

    expect(find.text('3 institutes'), findsOneWidget);
    expect(find.text('With course details (2)'), findsOneWidget);
    expect(find.text('2 courses for this career'), findsOneWidget);
    expect(find.text('1 course for this career'), findsOneWidget);
    expect(find.textContaining('not independently verified'), findsOneWidget);
    await tester.dragUntilVisible(
      find.text('Aaa Academy'),
      find.byKey(const Key('career-institutes-list')),
      const Offset(0, -200),
    );
    expect(
      find.text('No course listed for this career yet (1)'),
      findsOneWidget,
    );
    expect(find.textContaining('0 courses'), findsNothing);
  });

  testWidgets('a card opens the institute with this career\'s courses', (
    tester,
  ) async {
    await openCareer(tester, 'mca');
    await openList(tester);
    await tester.tap(find.text('Alpha University'));
    await pumpLoaded(tester);
    expect(find.byType(InstituteDetailScreen), findsOneWidget);
    await tester.scrollUntilVisible(find.text('For MCA (2)'), 100);
    await tester.scrollUntilVisible(find.text('All courses (3)'), 100);
  });

  testWidgets('a page with sub-options has the card and its options', (
    tester,
  ) async {
    await openCareer(tester, 'bca');
    expect(find.text('2 institutes · 1 course'), findsOneWidget);
    expect(find.text('MCA'), findsOneWidget);
    expect(find.text('Junior Engineer'), findsOneWidget);
    await tester.tap(find.text('Institutes and courses'));
    await pumpLoaded(tester);
    expect(find.byType(InstituteListingCard), findsNWidgets(2));
  });

  testWidgets('no card when only a family summary is linked', (tester) async {
    await openCareer(tester, 'junior_engineer');
    expect(find.text('Job Sectors'), findsOneWidget);
    expect(find.text('Institutes and courses'), findsNothing);
  });

  testWidgets('one institute and no courses reads "1 institute"', (
    tester,
  ) async {
    await openCareer(tester, 'officer');
    expect(find.text('1 institute'), findsOneWidget);
  });

  testWidgets('the ladder\'s saved state filters the list until removed', (
    tester,
  ) async {
    await saveState('IN-MH', 'Maharashtra');
    await openCareer(tester, 'mca');
    expect(find.text('3 institutes · 3 courses'), findsOneWidget);
    await openList(tester);
    expect(find.text('1 of 3 institutes'), findsOneWidget);
    expect(find.text('State: Maharashtra'), findsOneWidget);
    expect(find.byType(InstituteListingCard), findsOneWidget);

    await tester.tap(find.byTooltip('Show all India'));
    await pumpLoaded(tester);
    expect(find.text('3 institutes'), findsOneWidget);
    expect(
      InstituteLocationFilter.decode(
        prefs.getString(instituteLocationPreferenceKey),
      ).isAllIndia,
      isTrue,
    );
  });

  testWidgets('choosing a state filters the list and saves it', (tester) async {
    await openCareer(tester, 'mca');
    await openList(tester);
    await tester.tap(find.byKey(const Key('career-institutes-state')));
    await pumpLoaded(tester);
    await tester.tap(find.byKey(const Key('ladder-location-IN-KA')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('ladder-location-apply')));
    await pumpLoaded(tester);
    expect(find.text('2 of 3 institutes'), findsOneWidget);
    expect(
      prefs.getString(instituteLocationPreferenceKey),
      contains('Karnataka'),
    );
  });

  testWidgets('Apply stays in view when the state list needs scrolling', (
    tester,
  ) async {
    await openCareer(tester, 'mca');
    await openList(tester);
    tester.view.physicalSize = Size(390, 400) * tester.view.devicePixelRatio;
    addTearDown(tester.view.resetPhysicalSize);
    await tester.tap(find.byKey(const Key('career-institutes-state')));
    await pumpLoaded(tester);
    final list = tester.state<ScrollableState>(
      find.byType(Scrollable).hitTestable().first,
    );
    expect(list.position.maxScrollExtent, greaterThan(0));
    expect(
      find.byKey(const Key('ladder-location-apply')).hitTestable(),
      findsOneWidget,
    );
  });

  testWidgets('a department in the chosen state brings in its institute', (
    tester,
  ) async {
    await saveState('IN-GA', 'Goa');
    await openCareer(tester, 'mca');
    await openList(tester);
    expect(find.text('Beta College'), findsOneWidget);
    expect(find.text('Alpha University'), findsNothing);
  });

  testWidgets('a state with none says so and offers all India', (tester) async {
    await saveState('IN-KL', 'Kerala');
    await openCareer(tester, 'mca');
    await openList(tester);
    expect(find.text('No institutes listed in Kerala'), findsOneWidget);
    expect(find.textContaining('3 institutes for this career'), findsOneWidget);
    await tester.tap(find.text('Show all India'));
    await pumpLoaded(tester);
    expect(find.text('3 institutes'), findsOneWidget);
  });

  testWidgets('search finds names and courses; clearing resets every filter', (
    tester,
  ) async {
    await saveState('IN-KA', 'Karnataka');
    await openCareer(tester, 'mca');
    await openList(tester);
    final search = find.byKey(const Key('career-institutes-search'));
    await tester.enterText(search, 'computing beta');
    await tester.pumpAndSettle();
    expect(find.text('1 of 3 institutes'), findsOneWidget);
    await tester.enterText(search, 'data science');
    await tester.pumpAndSettle();
    expect(find.byType(InstituteListingCard), findsNothing);
    await tester.tap(find.text('Clear filters'));
    await pumpLoaded(tester);
    expect(find.text('3 institutes'), findsOneWidget);
    expect(find.text('data science'), findsNothing);
  });

  testWidgets('study level offers only the levels present', (tester) async {
    await openCareer(tester, 'mca');
    await openList(tester);
    await tester.tap(find.byKey(const Key('career-institutes-level')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('career-institutes-level-ug')), findsNothing);
    await tester.tap(find.byKey(const Key('career-institutes-level-diploma')));
    await tester.pumpAndSettle();
    expect(find.text('1 of 3 institutes'), findsOneWidget);
    expect(find.text('Study level (1)'), findsOneWidget);
    await tester.tap(find.byKey(const Key('career-institutes-level-pg')));
    await tester.pumpAndSettle();
    expect(find.text('2 of 3 institutes'), findsOneWidget);
  });

  testWidgets('without a catalog the plain list still opens', (tester) async {
    await openCareer(tester, 'mca', withCatalog: false);
    await openList(tester);
    expect(find.byType(InstituteTile), findsNWidgets(3));
  });

  for (final layout in strictLayouts) {
    testWidgets('career page and list fit 360 dp in $layout', (tester) async {
      await saveState('IN-MH', 'Maharashtra');
      await openCareer(
        tester,
        'mca',
        language: layout.language,
        dark: layout.dark,
        textScale: layout.textScale,
      );
      await tester.ensureVisible(find.byType(ResourceSection).at(1));
      await openList(tester);
      await tester.tap(find.byKey(const Key('career-institutes-level')));
      await tester.pumpAndSettle();
      await tester.tap(
        find.byKey(const Key('career-institutes-level-diploma')),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });
  }
}
