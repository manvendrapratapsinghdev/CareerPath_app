import 'package:career_path/data/bookmark_repository.dart';
import 'package:career_path/data/exploration_repository.dart';
import 'package:career_path/data/local_database.dart';
import 'package:career_path/data/profile_repository.dart';
import 'package:career_path/models/ai_chat.dart';
import 'package:career_path/models/stream_model.dart';
import 'package:career_path/screens/ai_chat_tab.dart';
import 'package:career_path/screens/home_screen.dart';
import 'package:career_path/screens/institute_detail_screen.dart';
import 'package:career_path/services/ai_chat_repository.dart';
import 'package:career_path/services/ai_guide_extras.dart';
import 'package:career_path/services/api_client.dart';
import 'package:career_path/services/bookmark_service.dart';
import 'package:career_path/services/career_data_service.dart';
import 'package:career_path/services/exploration_service.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:career_path/services/profile_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/app_wrapper.dart';
import '../support/taxonomy_db.dart';

const _seed = [
  "INSERT INTO institutes (id, name) VALUES (1, 'IIT Kharagpur'), "
      "(2, 'School of Law'), (3, 'NITs')",
  "INSERT INTO institution_groups VALUES ('G1', 'National', NULL, 1)",
  'INSERT INTO institute_classification (institute_id, group_code, '
      'parent_institute_id, is_family_record, confidence) VALUES '
      "(1, 'G1', NULL, 0, 'high'), (2, 'G1', 1, 0, 'high'), "
      "(3, 'G1', NULL, 1, 'high')",
];

class _Repository extends AiChatRepository {
  final List<AiChatSource> sources;
  _Repository(this.sources);

  @override
  Future<AiChatResponse> send(AiChatRequest request) async => AiChatResponse(
    requestId: request.requestId,
    status: AiChatStatus.answered,
    answer: 'Answer',
    sources: sources,
  );
}

class _DeepDive implements AiDeepDiveService {
  @override
  Future<AiDeepDive> deepDive(
    AiChatSource source, {
    bool hindi = false,
  }) async => const AiDeepDive(intro: 'Intro', faqs: []);

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _Trending implements AiTrendingService {
  @override
  Future<List<String>?> questions() async => null;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _Feedback implements AiFeedbackService {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

AiChatSource _source(String id) =>
    AiChatSource(sourceId: id, sourceType: 'institute', title: 'Source $id');

void main() {
  test('institute ids are read from every kind of source id', () {
    int? id(String sourceId) => _source(sourceId).instituteId;
    expect(id('institute:12'), 12);
    expect(id('institute:12:2025'), 12);
    expect(id('ranking:7:2025:Engineering'), 7);
    expect(id('career_node:5'), isNull);
    expect(id('institute:'), isNull);
    expect(id(''), isNull);
  });

  group('AI Guide source', () {
    sqfliteFfiInit();
    late LocalDatabase db;
    late InstituteCatalogService catalog;
    late HomeScreen Function(List<AiChatSource>) home;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      db = await openTaxonomyDb(_seed);
      catalog = InstituteCatalogService(db.getInstituteCatalog, taxonomy: db);
      await catalog.displayInfo(1);
      home = (sources) => HomeScreen(
        profileService: ProfileService(ProfileRepository(prefs)),
        bookmarkService: BookmarkService(BookmarkRepository(prefs)),
        explorationService: ExplorationService(ExplorationRepository(prefs)),
        careerDataService: CareerDataService(ApiClient())
          ..initializeWithData([
            StreamModel(id: 'science', name: 'Science', categoryIds: []),
          ], {}),
        instituteCatalog: catalog,
        aiChatRepository: _Repository(sources),
      );
    });
    tearDown(() => db.close());

    Future<void> tapSource(WidgetTester tester, String id) async {
      await pumpApp(tester, home([_source(id)]));
      await tester.pump(const Duration(seconds: 1));
      await tester.tap(find.text('AI Guide'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), 'Question');
      await tester.pump();
      await tester.tap(find.byIcon(Icons.arrow_upward_rounded));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Source $id'));
      await tester.tap(find.text('Source $id'));
      for (var turn = 0; turn < 20; turn++) {
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 2)),
        );
        await tester.pump(const Duration(milliseconds: 50));
      }
    }

    for (final (id, name) in [
      ('institute:1:2025', 'an institute'),
      ('institute:2', 'a department (its parent)'),
    ]) {
      testWidgets('opens the page of $name', (tester) async {
        await tapSource(tester, id);
        expect(find.byType(InstituteDetailScreen), findsOneWidget);
        expect(find.text('IIT Kharagpur'), findsWidgets);
      });
    }

    testWidgets('of a family summary opens no institute page', (tester) async {
      // Leaving the AI Guide tab stops read-aloud, which is a plugin.
      const tts = MethodChannel('flutter_tts');
      final messenger = tester.binding.defaultBinaryMessenger;
      messenger.setMockMethodCallHandler(tts, (_) async => 1);
      addTearDown(() => messenger.setMockMethodCallHandler(tts, null));
      await tapSource(tester, 'institute:3');
      expect(find.byType(InstituteDetailScreen), findsNothing);
    });

    for (final (id, label) in [
      ('ranking:1:2025:Overall', 'Open institute page'),
      ('institute:3', 'Open in Explore'),
      ('career_node:1', 'Open in Explore'),
    ]) {
      testWidgets('$id sheet button reads "$label"', (tester) async {
        await pumpApp(
          tester,
          Scaffold(
            body: AiChatTab(
              repository: _Repository([_source(id)]),
              onOpenExplore: (_) {},
              instituteCatalog: catalog,
              extras: AiGuideExtras(
                trending: _Trending(),
                deepDive: _DeepDive(),
                feedback: _Feedback(),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await tester.enterText(find.byType(TextField), 'Question');
        await tester.pump();
        await tester.tap(find.byIcon(Icons.arrow_upward_rounded));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Source $id'));
        await pumpLoaded(tester);
        expect(find.text(label), findsOneWidget);
      });
    }
  });
}
