import 'package:flutter/foundation.dart';

import '../data/local_data_source.dart';
import '../models/book.dart';
import '../models/career_node.dart';
import '../models/institute.dart';
import '../models/job_sector.dart';
import '../models/leaf_details.dart';
import '../models/stream_model.dart';
import 'api_client.dart';
import 'data_source.dart';

/// Fetches all career data from the backend API and caches it in memory.
///
/// Public synchronous methods (getAllStreams, getCategoriesForStream,
/// getChildrenOf, getNodeById) work exactly like before – screens need no
/// changes – because all data is pre-loaded during [initialize].
///
/// The new [getLeafDetails] method performs a single async API call to
/// retrieve rich data (books / institutes / job sectors) for a leaf node.
class CareerDataService {
  final DataSource _api;

  List<StreamModel> _streams = [];
  Map<String, CareerNode> _nodesMap = {};
  final Map<int, Book> _booksMap = {};
  final Map<int, Institute> _institutesMap = {};
  final Map<int, JobSector> _jobSectorsMap = {};

  /// Maps slug → backend integer primary key (needed for leaf-details fetch).
  final Map<String, int> _slugToApiId = {};

  CareerDataService(this._api);

  bool get isLocal => _api is LocalDataSource;

  // ── initialisation ─────────────────────────────────────────────────────────

  Future<void>? _initFuture;

  /// Idempotent: first call triggers the API fetch; subsequent calls return
  /// the same future so initialization only ever runs once.
  /// Call [reset] first to force a fresh attempt after a previous failure.
  Future<void> ensureInitialized() => _initFuture ??= initialize();

  /// Clears cached state so [ensureInitialized] triggers a fresh API fetch.
  /// Pass [clearHttpCache] to also evict all HTTP-level cached responses.
  void reset({bool clearHttpCache = false}) {
    _initFuture = null;
    _streams = [];
    _nodesMap = {};
    _slugToApiId.clear();
    _fetchedStreamCategories.clear();
    _fetchedChildren.clear();
    if (clearHttpCache) {
      final api = _api;
      if (api is ApiClient) api.clearCache();
    }
  }

  bool get isInitialized => _streams.isNotEmpty;

  /// Fallback streams data used when the API is unreachable.
  static const List<Map<String, dynamic>> _fallbackStreams = [
    {
      'id': 1,
      'intro': null,
      'name': 'Science',
      'root_node_ids': [335, 336, 337, 338, 339, 352, 354],
      'slug': 'science',
    },
    {
      'id': 2,
      'intro': null,
      'name': 'Commerce',
      'root_node_ids': [340, 341, 342, 343, 344],
      'slug': 'commerce',
    },
    {
      'id': 3,
      'intro': null,
      'name': 'Art',
      'root_node_ids': [345, 346, 347, 348, 349, 350, 351],
      'slug': 'art',
    },
  ];

  /// Whether the service is running on fallback data (API was unreachable).
  bool _usingFallback = false;
  bool get usingFallback => _usingFallback;

  /// Single API call at startup — just fetches the stream list.
  /// Root nodes and children are loaded lazily when the user navigates.
  /// Falls back to hardcoded streams data if the API is unreachable.
  Future<void> initialize({bool forceRefresh = false}) async {
    List<Map<String, dynamic>> streamsRaw;
    try {
      streamsRaw = await _api.getStreams(forceRefresh: forceRefresh);
      _usingFallback = false;
    } catch (e) {
      debugPrint('[CareerDataService] API failed, using fallback streams: $e');
      streamsRaw = _fallbackStreams;
      _usingFallback = true;
    }

    _slugToApiId.clear();
    for (final s in streamsRaw) {
      _slugToApiId[s['slug'] as String] = s['id'] as int;
    }

    _streams = streamsRaw.map((s) {
      return StreamModel(
        id: s['slug'] as String,
        name: s['name'] as String,
        intro: s['intro'] as String?,
        rootNodeCount: (s['root_node_ids'] as List).length,
        categoryIds: [], // populated lazily or eagerly below
      );
    }).toList();

    // Eager-load all nodes when using local database
    if (_api is LocalDataSource) {
      await _eagerLoadAllNodes();
    }
  }

  /// Loads all nodes at once from the local database in O(n).
  Future<void> _eagerLoadAllNodes() async {
    final allNodes = await (_api as LocalDataSource).getAllNodes();

    // Build stream apiId→slug lookup from _slugToApiId (populated by initialize())
    final streamIdToSlug = <int, String>{};
    for (final s in _streams) {
      final apiId = _slugToApiId[s.id];
      if (apiId != null) streamIdToSlug[apiId] = s.id;
    }

    // Build node apiId→slug reverse lookup
    final nodeIdToSlug = <int, String>{};
    for (final n in allNodes) {
      final slug = n['slug'] as String;
      final apiId = n['id'] as int;
      _slugToApiId[slug] = apiId;
      nodeIdToSlug[apiId] = slug;
    }

    // Build stream categoryIds collectors
    final streamCategories = <String, List<String>>{};

    // Single pass: create nodes with child links
    for (final n in allNodes) {
      final slug = n['slug'] as String;
      final childIds = (n['child_ids'] as List? ?? []);
      final childSlugs = <String>[];
      for (final cid in childIds) {
        final cs = nodeIdToSlug[cid as int];
        if (cs != null) childSlugs.add(cs);
      }

      _nodesMap[slug] = CareerNode(
        id: slug,
        name: n['name'] as String,
        intro: n['intro'] as String?,
        parentId: n['parent_id'] == null
            ? null
            : nodeIdToSlug[n['parent_id'] as int],
        childIds: childSlugs,
        childCount: childIds.length,
      );
      _fetchedChildren.add(slug);

      // Collect root nodes per stream
      if (n['parent_id'] == null) {
        final streamSlug = streamIdToSlug[n['stream_id'] as int];
        if (streamSlug != null) {
          (streamCategories[streamSlug] ??= []).add(slug);
        }
      }
    }

    // Wire stream categoryIds
    for (int i = 0; i < _streams.length; i++) {
      final cats = streamCategories[_streams[i].id];
      if (cats != null) {
        _streams[i] = StreamModel(
          id: _streams[i].id,
          name: _streams[i].name,
          intro: _streams[i].intro,
          rootNodeCount: _streams[i].rootNodeCount,
          categoryIds: cats,
        );
        _fetchedStreamCategories.add(_streams[i].id);
      }
    }
  }

  // ── lazy loaders ───────────────────────────────────────────────────────────
  // The bundled database cannot change while the app runs, and its per-node
  // queries return no child ids, so local mode never refetches loaded nodes.

  final Set<String> _fetchedStreamCategories = {};
  final Set<String> _fetchedChildren = {};

  /// Fetches and caches the root nodes for [streamSlug].
  /// Pass [forceRefresh] to bypass both service- and HTTP-level caches.
  Future<List<CareerNode>> fetchStreamCategories(
    String streamSlug, {
    bool forceRefresh = false,
  }) async {
    if ((isLocal || !forceRefresh) &&
        _fetchedStreamCategories.contains(streamSlug)) {
      return getCategoriesForStream(streamSlug);
    }
    _fetchedStreamCategories.remove(streamSlug);

    final apiId = _slugToApiId[streamSlug];
    if (apiId == null) return [];

    final List<Map<String, dynamic>> rootNodes;
    try {
      rootNodes = await _api.getStreamRootNodes(
        apiId,
        forceRefresh: forceRefresh,
      );
    } catch (e) {
      throw const ServerDownException();
    }
    final slugs = <String>[];
    for (final n in rootNodes) {
      final slug = n['slug'] as String;
      _slugToApiId[slug] = n['id'] as int;
      _nodesMap[slug] = CareerNode(
        id: slug,
        name: n['name'] as String,
        intro: n['intro'] as String?,
        childCount: (n['child_ids'] as List? ?? []).length,
      );
      slugs.add(slug);
    }

    final idx = _streams.indexWhere((s) => s.id == streamSlug);
    if (idx >= 0) {
      _streams[idx] = StreamModel(
        id: _streams[idx].id,
        name: _streams[idx].name,
        intro: _streams[idx].intro,
        rootNodeCount: _streams[idx].rootNodeCount,
        categoryIds: slugs,
      );
    }
    _fetchedStreamCategories.add(streamSlug);
    return getCategoriesForStream(streamSlug);
  }

  /// Fetches and caches the children of [nodeSlug].
  /// Pass [forceRefresh] to bypass both service- and HTTP-level caches.
  Future<List<CareerNode>> fetchChildrenOf(
    String nodeSlug, {
    bool forceRefresh = false,
  }) async {
    if ((isLocal || !forceRefresh) && _fetchedChildren.contains(nodeSlug)) {
      return getChildrenOf(nodeSlug);
    }
    _fetchedChildren.remove(nodeSlug);

    final apiId = _slugToApiId[nodeSlug];
    if (apiId == null) return [];

    final List<Map<String, dynamic>> childrenRaw;
    try {
      childrenRaw = await _api.getNodeChildren(
        apiId,
        forceRefresh: forceRefresh,
      );
    } catch (e) {
      throw const ServerDownException();
    }
    final childSlugs = <String>[];
    for (final c in childrenRaw) {
      final slug = c['slug'] as String;
      _slugToApiId[slug] = c['id'] as int;
      _nodesMap[slug] = CareerNode(
        id: slug,
        name: c['name'] as String,
        intro: c['intro'] as String?,
        childCount: (c['child_ids'] as List? ?? []).length,
      );
      childSlugs.add(slug);
    }

    // Update parent's childIds so getChildrenOf() works from cache
    final parent = _nodesMap[nodeSlug];
    if (parent != null) {
      _nodesMap[nodeSlug] = CareerNode(
        id: parent.id,
        name: parent.name,
        intro: parent.intro,
        childIds: childSlugs,
        childCount: parent.childCount,
      );
    }
    _fetchedChildren.add(nodeSlug);
    return getChildrenOf(nodeSlug);
  }

  // ── synchronous accessors (unchanged public interface) ─────────────────────

  List<StreamModel> getAllStreams() => List.unmodifiable(_streams);

  List<CareerNode> getCategoriesForStream(String streamId) {
    final stream = _streams.cast<StreamModel?>().firstWhere(
      (s) => s!.id == streamId,
      orElse: () => null,
    );
    if (stream == null) return [];
    return stream.categoryIds
        .map((id) => _nodesMap[id])
        .whereType<CareerNode>()
        .toList();
  }

  List<CareerNode> getChildrenOf(String nodeId) {
    final node = _nodesMap[nodeId];
    if (node == null) return [];
    return node.childIds
        .map((id) => _nodesMap[id])
        .whereType<CareerNode>()
        .toList();
  }

  CareerNode? getNodeById(String nodeId) => _nodesMap[nodeId];

  List<CareerNode> getAllNodes() => List.unmodifiable(_nodesMap.values);

  /// Up to [limit] careers with [query] at the start of a word in the name, so
  /// "MBA" does not list "Embassy". Only when there are none does it look
  /// inside words ("chemist" in "Biochemist").
  List<CareerNode> searchNodes(String query, {int limit = 50}) {
    final text = query.trim();
    if (text.isEmpty) return [];
    List<CareerNode> matching(String pattern) {
      final regExp = RegExp(pattern, caseSensitive: false, unicode: true);
      return _nodesMap.values
          .where((n) => regExp.hasMatch(n.name))
          .take(limit)
          .toList();
    }

    final escaped = RegExp.escape(text);
    final atWordStart = matching('(?<![\\p{L}\\p{N}])$escaped');
    return atWordStart.isNotEmpty ? atWordStart : matching(escaped);
  }

  // ── depth computation ──────────────────────────────────────────────────────

  /// Returns the maximum depth from [nodeId] to any leaf descendant.
  /// Returns 0 for leaf nodes, null if the node doesn't exist or tree
  /// is incomplete (API mode with unfetched children).
  int? getMaxDepthFrom(String nodeId) {
    if (!isLocal) return null;
    final node = _nodesMap[nodeId];
    if (node == null) return null;
    return _depthDfs(nodeId, <String>{});
  }

  int _depthDfs(String nodeId, Set<String> visited) {
    if (visited.contains(nodeId)) return 0;
    visited.add(nodeId);
    final node = _nodesMap[nodeId];
    if (node == null || node.childIds.isEmpty) return 0;
    int maxChild = 0;
    for (final childId in node.childIds) {
      final d = _depthDfs(childId, visited);
      if (d > maxChild) maxChild = d;
    }
    return maxChild + 1;
  }

  // ── resource accessors ─────────────────────────────────────────────────────

  /// Get a book by its API ID.
  Book? getBookById(int id) => _booksMap[id];

  /// Get all cached books.
  List<Book> getAllBooks() => List.unmodifiable(_booksMap.values);

  /// Get an institute by its API ID.
  Institute? getInstituteById(int id) => _institutesMap[id];

  /// Get all cached institutes.
  List<Institute> getAllInstitutes() =>
      List.unmodifiable(_institutesMap.values);

  /// Get a job sector by its API ID.
  JobSector? getJobSectorById(int id) => _jobSectorsMap[id];

  /// Get all cached job sectors.
  List<JobSector> getAllJobSectors() =>
      List.unmodifiable(_jobSectorsMap.values);

  // ── new async accessor ─────────────────────────────────────────────────────

  /// Fetches rich leaf-node details (books, institutes, job sectors) from the
  /// backend. Returns null when no details are stored for this node.
  Future<LeafDetails?> getLeafDetails(
    String nodeId, {
    bool forceRefresh = false,
  }) async {
    final apiId = _slugToApiId[nodeId];
    if (apiId == null) return null;
    try {
      final data = await _api.getNodeDetails(apiId, forceRefresh: forceRefresh);
      return LeafDetails.fromJson(data);
    } on ApiException catch (e) {
      if (e.statusCode == 404) return null;
      throw const ServerDownException();
    } on Exception {
      if (_api is LocalDataSource) rethrow;
      throw const ServerDownException();
    }
  }

  // ── testing helper ─────────────────────────────────────────────────────────

  @visibleForTesting
  void initializeWithData(
    List<StreamModel> streams,
    Map<String, CareerNode> nodes,
  ) {
    _streams = streams;
    _nodesMap = nodes;
    _initFuture = Future.value();
    for (final stream in streams) {
      _fetchedStreamCategories.add(stream.id);
    }
    for (final nodeId in nodes.keys) {
      _fetchedChildren.add(nodeId);
    }
  }
}
