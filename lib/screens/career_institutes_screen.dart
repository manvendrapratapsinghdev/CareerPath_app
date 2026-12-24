import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../models/institute.dart';
import '../models/institute_location_filter.dart';
import '../services/course_display.dart';
import '../services/course_levels.dart';
import '../services/institute_catalog_service.dart';
import '../services/location_service.dart';
import '../widgets/empty_state.dart';
import '../widgets/institute_listing_card.dart';
import '../widgets/page_transitions.dart';
import '../widgets/shimmer_loading.dart';
import 'institute_detail_screen.dart';
import 'institute_ladder_screen.dart' show StateFilterPage;
import 'institute_location_filter_sheet.dart';

/// Every institute of one career, those with a course for it first.
class CareerInstitutesScreen extends StatefulWidget {
  final String careerName;

  /// The career's institutes, as counted on its card.
  final List<Institute> institutes;
  final InstituteCatalogService catalog;

  /// Null hides the state filter.
  final LocationService? locations;
  final SharedPreferences? prefs;

  /// Prefers this subject's NIRF category when ranking.
  final String? domainSlug;

  const CareerInstitutesScreen({
    super.key,
    required this.careerName,
    required this.institutes,
    required this.catalog,
    this.locations,
    this.prefs,
    this.domainSlug,
  });

  @override
  State<CareerInstitutesScreen> createState() => _CareerInstitutesScreenState();
}

class _CareerInstitutesScreenState extends State<CareerInstitutesScreen> {
  final _search = TextEditingController();
  late Future<List<CareerInstitute>> _items = _load();
  InstituteLocationFilter _location = const InstituteLocationFilter();
  Set<String> _levels = const {};

  @override
  void initState() {
    super.initState();
    if (widget.locations == null) return;
    // The state chosen on the College ladder, so both lists agree.
    final saved = InstituteLocationFilter.decode(
      widget.prefs?.getString(instituteLocationPreferenceKey),
    );
    _location = InstituteLocationFilter(
      stateCode: saved.stateCode,
      stateName: saved.stateName,
    );
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<List<CareerInstitute>> _load() async {
    await widget.locations?.ensureLoaded();
    return widget.catalog.careerInstitutes(
      widget.institutes,
      domainSlug: widget.domainSlug,
    );
  }

  Future<void> _setLocation(InstituteLocationFilter location) async {
    setState(() => _location = location);
    final prefs = widget.prefs ?? await SharedPreferences.getInstance();
    await prefs.setString(instituteLocationPreferenceKey, location.encode());
  }

  Future<void> _chooseState() async {
    final next = await Navigator.push<InstituteLocationFilter>(
      context,
      MaterialPageRoute(
        fullscreenDialog: true,
        builder: (_) =>
            StateFilterPage(locations: widget.locations!, initial: _location),
      ),
    );
    if (next != null && mounted) await _setLocation(next);
  }

  void _clearFilters() {
    _search.clear();
    _levels = const {};
    _setLocation(const InstituteLocationFilter());
  }

  void _open(CareerInstitute item) => Navigator.push(
    context,
    SmoothPageRoute(
      page: InstituteDetailScreen(
        instituteId: item.listing.instituteId,
        catalog: widget.catalog,
        careerName: widget.careerName,
        careerCourses: item.courses,
        domainSlug: widget.domainSlug,
      ),
    ),
  );

  static Set<String> _levelsOf(CareerInstitute item) => {
    for (final course in item.courses) ...CourseLevels.ofCourse(course.level),
  };

  List<CareerInstitute> _filtered(List<CareerInstitute> items) {
    final words = _search.text
        .toLowerCase()
        .split(RegExp(r'\s+'))
        .where((word) => word.isNotEmpty);
    return items.where((item) {
      final listing = item.listing;
      if (_levels.isNotEmpty && _levelsOf(item).intersection(_levels).isEmpty) {
        return false;
      }
      if (!_location.isAllIndia) {
        // A department counts as its parent, so its own place counts too.
        final records = widget.catalog.recordsOf(listing.instituteId);
        if (!records.any(
          (record) => widget.locations!.matchesFilter(_location, record),
        )) {
          return false;
        }
      }
      if (words.isEmpty) return true;
      final text = [
        listing.name,
        listing.city,
        listing.state,
        ...item.courses.map(CourseDisplay.title),
      ].whereType<String>().join(' ').toLowerCase();
      return words.every(text.contains);
    }).toList();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(widget.careerName)),
    body: FutureBuilder<List<CareerInstitute>>(
      future: _items,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Padding(
            padding: AppSpacing.pagePadding,
            child: SkeletonList(itemCount: 4),
          );
        }
        if (snapshot.hasError) {
          return ErrorState(
            onRetry: () => setState(() {
              _items = _load();
            }),
          );
        }
        return _buildList(context, snapshot.data!);
      },
    ),
  );

  Widget _buildList(BuildContext context, List<CareerInstitute> all) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final shown = _filtered(all);
    final withCourses = shown
        .where((item) => item.courses.isNotEmpty)
        .toList(growable: false);
    final withoutCourses = shown.sublist(withCourses.length);
    final searching = _search.text.trim().isNotEmpty || _levels.isNotEmpty;

    // Built only when scrolled to: the longest list has over 100 institutes.
    final rows = <Widget Function()>[
      () => _buildFilters(l10n, all),
      if (shown.isEmpty)
        () => searching
            ? EmptyState(
                icon: Icons.search_off_rounded,
                title: l10n.search_noResultsTitle,
                actionLabel: l10n.institute_clearFilters,
                onAction: _clearFilters,
              )
            : EmptyState(
                icon: Icons.location_off_outlined,
                title: l10n.institute_noneInState(_location.stateName ?? ''),
                subtitle: l10n.institute_noneInStateHint(all.length),
                actionLabel: l10n.institute_showAllIndia,
                onAction: _clearFilters,
              )
      else ...[
        () => Padding(
          padding: const EdgeInsets.only(top: AppSpacing.sm),
          child: Text(
            searching || !_location.isAllIndia
                ? l10n.institute_shownOfTotal(shown.length, all.length)
                : l10n.sub_institutesCount(all.length),
            style: theme.textTheme.labelLarge,
          ),
        ),
        () => Text(
          l10n.institute_mappedLocationDisclaimer,
          style: theme.textTheme.bodySmall?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
      ],
      for (final (items, title) in [
        (withCourses, l10n.institute_withCourses(withCourses.length)),
        (withoutCourses, l10n.institute_withoutCourses(withoutCourses.length)),
      ])
        if (items.isNotEmpty) ...[
          () => Padding(
            padding: const EdgeInsets.only(
              top: AppSpacing.lg,
              bottom: AppSpacing.sm,
            ),
            child: Semantics(
              header: true,
              child: Text(title, style: theme.textTheme.titleMedium),
            ),
          ),
          for (final item in items)
            () => Padding(
              padding: const EdgeInsets.only(bottom: AppSpacing.sm),
              child: InstituteListingCard(
                listing: item.listing,
                courseCount: item.courses.length,
                showLocationNote: false,
                onTap: () => _open(item),
              ),
            ),
        ],
    ];

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.base,
            AppSpacing.base,
            AppSpacing.base,
            AppSpacing.sm,
          ),
          child: TextField(
            key: const Key('career-institutes-search'),
            controller: _search,
            onChanged: (_) => setState(() {}),
            textInputAction: TextInputAction.search,
            decoration: InputDecoration(
              hintText: l10n.institute_searchHint,
              prefixIcon: const Icon(Icons.search_rounded),
              suffixIcon: _search.text.isEmpty
                  ? null
                  : IconButton(
                      tooltip: l10n.institute_clear,
                      onPressed: () => setState(_search.clear),
                      icon: const Icon(Icons.close_rounded),
                    ),
            ),
          ),
        ),
        Expanded(
          child: ListView.builder(
            key: const Key('career-institutes-list'),
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.base,
              0,
              AppSpacing.base,
              AppSpacing.xl,
            ),
            keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
            itemCount: rows.length,
            itemBuilder: (_, index) => rows[index](),
          ),
        ),
      ],
    );
  }

  Widget _buildFilters(AppLocalizations l10n, List<CareerInstitute> all) {
    final present = {for (final item in all) ..._levelsOf(item)};
    final levels = [
      (CourseLevels.ug, l10n.course_levelUg),
      (CourseLevels.integrated, l10n.course_levelIntegrated),
      (CourseLevels.pg, l10n.course_levelPg),
      (CourseLevels.doctoral, l10n.course_levelDoctoral),
      (CourseLevels.diploma, l10n.course_levelDiploma),
      (CourseLevels.certificate, l10n.course_levelCertificate),
    ].where((level) => present.contains(level.$1)).toList();
    return Wrap(
      spacing: AppSpacing.sm,
      children: [
        if (widget.locations != null)
          InputChip(
            key: const Key('career-institutes-state'),
            avatar: const Icon(Icons.location_on_outlined),
            showCheckmark: false,
            selected: !_location.isAllIndia,
            label: Text(
              l10n.institute_stateChip(
                _location.stateName ?? l10n.institute_allIndia,
              ),
            ),
            onPressed: _chooseState,
            onDeleted: _location.isAllIndia
                ? null
                : () => _setLocation(const InstituteLocationFilter()),
            deleteButtonTooltipMessage: l10n.institute_showAllIndia,
          ),
        if (levels.length > 1)
          MenuAnchor(
            menuChildren: [
              for (final (level, label) in levels)
                CheckboxMenuButton(
                  closeOnActivate: false,
                  value: _levels.contains(level),
                  onChanged: (_) => setState(
                    () => _levels = _levels.contains(level)
                        ? _levels.difference({level})
                        : {..._levels, level},
                  ),
                  child: Text(
                    label,
                    key: Key('career-institutes-level-$level'),
                  ),
                ),
            ],
            builder: (_, menu, _) => FilterChip(
              key: const Key('career-institutes-level'),
              avatar: const Icon(Icons.school_outlined),
              showCheckmark: false,
              selected: _levels.isNotEmpty,
              label: Text(
                _levels.isEmpty
                    ? l10n.institute_studyLevel
                    : '${l10n.institute_studyLevel} (${_levels.length})',
              ),
              onSelected: (_) => menu.isOpen ? menu.close() : menu.open(),
            ),
          ),
      ],
    );
  }
}
