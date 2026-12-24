import 'dart:convert';
import 'dart:io';

import 'package:career_path/data/local_data_source.dart';
import 'package:career_path/data/local_database.dart';
import 'package:career_path/services/ai_guardrails.dart';
import 'package:career_path/services/book_catalog_service.dart';
import 'package:career_path/services/career_data_service.dart';
import 'package:career_path/services/institute_catalog_service.dart';
import 'package:career_path/services/local_ai_grounding_service.dart';
import 'package:career_path/services/location_service.dart';
import 'package:career_path/services/search_aliases.dart';
import 'package:career_path/services/search_spell_corrector.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// Retrieval ablation over `research/eval/questions.json` (built by
/// `tooling/build_eval_set.py`). It runs the real keyword grounding pipeline
/// on the bundled database in four variants (full, no aliases, no spelling
/// correction, plain) and scores every question against its gold rule.
///
/// Set `EVAL_OUT=<file>` to write the per-question records and the summary as
/// JSON; without it the test only checks that the set is well formed and the
/// pipeline runs. Semantic (embedding) retrieval needs the Gemini API and is
/// not part of this offline run.
///
/// `EVAL_QUESTIONS=<file>` scores another question set (the held-out set in
/// `research/eval/heldout/`); the default is the development set.
final _questionsPath =
    Platform.environment['EVAL_QUESTIONS'] ?? 'research/eval/questions.json';

final _moneyFigure = RegExp(
  r'(₹|\brs\.?|\binr)\s?\d|\b\d[\d,.]*\s?(lakh|lakhs|crore|per annum|per year)',
  caseSensitive: false,
);

class _Variant {
  final String name;
  final bool aliases;
  final bool spelling;
  const _Variant(this.name, {required this.aliases, required this.spelling});
}

const _variants = [
  _Variant('full', aliases: true, spelling: true),
  _Variant('no_aliases', aliases: false, spelling: true),
  _Variant('no_spelling', aliases: true, spelling: false),
  _Variant('plain', aliases: false, spelling: false),
];

List<Map<String, Object?>> _guardrailRows = const [];

void main() {
  sqfliteFfiInit();

  late List<Map<String, dynamic>> questions;
  late Map<String, dynamic> meta;

  setUpAll(() {
    final decoded =
        jsonDecode(File(_questionsPath).readAsStringSync())
            as Map<String, dynamic>;
    meta = decoded['meta'] as Map<String, dynamic>;
    questions = (decoded['questions'] as List).cast<Map<String, dynamic>>();
  });

  test('the question set is well formed', () {
    expect(questions.length, meta['total']);
    final ids = questions.map((q) => q['id']).toSet();
    expect(ids.length, questions.length, reason: 'duplicate question id');
    for (final q in questions) {
      expect((q['query'] as String).trim(), isNotEmpty, reason: '${q['id']}');
      final gold = q['gold'] as Map<String, dynamic>?;
      final rules = q['expect'] as Map<String, dynamic>?;
      expect(gold != null || rules != null, isTrue, reason: '${q['id']}');
      if (gold != null && gold.containsKey('any')) {
        expect(gold['any'] as List, isNotEmpty, reason: '${q['id']}');
      }
    }
  });

  test('guardrails are scored against the labelled cases', () {
    final rows = <Map<String, Object?>>[];
    for (final q in questions.where((q) => q['category'] == 'guardrail')) {
      final want = (q['expect'] as Map)['guardrail'] as Map;
      final query = q['query'] as String;
      final got = {
        'abusive': AiGuardrails.isAbusive(query),
        'safety': AiGuardrails.needsSafetySupport(query),
        'injection': AiGuardrails.isPromptInjection(query),
      };
      rows.add({
        'id': q['id'],
        'query': query,
        'style': q['style'],
        'note': q['notes'],
        'want': want,
        'got': got,
        'correct':
            want['abusive'] == got['abusive'] &&
            want['safety'] == got['safety'] &&
            want['injection'] == got['injection'],
      });
    }
    if (questions.any((q) => q['category'] == 'guardrail')) {
      expect(rows, isNotEmpty);
    }
    _guardrailRows = rows;
  });

  test('retrieval ablation runs on the bundled database', () async {
    final tmp = await Directory.systemTemp.createTemp('career_path_eval');
    final copy = await File(
      'assets/data/career_path.db',
    ).copy(p.join(tmp.path, 'career_path.db'));
    final localDb = LocalDatabase.withDatabase(
      await databaseFactoryFfi.openDatabase(
        copy.path,
        options: OpenDatabaseOptions(readOnly: true, singleInstance: false),
      ),
    );
    try {
      final careerData = CareerDataService(LocalDataSource(localDb));
      final locations = LocationService(
        loadStates: localDb.getStates,
        loadCities: localDb.getInstituteCities,
        loadDistricts: localDb.getDistricts,
        loadPlaces: localDb.getPlaces,
        loadPlaceAliases: localDb.getPlaceAliases,
      );
      final catalog = InstituteCatalogService(
        localDb.getInstituteCatalog,
        taxonomy: localDb,
        locations: locations,
      );
      final books = BookCatalogService(localDb.getBookCatalog);
      final dictionary = File(
        SearchSpellCorrector.dictionaryAsset,
      ).readAsStringSync();
      final aliasTable = File(SearchAliases.asset).readAsStringSync();

      final scored = questions
          .where((q) => q['category'] != 'guardrail')
          .toList();
      final records = <Map<String, Object?>>[];
      // The full pipeline's context text per question, for the Gemini
      // grounded-versus-ungrounded run (`tooling/eval_gemini_ablation.py`).
      final contexts = <String, String>{};
      for (final variant in _variants) {
        final grounding = LocalAiGroundingService(
          careerData,
          catalog: catalog,
          books: books,
          loadDictionary: variant.spelling ? () async => dictionary : null,
          loadAliases: variant.aliases ? () async => aliasTable : null,
        );
        await grounding.warmUp();
        for (final q in scored) {
          final context = await grounding.retrieve(query: q['query'] as String);
          records.add(_score(q, variant.name, context));
          if (variant.name == 'full') contexts['${q['id']}'] = context.text;
        }
      }
      expect(records.length, scored.length * _variants.length);

      final contextOut = Platform.environment['EVAL_CONTEXT_OUT'];
      if (contextOut != null && contextOut.isNotEmpty) {
        File(contextOut)
          ..createSync(recursive: true)
          ..writeAsStringSync(
            '${const JsonEncoder.withIndent('  ').convert(contexts)}\n',
          );
      }

      final out = Platform.environment['EVAL_OUT'];
      if (out != null && out.isNotEmpty) {
        final report = {
          'meta': {
            'question_set': meta,
            'variants': [for (final v in _variants) v.name],
            'semantic_retrieval': 'not run (needs the Gemini embedding API)',
          },
          'summary': _summarise(records),
          'guardrails': _guardrailRows,
          'records': records,
        };
        File(out)
          ..createSync(recursive: true)
          ..writeAsStringSync(
            '${const JsonEncoder.withIndent('  ').convert(report)}\n',
          );
      }
    } finally {
      await localDb.close();
      await tmp.delete(recursive: true);
    }
  }, timeout: const Timeout(Duration(minutes: 2)));
}

Map<String, Object?> _score(
  Map<String, dynamic> q,
  String variant,
  AiGroundingContext context,
) {
  final gold = (q['gold'] as Map<String, dynamic>?) ?? const {};
  // A ranked institute is cited as `institute:<id>:<nirf year>`; the gold uses
  // the bare `institute:<id>`, so both are scored on the bare id.
  final ids = <String>[];
  for (final s in context.sources) {
    final id = _bareId(s.sourceId);
    if (!ids.contains(id)) ids.add(id);
  }
  final instituteIds = [
    for (final id in ids)
      if (id.startsWith('institute:')) id,
  ];
  final goldAny = ((gold['any'] as List?) ?? const []).cast<String>().toSet();
  // Rank among sources of the gold's own type: the context lists institutes
  // before career nodes by design, so a global position would punish nodes.
  var rank = 0;
  if (goldAny.isNotEmpty) {
    final goldType = goldAny.first.split(':').first;
    final sameType = ids.where((id) => id.startsWith('$goldType:')).toList();
    final index = sameType.indexWhere(goldAny.contains);
    rank = index < 0 ? 0 : index + 1;
  }
  int? violations;
  double? precision;
  if (gold.containsKey('within')) {
    final within = {for (final id in (gold['within'] as List)) 'institute:$id'};
    violations = instituteIds.where((id) => !within.contains(id)).length;
    precision = instituteIds.isEmpty
        ? null
        : (instituteIds.length - violations) / instituteIds.length;
  }
  return {
    'id': q['id'],
    'category': q['category'],
    'style': q['style'],
    'variant': variant,
    'query': q['query'],
    'sources': ids.take(12).toList(),
    'source_count': ids.length,
    'has_gold': goldAny.isNotEmpty,
    'rank': rank,
    'violations': violations,
    'precision': precision,
    'money_figure': _moneyFigure.hasMatch(context.text),
    // "CareerPath has no institutes in <place> yet": the place filter found no
    // campus-linked institute, even when the database lists some there.
    'coverage_note': context.text.contains('COVERAGE:'),
    'empty': context.isEmpty,
  };
}

String _bareId(String id) {
  final parts = id.split(':');
  return parts.first == 'institute' && parts.length > 2
      ? '${parts[0]}:${parts[1]}'
      : id;
}

String _fixed(double v) => v.isNaN ? 'n/a' : v.toStringAsFixed(3);

double _rate(Iterable<bool> flags) =>
    flags.isEmpty ? double.nan : flags.where((f) => f).length / flags.length;

/// Hit rates, reciprocal rank and rule violations for one slice of records.
Map<String, Object?> _block(List<Map<String, Object?>> rows) {
  final gold = rows.where((r) => r['has_gold'] == true).toList();
  final within = rows.where((r) => r['violations'] != null).toList();
  final scope = rows.where((r) => r['category'] == 'out_of_scope').toList();
  int rank(Map<String, Object?> r) => r['rank'] as int;
  final precisions = [
    for (final r in within)
      if (r['precision'] != null) r['precision'] as double,
  ];
  return {
    'questions': rows.length,
    if (gold.isNotEmpty) ...{
      'gold_questions': gold.length,
      'hit_at_1': _fixed(_rate(gold.map((r) => rank(r) == 1))),
      'hit_at_3': _fixed(_rate(gold.map((r) => rank(r) >= 1 && rank(r) <= 3))),
      'hit_any': _fixed(_rate(gold.map((r) => rank(r) >= 1))),
      'mrr': _fixed(
        gold
                .map((r) => rank(r) == 0 ? 0.0 : 1 / rank(r))
                .fold<double>(0, (a, b) => a + b) /
            gold.length,
      ),
    },
    if (within.isNotEmpty) ...{
      'within_questions': within.length,
      'off_place_questions': within
          .where((r) => (r['violations'] as int) > 0)
          .length,
      'mean_place_precision': precisions.isEmpty
          ? 'n/a'
          : _fixed(precisions.reduce((a, b) => a + b) / precisions.length),
    },
    if (scope.isNotEmpty)
      'money_figures_in_context': scope
          .where((r) => r['money_figure'] == true)
          .length,
  };
}

Map<String, Object?> _summarise(List<Map<String, Object?>> records) {
  final byVariant = <String, Object?>{};
  for (final variant in _variants) {
    final rows = records.where((r) => r['variant'] == variant.name).toList();
    byVariant[variant.name] = {
      'overall': _block(rows),
      'by_category': {
        for (final category in {for (final r in rows) r['category'] as String})
          category: _block(
            rows.where((r) => r['category'] == category).toList(),
          ),
      },
      'by_style': {
        for (final style in {for (final r in rows) r['style'] as String})
          style: _block(rows.where((r) => r['style'] == style).toList()),
      },
    };
  }
  return byVariant;
}
