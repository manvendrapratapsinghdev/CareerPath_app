import 'package:career_path/data/local_database.dart';
import 'package:career_path/screens/institute_detail_screen.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/app_wrapper.dart';
import '../support/taxonomy_db.dart';

const _longName =
    'Bharati Vidyapeeth Institute of Management, Entrepreneurship Development '
    'and Applied Research in Rural Areas';
final _longCourse = 'Programmes in many subjects ' * 29;

final _seed = [
  "INSERT INTO institutes (id, name, city, state, website) VALUES "
      "(1, '$_longName', 'Pune', 'Maharashtra', 'http://college.example'), "
      "(2, 'Private College', 'Pune', 'Maharashtra', NULL), "
      "(3, 'Government College', 'Pune', 'Maharashtra', NULL)",
  "INSERT INTO institution_groups VALUES ('G1', 'State', NULL, 1)",
  'INSERT INTO institute_classification (institute_id, group_code, ownership, '
      "ugc_verified, confidence) VALUES (2, 'G1', 'private', 1, 'high'), "
      "(3, 'G1', 'state_govt', NULL, 'high')",
  for (var id = 1; id <= 286; id++)
    'INSERT INTO institute_courses (id, institute_id, name, level, duration, '
        'mode, official_course_url) VALUES '
        "($id, 1, 'Course $id', '${id <= 45 ? 'PG' : 'UG'}', "
        "'03 Years', 'Not stated', 'https://college.example/$id')",
  "UPDATE institute_courses SET name = '$_longCourse', "
      "verification_status = 'verified_programme_family' WHERE id = 1",
  "UPDATE institute_courses SET official_course_url = "
      "'http://college.example/list.PDF' WHERE id = 2",
  'INSERT INTO institute_courses (id, institute_id, name, level, '
      "official_course_url, verification_status) VALUES (900, 3, 'M.Sc.', "
      "'PG', 'https://college.example/9', 'verified_partial_list')",
];

void main() {
  sqfliteFfiInit();
  late LocalDatabase db;
  late InstituteCatalogService catalog;

  // Real database work must finish outside the test's fake clock.
  setUp(() async {
    db = await openTaxonomyDb(_seed);
    catalog = InstituteCatalogService(db.getInstituteCatalog, taxonomy: db);
    await catalog.displayInfo(1);
  });
  tearDown(() => db.close());

  Future<void> open(
    WidgetTester tester,
    int id, {
    bool career = false,
    String language = 'en',
    bool dark = false,
    double textScale = 1,
  }) async {
    await pumpApp(
      tester,
      InstituteDetailScreen(
        instituteId: id,
        catalog: catalog,
        careerName: career ? 'MCA' : null,
        careerCourses: career
            ? (catalog.coursesOf(id).where((course) => course.id <= 45).toList()
                ..sort((a, b) => a.id.compareTo(b.id)))
            : const [],
      ),
      language: language,
      dark: dark,
      textScale: textScale,
      size: const Size(360, 740),
    );
    await pumpLoaded(tester);
  }

  testWidgets('shows a career\'s first courses, then all by level', (
    tester,
  ) async {
    await open(tester, 1, career: true);

    expect(find.text(_longName), findsWidgets);
    expect(find.text('Approval status not checked'), findsOneWidget);
    expect(find.text('For MCA (45)', skipOffstage: false), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Show all 45'), 200);
    expect(find.textContaining('3 years'), findsWidgets);
    expect(find.textContaining('Not stated'), findsNothing);

    await tester.scrollUntilVisible(
      find.byKey(const Key('course-level-ug')),
      200,
    );
    expect(find.text('241 courses'), findsOneWidget);
    await tester.tap(find.byKey(const Key('course-level-ug')));
    await tester.pumpAndSettle();
    expect(find.text('Undergraduate'), findsWidgets);
    await tester.enterText(
      find.byKey(const Key('resource-list-search')),
      'course 286',
    );
    await tester.pumpAndSettle();
    expect(find.text('Course 286'), findsOneWidget);
  });

  testWidgets('an institute that cannot be loaded can be tried again', (
    tester,
  ) async {
    await open(tester, 999);
    await tester.tap(find.text('Try Again'));
    await pumpLoaded(tester);
    expect(tester.takeException(), isNull);
    expect(find.text('Try Again'), findsOneWidget);
  });

  testWidgets('without a career there is no "For" section', (tester) async {
    await open(tester, 1);
    expect(find.textContaining('For '), findsNothing);
    await tester.scrollUntilVisible(find.text('All courses (286)'), 200);
  });

  testWidgets(
    'says so when there are no courses, and hides a missing website',
    (tester) async {
      await open(tester, 2);
      expect(find.text('Course details not available yet'), findsOneWidget);
      expect(find.byKey(const Key('institute-website')), findsNothing);
      expect(find.textContaining('UGC verified'), findsOneWidget);
      expect(find.text('Approval status not checked'), findsNothing);
    },
  );

  testWidgets('a government college shows no approval badge', (tester) async {
    await open(tester, 3);
    expect(find.textContaining('UGC'), findsNothing);
    expect(find.text('Approval status not checked'), findsNothing);
  });

  testWidgets('the website opens in the browser, or says it could not', (
    tester,
  ) async {
    final launched = mockUrlLauncher(tester, opens: false);
    await open(tester, 1);
    await tester.tap(find.byKey(const Key('institute-website')));
    await tester.pumpAndSettle();
    expect(launched, ['http://college.example']);
    expect(find.textContaining('could not be opened'), findsOneWidget);
  });

  testWidgets('the course sheet keeps its buttons with an 802-letter title', (
    tester,
  ) async {
    final launched = mockUrlLauncher(tester, opens: false);
    await open(tester, 1, career: true);
    await tester.scrollUntilVisible(find.byKey(const Key('course-1')), 200);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('course-1')));
    await tester.pumpAndSettle();

    expect(find.text('Group of programmes'), findsOneWidget);
    expect(find.text('Study mode'), findsNothing);
    expect(find.byTooltip('Close').hitTestable(), findsOneWidget);
    final source = find.byKey(const Key('course-official-source'));
    expect(source.hitTestable(), findsOneWidget);
    await tester.tap(source);
    await tester.pumpAndSettle();
    expect(launched, ['https://college.example/1']);
    expect(find.textContaining('could not be opened'), findsOneWidget);
  });

  testWidgets('a PDF source is labelled as one', (tester) async {
    final launched = mockUrlLauncher(tester);
    await open(tester, 1, career: true);
    await tester.scrollUntilVisible(find.byKey(const Key('course-2')), 200);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('course-2')));
    await tester.pumpAndSettle();
    expect(find.text('Official source (PDF)'), findsOneWidget);
    await tester.tap(find.byKey(const Key('course-official-source')));
    await tester.pumpAndSettle();
    expect(launched, ['http://college.example/list.PDF']);
    expect(find.textContaining('could not be opened'), findsNothing);
  });

  testWidgets('a partial course list says there may be more', (tester) async {
    const partial = 'Some of its courses (1). There may be more.';
    await open(tester, 3);
    expect(find.text(partial), findsOneWidget);
    expect(find.text('All courses (1)'), findsNothing);
    // Its missing levels are unknown, not absent.
    expect(catalog.mayOfferLevel(3, {'undergraduate'}), isTrue);
    expect(
      InstituteCatalogService.describe(
        catalog.find('government college').hits.single.record,
      ),
      contains('Course list: incomplete'),
    );
  });

  for (final layout in strictLayouts) {
    testWidgets('page and sheet fit 360 dp in $layout', (tester) async {
      await open(
        tester,
        1,
        career: true,
        language: layout.language,
        dark: layout.dark,
        textScale: layout.textScale,
      );
      await tester.scrollUntilVisible(find.byKey(const Key('course-1')), 200);
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('course-1')));
      await tester.pumpAndSettle();
      expect(
        find.byKey(const Key('course-official-source')).hitTestable(),
        findsOneWidget,
      );
      await tester.tapAt(const Offset(5, 5));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.byKey(const Key('course-level-pg')),
        300,
      );
      expect(tester.takeException(), isNull);
    });
  }
}
