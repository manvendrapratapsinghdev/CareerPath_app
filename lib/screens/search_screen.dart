import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:shared_preferences/shared_preferences.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../models/breadcrumb_entry.dart';
import '../models/career_node.dart';
import '../services/analytics_service.dart';
import '../services/bookmark_service.dart';
import '../services/career_data_service.dart';
import '../services/institute_catalog_service.dart';
import '../services/location_service.dart';
import '../services/route_service.dart';
import '../services/search_aliases.dart';
import '../widgets/accent_icon_box.dart';
import '../widgets/empty_state.dart';
import '../widgets/institute_listing_card.dart';
import '../widgets/page_transitions.dart';
import 'institute_detail_screen.dart';
import 'resource_list_screen.dart';
import 'sub_option_screen.dart';

class SearchScreen extends StatefulWidget {
  final CareerDataService careerDataService;
  final BookmarkService bookmarkService;
  final AnalyticsService? analyticsService;
  final InstituteCatalogService? instituteCatalog;
  final LocationService? locationService;
  final RouteService? routeService;
  final SharedPreferences? prefs;

  const SearchScreen({
    super.key,
    required this.careerDataService,
    required this.bookmarkService,
    this.analyticsService,
    this.instituteCatalog,
    this.locationService,
    this.routeService,
    this.prefs,
  });

  @override
  State<SearchScreen> createState() => _SearchScreenState();
}

class _SearchScreenState extends State<SearchScreen> {
  static const _firstInstitutes = 5;
  static const _maxInstitutes = 20;

  final _controller = TextEditingController();
  List<CareerNode> _results = [];
  List<InstituteListing> _institutes = [];

  /// From the first key press until both lists are ready, so "No results"
  /// does not flash up in between.
  bool _searching = false;
  Timer? _debounce;
  late final Future<SearchAliases?> _aliases = _loadAliases();

  @override
  void initState() {
    super.initState();
    widget.analyticsService?.logScreenView('search');
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _controller.dispose();
    super.dispose();
  }

  void _onSearch(String query) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 300), () async {
      final results = widget.careerDataService.searchNodes(query);
      if (mounted) setState(() => _results = results);
      final institutes = await _findInstitutes(query);
      // The student typed on meanwhile: a newer search is on its way.
      if (!mounted || query != _controller.text) return;
      setState(() {
        _institutes = institutes;
        _searching = false;
      });
      if (query.trim().isNotEmpty) {
        widget.analyticsService?.logSearch(
          query,
          results.length + institutes.length,
        );
      }
    });
    // Immediately update to show/hide clear button
    setState(() => _searching = true);
  }

  Future<SearchAliases?> _loadAliases() async {
    try {
      return SearchAliases.parse(
        await rootBundle.loadString(SearchAliases.asset),
      );
    } on Object catch (error) {
      debugPrint('[Search] aliases off (${error.runtimeType})');
      return null;
    }
  }

  /// The best matching institutes that have a page, each once: a department
  /// counts as its institute; family summaries and hidden rows are left out.
  Future<List<InstituteListing>> _findInstitutes(String query) async {
    final catalog = widget.instituteCatalog;
    if (catalog == null || query.trim().isEmpty) return const [];
    try {
      await catalog.ensureLoaded();
      await catalog.ensureLocationsLoaded();
      // "nit" and "aiims" stand for names no record spells that way.
      final expanded = (await _aliases)?.expand(query) ?? query;
      final ids = {
        // A subject's ranked colleges, then the others. Asked with the
        // student's own words: "aiims" alone is a name, not a ranking.
        for (final listing
            in await catalog.ladderSearch(query, limit: _maxInstitutes) ??
                const <InstituteListing>[])
          listing.instituteId,
        for (final record in catalog.search(
          expanded,
          limit: catalog.records.length,
        ))
          ?catalog.publicInstituteId(record.institute.id),
      };
      final listings = await Future.wait(
        ids.take(_maxInstitutes).map(catalog.displayInfo),
      );
      return listings.nonNulls.toList();
    } on Object catch (error) {
      debugPrint('[Search] institutes off (${error.runtimeType})');
      return const [];
    }
  }

  Widget _instituteCard(
    InstituteListing listing, {
    bool showLocationNote = true,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: AppSpacing.sm),
    child: InstituteListingCard(
      listing: listing,
      showLocationNote: showLocationNote,
      onTap: () => Navigator.push(
        context,
        SmoothPageRoute(
          page: InstituteDetailScreen(
            instituteId: listing.instituteId,
            catalog: widget.instituteCatalog!,
          ),
        ),
      ),
    ),
  );

  void _showMoreInstitutes(AppLocalizations l) => Navigator.push(
    context,
    SmoothPageRoute(
      page: ResourceListScreen(
        title: l.institute_heading,
        searchHint: l.home_searchTooltip,
        noResultsTitle: l.search_noResultsTitle,
        noResultsSubtitle: '',
        items: _institutes,
        searchableText: (listing) => [
          listing.name,
          listing.city,
          listing.state,
        ].whereType<String>().join(' '),
        itemBuilder: _instituteCard,
      ),
    ),
  );

  void _navigateToNode(CareerNode node) {
    widget.analyticsService?.logNodeTapped(node.name, isLeaf: node.isLeaf);
    Navigator.push(
      context,
      SmoothPageRoute(
        page: SubOptionScreen(
          careerDataService: widget.careerDataService,
          bookmarkService: widget.bookmarkService,
          analyticsService: widget.analyticsService,
          instituteCatalog: widget.instituteCatalog,
          locationService: widget.locationService,
          routeService: widget.routeService,
          prefs: widget.prefs,
          nodeId: node.id,
          breadcrumbs: [BreadcrumbEntry(nodeId: node.id, label: node.name)],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: TextField(
          controller: _controller,
          autofocus: true,
          onChanged: _onSearch,
          decoration: InputDecoration(
            hintText: l.search_hint,
            border: InputBorder.none,
            hintStyle: TextStyle(color: colorScheme.onSurfaceVariant),
          ),
          style: Theme.of(context).textTheme.bodyLarge,
        ),
        actions: [
          if (_controller.text.isNotEmpty)
            IconButton(
              tooltip: MaterialLocalizations.of(context).deleteButtonTooltip,
              onPressed: () {
                _controller.clear();
                _onSearch('');
              },
              icon: const Icon(Icons.close_rounded),
            ),
        ],
      ),
      body: _buildBody(colorScheme),
    );
  }

  Widget _buildBody(ColorScheme colorScheme) {
    final l = AppLocalizations.of(context)!;
    if (_controller.text.isEmpty) {
      return EmptyState(
        icon: Icons.search_rounded,
        title: l.search_emptyTitle,
        subtitle: l.search_emptySubtitle,
      );
    }

    if (_results.isEmpty && _institutes.isEmpty) {
      if (_searching) return const Center(child: CircularProgressIndicator());
      return EmptyState(
        icon: Icons.search_off_rounded,
        title: l.search_noResultsTitle,
        subtitle: l.search_noResultsSubtitle,
      );
    }

    return ListView(
      padding: AppSpacing.pagePadding,
      children: [
        for (final node in _results) _careerCard(node, l, colorScheme),
        if (_institutes.isNotEmpty) ...[
          Padding(
            padding: const EdgeInsets.only(top: AppSpacing.sm),
            child: Semantics(
              header: true,
              child: Text(
                l.institute_heading,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.only(bottom: AppSpacing.sm),
            child: Text(
              l.institute_mappedLocationDisclaimer,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: colorScheme.onSurfaceVariant,
              ),
            ),
          ),
          for (final listing in _institutes.take(_firstInstitutes))
            _instituteCard(listing, showLocationNote: false),
          if (_institutes.length > _firstInstitutes)
            TextButton(
              onPressed: () => _showMoreInstitutes(l),
              child: Text(l.institute_showMore),
            ),
        ],
      ],
    );
  }

  Widget _careerCard(
    CareerNode node,
    AppLocalizations l,
    ColorScheme colorScheme,
  ) => Padding(
    padding: const EdgeInsets.only(bottom: AppSpacing.sm),
    child: Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _navigateToNode(node),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.base),
          child: Row(
            children: [
              AccentIconBox(
                icon: node.isLeaf
                    ? Icons.star_rounded
                    : Icons.account_tree_outlined,
                color: node.isLeaf ? AppColors.warning : colorScheme.primary,
              ),
              const SizedBox(width: AppSpacing.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      node.name,
                      style: Theme.of(context).textTheme.titleSmall,
                    ),
                    const SizedBox(height: 2),
                    Text(
                      node.isLeaf
                          ? l.search_careerEndpoint
                          : l.search_optionsAhead(node.childCount),
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
              Icon(
                Icons.chevron_right_rounded,
                color: colorScheme.onSurfaceVariant,
              ),
            ],
          ),
        ),
      ),
    ),
  );
}
