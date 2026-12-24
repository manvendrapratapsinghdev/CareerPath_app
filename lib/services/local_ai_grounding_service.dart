import 'package:flutter/foundation.dart';

import '../config/ai_provider_config.dart';
import '../models/ai_chat.dart';
import '../models/career_node.dart';
import '../models/institute_catalog.dart';
import '../models/leaf_details.dart';
import '../models/book_record.dart';
import 'book_catalog_service.dart';
import 'career_data_service.dart';
import 'course_levels.dart';
import 'institute_catalog_service.dart';
import 'search_aliases.dart';
import 'search_spell_corrector.dart';

class AiGroundingContext {
  final String text;
  final List<AiChatSource> sources;

  const AiGroundingContext({required this.text, required this.sources});

  bool get isEmpty => sources.isEmpty || text.trim().isEmpty;

  static const empty = AiGroundingContext(text: '', sources: []);

  /// Keyword matches first, then any semantic matches not already present.
  static AiGroundingContext merge(
    AiGroundingContext keyword,
    AiGroundingContext semantic, {
    int? maxInstituteSources,
  }) {
    if (semantic.isEmpty) return keyword;
    if (keyword.isEmpty) {
      // Keep a coverage note ("no colleges in Goa yet") from the keyword
      // step even when only semantic search found records.
      final sources = _capInstituteSources(
        semantic.sources,
        maxInstituteSources,
      );
      return keyword.text.trim().isEmpty
          ? AiGroundingContext(
              text: _limitInstituteBlocks(semantic.text, sources),
              sources: sources,
            )
          : AiGroundingContext(
              text:
                  '${keyword.text}\n${_limitInstituteBlocks(semantic.text, sources)}',
              sources: sources,
            );
    }
    final seen = keyword.sources.map((s) => s.sourceId).toSet();
    final instituteIds = <String>{
      for (final source in keyword.sources)
        if (source.sourceType == 'institute') source.sourceId,
    };
    final allowedSemantic = <AiChatSource>[];
    for (final source in semantic.sources) {
      if (seen.contains(source.sourceId)) continue;
      if (source.sourceType == 'institute' &&
          maxInstituteSources != null &&
          instituteIds.length >= maxInstituteSources) {
        continue;
      }
      if (source.sourceType == 'institute') instituteIds.add(source.sourceId);
      seen.add(source.sourceId);
      allowedSemantic.add(source);
    }
    final mergedSources = [...keyword.sources, ...allowedSemantic];
    return AiGroundingContext(
      text: _limitInstituteBlocks(
        '${keyword.text}\n${semantic.text}',
        mergedSources,
      ),
      sources: mergedSources,
    );
  }

  static String _limitInstituteBlocks(String text, List<AiChatSource> sources) {
    final allowed = sources
        .where((source) => source.sourceType == 'institute')
        .map((source) => source.sourceId)
        .toSet();
    if (allowed.isEmpty) return text;
    final lines = text.split('\n');
    final output = <String>[];
    var keep = true;
    for (final line in lines) {
      if (line.startsWith('SOURCE institute:')) {
        keep = allowed.contains(line.trim().substring('SOURCE '.length));
      } else if (line.startsWith('SOURCE ')) {
        keep = true;
      }
      if (keep) output.add(line);
    }
    return output.join('\n');
  }

  static List<AiChatSource> _capInstituteSources(
    List<AiChatSource> sources,
    int? maxInstituteSources,
  ) {
    if (maxInstituteSources == null) return sources;
    var instituteCount = 0;
    return [
      for (final source in sources)
        if (source.sourceType != 'institute' ||
            instituteCount++ < maxInstituteSources)
          source,
    ];
  }
}

/// Extra retrieval (for example semantic search) merged into grounding.
typedef ExtraGrounding =
    Future<AiGroundingContext> Function(String query, String? streamId);

class LocalAiGroundingService {
  static const _stopWords = {
    'a',
    'about',
    'after',
    'and',
    'are',
    'can',
    'compare',
    'do',
    'find',
    'for',
    'give',
    'i',
    'in',
    'is',
    'list',
    'me',
    'of',
    'or',
    'please',
    'show',
    'tell',
    'the',
    'to',
    'what',
    'which',
    'with',
  };

  static const _careerIntentWords = {
    'book',
    'books',
    'career',
    'careers',
    'college',
    'colleges',
    'course',
    'courses',
    'education',
    'institute',
    'institutes',
    'job',
    'jobs',
    'option',
    'options',
    'path',
    'paths',
    'recommend',
    'school',
    'schools',
    'sector',
    'sectors',
    'suggest',
    'stream',
    // "After 10th / 12th / graduation" is how students ask for options.
    '10th',
    '12th',
    'tenth',
    'twelfth',
    'graduation',
    'streams',
    'study',
  };

  final CareerDataService _careerDataService;

  /// Optional institutes, courses and NIRF rankings.
  final InstituteCatalogService? catalog;

  /// Optional recommended books, searched when a question asks for books.
  final BookCatalogService? books;

  /// Loads the English word list that enables spelling correction; without
  /// it words are matched exactly as given.
  final Future<String> Function()? loadDictionary;

  /// Loads the alias table ([SearchAliases.asset]); without it
  /// abbreviations are matched only as written.
  final Future<String> Function()? loadAliases;

  LocalAiGroundingService(
    this._careerDataService, {
    this.catalog,
    this.books,
    this.loadDictionary,
    this.loadAliases,
  });

  /// Merge optional semantic records using the same institute-result policy
  /// as keyword search. Typed and voice agents call this helper so their
  /// result counts and ordering cannot diverge.
  AiGroundingContext mergeExtra(
    String query,
    AiGroundingContext keyword,
    AiGroundingContext semantic,
  ) {
    final specific = catalog?.hasSpecificSearchFilter(query) ?? false;
    return AiGroundingContext.merge(
      keyword,
      semantic,
      maxInstituteSources: specific
          ? AiProviderConfig.maxNarrowedInstitutes
          : AiProviderConfig.maxGroundingInstitutes,
    );
  }

  Future<SearchSpellCorrector?>? _spelling;
  Future<SearchAliases?>? _aliases;

  /// Builds the alias table and spelling corrector ahead of the first
  /// question.
  Future<void> warmUp() async {
    await _careerDataService.ensureInitialized();
    await catalog?.ensureLoaded();
    await catalog?.ensureLocationsLoaded();
    await books?.ensureLoaded();
    await _speller();
  }

  Future<AiGroundingContext> retrieve({
    required String query,
    String? streamId,

    /// A broad roundup ("what can I do?"): always include the stream roots.
    bool broad = false,
  }) async {
    await _careerDataService.ensureInitialized();
    await this.catalog?.ensureLoaded();
    await this.catalog?.ensureLocationsLoaded();
    // Before spelling correction, which could change "kitab" into a data word.
    final asksForBooks = BookCatalogService.asksForBooks(query);
    // Abbreviations first ("engg" → engineering), then misspelled or
    // misheard words, which would otherwise match nothing below.
    final aliases = await _aliasTable();
    query = aliases?.expand(query) ?? query;
    query = (await _speller())?.correctQuery(query) ?? query;
    // Once more for aliases that were misspelled ("docter" → doctor).
    query = aliases?.expand(query) ?? query;
    final queryTokens = _tokens(query);
    final hasCareerIntent =
        broad || queryTokens.any(_careerIntentWords.contains);
    final allNodes = _careerDataService.getAllNodes();
    final scored = <({CareerNode node, int score})>[];

    for (final node in allNodes) {
      final (:name, :intro, :compactName, :compactIntro) = _nodeText(node);
      var score = 0;
      for (final token in queryTokens) {
        var tokenScore = 0;
        if (name == token || compactName == token) {
          tokenScore = 12;
        } else if (name.contains(token) || compactName.contains(token)) {
          tokenScore = 6;
        } else if (intro.contains(token) || compactIntro.contains(token)) {
          tokenScore = 2;
        }
        score += tokenScore;
      }
      if (score > 0) scored.add((node: node, score: score));
    }

    scored.sort((a, b) {
      final scoreOrder = b.score.compareTo(a.score);
      if (scoreOrder != 0) return scoreOrder;
      return a.node.name.compareTo(b.node.name);
    });

    final selected = <CareerNode>[];
    final selectedIds = <String>{};
    void addNode(CareerNode node) {
      if (selected.length >= AiProviderConfig.maxGroundingNodes) return;
      if (selectedIds.add(node.id)) selected.add(node);
    }

    for (final result in scored) {
      addNode(result.node);
    }

    final lowerQuery = query.toLowerCase();
    final matchingStreams = _careerDataService.getAllStreams().where(
      (stream) =>
          (hasCareerIntent && stream.id == streamId) ||
          lowerQuery.contains(stream.id.toLowerCase()) ||
          lowerQuery.contains(stream.name.toLowerCase()),
    );
    for (final stream in matchingStreams) {
      for (final node in _careerDataService.getCategoriesForStream(stream.id)) {
        addNode(node);
      }
    }

    if (selected.isEmpty && hasCareerIntent) {
      final streams = _careerDataService.getAllStreams();
      for (final stream in streams) {
        if (streamId != null && stream.id != streamId) continue;
        for (final node in _careerDataService.getCategoriesForStream(
          stream.id,
        )) {
          addNode(node);
        }
      }
    }

    var institutes = const <InstituteMatch>[];
    var rankings = const <(InstituteRecord, InstituteRanking)>[];
    InstituteMatches? found;
    List<InstituteListing>? ladderListings;
    var matchedCourses = <int, List<InstituteCourse>>{};
    final catalog = this.catalog;
    if (catalog != null) {
      final specific = catalog.hasSpecificSearchFilter(query);
      if (InstituteCatalogService.asksForRankings(query)) {
        rankings = catalog.rankings(
          query,
          limit: specific
              ? AiProviderConfig.maxNarrowedInstitutes
              : AiProviderConfig.maxGroundingInstitutes,
        );
      }
      final limit = specific
          ? AiProviderConfig.maxNarrowedInstitutes
          : AiProviderConfig.maxGroundingInstitutes;
      final tiered = await catalog.ladderSearch(
        query,
        limit: catalog.records.length,
      );
      if (tiered == null) {
        found = catalog.find(query, limit: limit);
        institutes = found.hits;
      } else {
        // The ladder lists tiered institutes by domain, best first. A degree
        // or name asked for may also be offered by institutes it has no tier
        // for, so the course and name matches follow, without repeats.
        rankings = const [];
        final matches = catalog.find(query, limit: catalog.records.length);
        // A department's match counts for its institute; family summaries and
        // hidden rows are never on a ladder, so they do not follow one either.
        matchedCourses = {};
        for (final (:record, :courses) in matches.hits) {
          final id = catalog.publicInstituteId(record.institute.id);
          if (id != null) (matchedCourses[id] ??= []).addAll(courses);
        }
        final ladder = [
          for (final listing in tiered)
            if (catalog.mayOfferLevel(listing.instituteId, matches.levels))
              listing,
        ];
        final onLadder = {for (final listing in ladder) listing.instituteId};
        final others = [
          for (final MapEntry(key: id, value: courses)
              in matchedCourses.entries)
            if (!onLadder.contains(id))
              (record: catalog.recordById(id)!, courses: courses),
        ];
        ladderListings = ladder.take(limit).toList(growable: false);
        institutes = others
            .take(limit - ladderListings.length)
            .toList(growable: false);
        found = (
          hits: institutes,
          totalInstitutes: ladder.length + others.length,
          totalCourses: matchedCourses.values.fold(
            0,
            (sum, courses) => sum + courses.length,
          ),
          place: catalog.resolvePlaceLabel(query) ?? matches.place,
          inPlace: matches.inPlace,
          // A tier does not say which course levels an institute has.
          levels: ladder.isEmpty ? matches.levels : const <String>{},
          unreviewedLocation:
              ladder.every((listing) => listing.campuses.isEmpty) &&
              others.every((hit) => hit.record.campuses.isEmpty),
        );
      }
    }
    var bookHits = const <BookRecord>[];
    var bookTotal = 0;
    final books = this.books;
    if (books != null && asksForBooks) {
      await books.ensureLoaded();
      (hits: bookHits, total: bookTotal) = books.search(query);
    }
    final coverage =
        ladderListings != null && ladderListings.isEmpty && institutes.isEmpty
        ? 'CareerPath does not currently list matching institutes for this '
              'domain and location. Say that the local list is incomplete; '
              'do not substitute institutes from another domain or place.'
        : catalog == null
        ? null
        : _coverageNote(found!, catalog);

    if (selected.isEmpty &&
        institutes.isEmpty &&
        rankings.isEmpty &&
        bookHits.isEmpty &&
        (ladderListings == null || ladderListings.isEmpty)) {
      // Nothing to cite, but the note still tells the guide why.
      return AiGroundingContext(text: coverage ?? '', sources: const []);
    }

    final buffer = StringBuffer(
      'CAREERPATH EXPLORE DATA. Use only these records.\n',
    );
    final summary = [
      // Across India, loosely similar names ("IIT" also finds every "Indian
      // Institute") would inflate the total that follows a ladder.
      if (found != null &&
          found.totalInstitutes > 0 &&
          (found.place != null || (ladderListings?.isEmpty ?? true)))
        _instituteSummary(
          found,
          institutes.length + (ladderListings?.length ?? 0),
        ),
      if (bookHits.isNotEmpty)
        '$bookTotal ${bookTotal == 1 ? 'book matches' : 'books match'}; '
            'showing ${bookHits.length}.',
    ];
    if (summary.isNotEmpty) {
      buffer.writeln(
        '\nMATCH SUMMARY: ${summary.join(' ')} When more matched than are '
        'shown, say how many matched in all.',
      );
    }
    if (coverage != null) buffer.writeln('\nCOVERAGE: $coverage');
    // Precise institute and ranking matches go first so they survive the
    // context limit.
    if (rankings.isNotEmpty) {
      buffer.writeln('\nSOURCE nirf_rankings');
      for (final (record, ranking) in rankings) {
        buffer.writeln(
          '${record.institute.name}: ${ranking.label} rank '
          '${ranking.rankLabel}'
          '${ranking.score == null ? '' : ', score ${ranking.score}'}',
        );
      }
    }
    if (ladderListings != null && ladderListings.isNotEmpty) {
      buffer.writeln('\nInstitutes from the domain ladder:');
      for (final listing in ladderListings) {
        buffer
          ..writeln('\nSOURCE institute:${listing.instituteId}')
          ..writeln(
            catalog!.describeListing(
              listing,
              matched: matchedCourses[listing.instituteId] ?? const [],
            ),
          );
      }
    }
    if (institutes.isNotEmpty) {
      buffer.writeln(
        '\nInstitutes: ${institutes.map((hit) => hit.record.institute.name).join(", ")}',
      );
      for (final (:record, :courses) in institutes) {
        buffer
          ..writeln('\nSOURCE institute:${record.institute.id}')
          ..writeln(InstituteCatalogService.describe(record, matched: courses));
      }
    }
    for (final record in bookHits) {
      buffer
        ..writeln('\nSOURCE book:${record.book.id}')
        ..writeln(BookCatalogService.describe(record));
    }
    for (final node in selected) {
      buffer
        ..writeln('\nSOURCE career_node:${node.id}')
        ..writeln('Title: ${node.name}')
        ..writeln('Explore node id: ${node.id}')
        ..writeln(
          'Description: ${node.intro?.trim().isNotEmpty == true ? node.intro!.trim() : "No description available."}',
        );

      final children = _careerDataService.getChildrenOf(node.id);
      if (children.isNotEmpty) {
        buffer.writeln(
          'Options: ${children.map((child) => child.name).join(", ")}',
        );
      }
    }

    final detailedNodes = selected
        .where((node) => node.isLeaf)
        .take(AiProviderConfig.maxDetailedNodes);
    for (final node in detailedNodes) {
      final details = await _leafDetails(node.id);
      if (details == null) continue;
      buffer.writeln('\nDETAILS FOR career_node:${node.id}');
      if (details.books.isNotEmpty) {
        buffer.writeln(
          'Books: ${details.books.map((book) => book.title).take(12).join(", ")}',
        );
      }
      if (details.institutes.isNotEmpty) {
        buffer.writeln(
          'Institutes: ${details.institutes.map((institute) => institute.name).take(12).join(", ")}',
        );
      }
      if (details.jobSectors.isNotEmpty) {
        buffer.writeln(
          'Job sectors: ${details.jobSectors.map((sector) => sector.name).take(12).join(", ")}',
        );
      }
    }

    var text = buffer.toString();
    if (text.length > AiProviderConfig.maxContextCharacters) {
      text = text.substring(0, AiProviderConfig.maxContextCharacters);
    }
    return AiGroundingContext(
      text: text,
      sources: [
        for (final (record, ranking) in rankings.take(3))
          AiChatSource(
            sourceId:
                'ranking:${record.institute.id}:${ranking.year}:${ranking.category}',
            sourceType: 'ranking',
            title:
                '${record.institute.name} · ${ranking.label} #${ranking.rankLabel}',
          ),
        if (ladderListings != null)
          for (final listing in ladderListings)
            AiChatSource(
              sourceId: 'institute:${listing.instituteId}',
              sourceType: 'institute',
              title: [
                listing.name,
                if (listing.ranking != null)
                  '${listing.ranking!.label} #${listing.ranking!.rankLabel}',
              ].join(' · '),
            ),
        for (final (:record, courses: _) in institutes)
          AiChatSource(
            sourceId: 'institute:${record.institute.id}',
            sourceType: 'institute',
            title: record.institute.name,
          ),
        // A book chip opens the career path the book is recommended for.
        for (final record in bookHits.take(3))
          AiChatSource(
            sourceId: 'book:${record.book.id}',
            sourceType: 'book',
            title: record.book.title,
            exploreNodeId: record.nodeIds.firstOrNull,
          ),
        ...selected.map(
          (node) => AiChatSource(
            sourceId: 'career_node:${node.id}',
            sourceType: 'career_node',
            title: node.name,
            exploreNodeId: node.id,
          ),
        ),
      ],
    );
  }

  Future<SearchAliases?> _aliasTable() => _aliases ??= () async {
    final load = loadAliases;
    if (load == null) return null;
    try {
      return SearchAliases.parse(await load());
    } on Object catch (error) {
      debugPrint('[AI Guide] search aliases off (${error.runtimeType})');
      return null;
    }
  }();

  /// Built once, off the UI thread, from the bundled (read-only) data.
  Future<SearchSpellCorrector?> _speller() => _spelling ??= () async {
    final load = loadDictionary;
    if (load == null) return null;
    try {
      final dictionary = await load();
      // Alias keys ("engg", "mbbs") are meant as written.
      final aliasWords = (await _aliasTable())?.keyWords.toList() ?? const [];
      final records = catalog?.records ?? const <InstituteRecord>[];
      return await compute(_buildSpelling, (
        names: [
          for (final stream in _careerDataService.getAllStreams()) stream.name,
          for (final node in _careerDataService.getAllNodes()) node.name,
          for (final record in records) ...[
            record.institute.name,
            record.institute.city ?? '',
            record.institute.district ?? '',
            record.institute.state ?? '',
            (record.institute.institutionType ?? '').replaceAll('_', ' '),
            ...record.categories,
            for (final course in record.courses)
              '${course.name} ${course.specialization ?? ''}',
          ],
        ],
        otherText: [
          for (final node in _careerDataService.getAllNodes()) node.intro ?? '',
          for (final record in records) record.institute.description ?? '',
          ...aliasWords,
        ],
        dictionary: dictionary,
      ));
    } on Object catch (error) {
      // Without the word list, correcting could turn real words into data
      // words, so search exactly as given instead.
      debugPrint('[AI Guide] spelling correction off (${error.runtimeType})');
      return null;
    }
  }();

  static SearchSpellCorrector _buildSpelling(
    ({List<String> names, List<String> otherText, String dictionary}) input,
  ) => SearchSpellCorrector(
    names: input.names,
    otherText: input.otherText,
    dictionary: SearchSpellCorrector.parseDictionary(input.dictionary),
  );

  static const _levelNames = {
    CourseLevels.ug: 'UG',
    CourseLevels.pg: 'PG',
    CourseLevels.doctoral: 'PhD/doctoral',
    CourseLevels.diploma: 'diploma',
    CourseLevels.certificate: 'certificate',
    CourseLevels.integrated: 'integrated',
  };

  /// "23 institutes in Jaipur with UG courses match, with 31 matching
  /// courses; showing 8."
  static String _instituteSummary(InstituteMatches found, int shown) {
    final total = found.totalInstitutes;
    final place = found.place;
    final levels = found.levels.map((l) => _levelNames[l] ?? l).join('/');
    return [
      '$total ${total == 1 ? 'institute' : 'institutes'}',
      if (place != null) ' in ${_titleCase(place)}',
      if (levels.isNotEmpty) ' with $levels courses',
      total == 1 ? ' matches' : ' match',
      if (found.totalCourses > 0)
        ', with ${found.totalCourses} matching '
            '${found.totalCourses == 1 ? 'course' : 'courses'}',
      '; showing $shown.',
    ].join();
  }

  /// Why no institute is shown for a place the student named, so the guide
  /// says so instead of naming colleges from elsewhere; null otherwise.
  static String? _coverageNote(
    InstituteMatches found,
    InstituteCatalogService catalog,
  ) {
    final place = found.place;
    if (place != null &&
        found.unreviewedLocation &&
        found.totalInstitutes > 0) {
      return 'None of these institutes has a reviewed campus location in '
          '${_titleCase(place)} yet. They are placed by the city in their '
          'existing records, which has not been reviewed. Say the list may be '
          'incomplete; do not name colleges from other places.';
    }
    if (place == null || found.totalInstitutes > 0) return null;
    final name = _titleCase(place);
    if (found.inPlace == 0) {
      return 'CareerPath has no institutes in $name yet. It lists institutes '
          'in: ${catalog.coveredStates.take(12).join(', ')}. Say this '
          'plainly; do not name colleges from other places.';
    }
    final count = found.inPlace == 1
        ? '1 institute'
        : '${found.inPlace} institutes';
    return 'CareerPath lists $count in $name, but has no course data there '
        'for what was asked. Say this plainly; do not name colleges from '
        'other places.';
  }

  static String _titleCase(String value) => value
      .split(' ')
      .where((word) => word.isNotEmpty)
      .map((word) => '${word[0].toUpperCase()}${word.substring(1)}')
      .join(' ');

  Set<String> _tokens(String value) {
    return RegExp(r'[a-z0-9]+')
        .allMatches(value.toLowerCase())
        .map((match) => match.group(0)!)
        .where(
          (token) =>
              token.length > 1 &&
              !_stopWords.contains(token) &&
              !searchFillerWords.contains(token),
        )
        .toSet();
  }

  /// Lowercase and compact forms of a node's text, built once per node.
  static final _nodeTexts =
      Expando<
        ({String name, String intro, String compactName, String compactIntro})
      >();

  static ({String name, String intro, String compactName, String compactIntro})
  _nodeText(CareerNode node) => _nodeTexts[node] ??= () {
    final name = node.name.toLowerCase();
    final intro = node.intro?.toLowerCase() ?? '';
    return (
      name: name,
      intro: intro,
      compactName: _compact(name),
      compactIntro: _compact(intro),
    );
  }();

  // The bundled data is read-only, so a leaf's details never change; keep
  // them instead of querying the database on every question.
  final _leafCache = <String, Future<LeafDetails?>>{};

  Future<LeafDetails?> _leafDetails(String nodeId) =>
      _leafCache[nodeId] ??= _careerDataService.getLeafDetails(nodeId)
        ..catchError((Object _) {
          _leafCache.remove(nodeId);
          return null;
        });

  static final _nonWord = RegExp(r'[^a-z0-9]+');

  static String _compact(String value) => value.replaceAll(_nonWord, '');
}
