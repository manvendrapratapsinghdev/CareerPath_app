import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../models/institute_location_filter.dart';
import '../models/institution_group.dart';
import '../models/institution_family.dart';
import '../services/institute_catalog_service.dart';
import '../services/location_service.dart';
import '../services/route_service.dart';
import '../widgets/choice_sheet.dart';
import '../widgets/empty_state.dart';
import '../widgets/institute_listing_card.dart';
import '../widgets/page_transitions.dart';
import '../widgets/shimmer_loading.dart';
import 'institute_detail_screen.dart';
import 'institute_location_filter_sheet.dart';
import 'resource_list_screen.dart';

class InstituteLadderScreen extends StatefulWidget {
  final String domainSlug;
  final InstituteCatalogService catalog;
  final LocationService locations;
  final RouteService routes;
  final SharedPreferences? prefs;

  const InstituteLadderScreen({
    super.key,
    required this.domainSlug,
    required this.catalog,
    required this.locations,
    required this.routes,
    this.prefs,
  });

  @override
  State<InstituteLadderScreen> createState() => _InstituteLadderScreenState();
}

class _InstituteLadderScreenState extends State<InstituteLadderScreen> {
  late InstituteLocationFilter _locationFilter;
  String? _groupCode;
  late Future<_LadderData> _data;

  @override
  void initState() {
    super.initState();
    final saved = InstituteLocationFilter.decode(
      widget.prefs?.getString(instituteLocationPreferenceKey),
    );
    _locationFilter = InstituteLocationFilter(
      stateCode: saved.stateCode,
      stateName: saved.stateName,
    );
    _data = _load();
  }

  Future<_LadderData> _load() async {
    // Keep this local SQLite read pipeline ordered. Multiple independent
    // connections are inexpensive on-device, but the shared cached database
    // can otherwise queue several nested catalog reads during a screen build.
    final route = await widget.routes.routeForDomain(widget.domainSlug);
    // Filter options are derived from the currently applicable state data, so
    // the group picker never offers groups with no records.
    final availableLadder = await widget.catalog.ladderFor(
      widget.domainSlug,
      locationFilter: _locationFilter,
    );
    final availableListings = [
      for (final rung in availableLadder) ...rung.institutes,
    ];
    final availableGroupCodes = availableListings
        .map((listing) => listing.classification?.groupCode)
        .whereType<String>()
        .toSet();
    final availableFamilySlugs = availableListings
        .map((listing) => listing.classification?.familySlug)
        .whereType<String>()
        .toSet();
    final allFamilies = await widget.catalog.getFamilies();
    final allGroups = await widget.catalog.getInstitutionGroups();
    final families = allFamilies
        .where((family) => availableFamilySlugs.contains(family.slug))
        .toList(growable: false);
    final groups = allGroups
        .where((group) => availableGroupCodes.contains(group.code))
        .toList(growable: false);
    final ladder = await widget.catalog.ladderFor(
      widget.domainSlug,
      locationFilter: _locationFilter,
      groupCode: _groupCode,
    );
    // Only the empty message needs the count for all India.
    final listedInIndia = availableListings.isNotEmpty
        ? availableListings.length
        : (await widget.catalog.ladderFor(
            widget.domainSlug,
          )).fold(0, (total, rung) => total + rung.institutes.length);
    return _LadderData(
      route: route,
      families: families,
      groups: groups,
      ladder: ladder,
      listedInIndia: listedInIndia,
    );
  }

  void _openInstitute(InstituteListing listing) {
    final id = widget.catalog.publicInstituteId(listing.instituteId);
    if (id == null) return;
    Navigator.push(
      context,
      SmoothPageRoute(
        page: InstituteDetailScreen(
          instituteId: id,
          catalog: widget.catalog,
          domainSlug: widget.domainSlug,
        ),
      ),
    );
  }

  Future<void> _chooseState() async {
    final next = await showStateSheet(
      context,
      locations: widget.locations,
      selected: _locationFilter,
    );
    if (next != null) await _setFilters(next, _groupCode);
  }

  Future<void> _chooseGroup(List<InstitutionGroup> groups) async {
    final l10n = AppLocalizations.of(context)!;
    final choice = await showChoiceSheet<String?>(
      context,
      title: l10n.institute_groupLabel,
      selected: _groupCode,
      choices: [
        (
          key: const Key('ladder-group-all'),
          value: null,
          label: l10n.institute_allLabel(l10n.institute_groupLabel),
        ),
        for (final group in groups)
          (
            key: Key('ladder-group-option-${group.code}'),
            value: group.code,
            label: group.name,
          ),
      ],
    );
    if (choice != null) await _setFilters(_locationFilter, choice.value);
  }

  Future<void> _setFilters(
    InstituteLocationFilter location,
    String? groupCode,
  ) async {
    if (!mounted) return;
    setState(() {
      _locationFilter = location;
      _groupCode = groupCode;
      _data = _load();
    });
    final prefs = widget.prefs ?? await SharedPreferences.getInstance();
    await prefs.setString(instituteLocationPreferenceKey, location.encode());
  }

  void _clearFilters() => _setFilters(const InstituteLocationFilter(), null);

  void _showAll(LadderTier rung) {
    final l10n = AppLocalizations.of(context)!;
    Navigator.push(
      context,
      SmoothPageRoute(
        page: ResourceListScreen<InstituteListing>(
          title: rung.tier.label,
          searchHint: l10n.home_searchTooltip,
          noResultsTitle: l10n.search_noResultsTitle,
          noResultsSubtitle: '',
          items: rung.institutes,
          searchableText: (listing) => [
            listing.name,
            listing.city,
            listing.state,
          ].whereType<String>().join(' '),
          itemBuilder: (listing) => Padding(
            padding: const EdgeInsets.only(bottom: AppSpacing.sm),
            child: _row(listing),
          ),
        ),
      ),
    );
  }

  InstituteListingCard _row(
    InstituteListing listing, {
    bool isFirst = true,
    bool isLast = true,
  }) => InstituteListingCard(
    listing: listing,
    showGroup: false,
    isFirst: isFirst,
    isLast: isLast,
    onTap: () => _openInstitute(listing),
  );

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return Scaffold(
      appBar: AppBar(
        title: FutureBuilder<_LadderData>(
          future: _data,
          builder: (context, snapshot) => Text(
            snapshot.data?.route?.hasCollegeLadder == false
                ? l10n.institute_stepsTitle
                : l10n.institute_ladderTitle,
          ),
        ),
      ),
      body: FutureBuilder<_LadderData>(
        future: _data,
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return ErrorState(
              message: l10n.institute_ladderLoadError,
              onRetry: () => setState(() {
                _data = _load();
              }),
            );
          }
          const loading = Padding(
            padding: AppSpacing.pagePadding,
            child: SkeletonList(itemCount: 4),
          );
          // Kept from the last load, so the filters stay while a new one runs.
          final data = snapshot.data;
          if (data == null) return loading;
          final route = data.route;
          if (route == null) {
            return Center(child: Text(l10n.institute_noRouteData));
          }
          if (!route.hasCollegeLadder) return _buildSteps(route);
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _buildFilters(data),
              Expanded(
                child: snapshot.connectionState == ConnectionState.waiting
                    ? loading
                    : _buildLadder(data),
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _buildFilters(_LadderData data) {
    final l10n = AppLocalizations.of(context)!;
    return Padding(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.base,
        vertical: AppSpacing.xs,
      ),
      child: Wrap(
        spacing: AppSpacing.sm,
        children: [
          _FilterChip(
            key: const Key('ladder-state'),
            icon: Icons.location_on_outlined,
            label: _locationFilter.stateName ?? l10n.institute_allIndia,
            chooseLabel: l10n.institute_stateOrUnionTerritory,
            onChoose: _chooseState,
            clearLabel: l10n.institute_showAllIndia,
            onClear: _locationFilter.isAllIndia
                ? null
                : () =>
                      _setFilters(const InstituteLocationFilter(), _groupCode),
          ),
          _FilterChip(
            key: const Key('ladder-group'),
            icon: Icons.layers_outlined,
            label: _groupName(data) ?? l10n.institute_groupLabel,
            chooseLabel: l10n.institute_groupLabel,
            onChoose: () => _chooseGroup(data.groups),
            clearLabel: l10n.institute_clear,
            onClear: _groupCode == null
                ? null
                : () => _setFilters(_locationFilter, null),
          ),
        ],
      ),
    );
  }

  Widget _buildLadder(_LadderData data) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final rungs = [
      for (final rung in data.ladder)
        if (rung.institutes.isNotEmpty) rung,
    ];
    if (rungs.isEmpty) return _buildEmpty(data);
    final familiesBySlug = {
      for (final family in data.families) family.slug: family,
    };
    // Built only when scrolled to.
    final rows = <Widget Function()>[
      () => Padding(
        key: const Key('ladder-overview'),
        padding: const EdgeInsets.only(top: AppSpacing.sm),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Semantics(
              header: true,
              child: Text(
                data.route!.domain.name,
                style: theme.textTheme.headlineSmall,
              ),
            ),
            Text(
              l10n.sub_institutesCount(
                rungs.fold(0, (total, rung) => total + rung.institutes.length),
              ),
              style: theme.textTheme.bodyMedium?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
          ],
        ),
      ),
      for (final rung in rungs) ...[
        () => _RungHeader(rung: rung, familiesBySlug: familiesBySlug),
        // A rung on its own is shown whole.
        for (final (index, listing) in _shownOf(rung, rungs.length).indexed)
          () => _row(
            listing,
            isFirst: index == 0,
            isLast: index == _shownOf(rung, rungs.length).length - 1,
          ),
        if (_shownOf(rung, rungs.length).length < rung.institutes.length)
          () => Align(
            alignment: AlignmentDirectional.centerEnd,
            child: TextButton(
              key: Key('ladder-all-${rung.tier.tier}'),
              onPressed: () => _showAll(rung),
              child: Text(l10n.institute_showAll(rung.institutes.length)),
            ),
          ),
      ],
      () => Padding(
        padding: const EdgeInsets.only(top: AppSpacing.xl),
        child: Text(
          l10n.institute_mappedLocationDisclaimer,
          style: theme.textTheme.bodySmall,
        ),
      ),
    ];
    return ListView.builder(
      key: const Key('ladder-list'),
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.base,
        0,
        AppSpacing.base,
        AppSpacing.xxl,
      ),
      itemCount: rows.length,
      itemBuilder: (_, index) => rows[index](),
    );
  }

  static const _firstInstitutes = 3;

  static List<InstituteListing> _shownOf(LadderTier rung, int rungCount) =>
      rungCount == 1 || rung.institutes.length <= _firstInstitutes + 1
      ? rung.institutes
      : rung.institutes.sublist(0, _firstInstitutes);

  Widget _buildEmpty(_LadderData data) {
    final l10n = AppLocalizations.of(context)!;
    final stateName = _locationFilter.stateName;
    if (stateName != null && _groupCode == null && data.listedInIndia > 0) {
      return EmptyState(
        icon: Icons.location_off_outlined,
        title: l10n.institute_noneInState(stateName),
        subtitle: l10n.institute_noneInStateLadderHint(data.listedInIndia),
        actionLabel: l10n.institute_showAllIndia,
        onAction: _clearFilters,
      );
    }
    return EmptyState(
      icon: Icons.search_off_rounded,
      title: l10n.institute_noListedInTier,
      actionLabel: l10n.institute_clearFilters,
      onAction: _locationFilter.isAllIndia && _groupCode == null
          ? null
          : _clearFilters,
    );
  }

  String? _groupName(_LadderData data) {
    if (_groupCode == null) return null;
    for (final group in data.groups) {
      if (group.code == _groupCode) return group.name;
    }
    return _groupCode;
  }

  Widget _buildSteps(CareerRoute route) {
    final l10n = AppLocalizations.of(context)!;
    final domain = route.domain;
    final bodies = domain.regulatorList;
    final exams = route.entryExams;
    final steps = <({String title, String detail, IconData icon})>[
      if (bodies.isNotEmpty)
        (
          title: l10n.institute_chooseProfessionalBody,
          detail: bodies.join(' · '),
          icon: Icons.account_balance_outlined,
        ),
      if (exams.isNotEmpty)
        (
          title: route.type == RouteType.exam
              ? l10n.institute_relevantExams
              : l10n.institute_entryRoutes,
          detail: exams.join(' · '),
          icon: Icons.assignment_outlined,
        ),
    ];
    if (steps.isEmpty) {
      steps.add((
        title: l10n.institute_checkOfficialRoute,
        detail: l10n.institute_entryRequirementsVary,
        icon: Icons.info_outline,
      ));
    }
    return ListView(
      padding: AppSpacing.pagePadding,
      children: [
        Text(domain.name, style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: AppSpacing.xs),
        Text(l10n.institute_stepsAndEntryRoutes),
        const SizedBox(height: AppSpacing.lg),
        for (var index = 0; index < steps.length; index++)
          _RouteStepCard(index: index + 1, step: steps[index]),
        if (route.type == RouteType.professionalBody &&
            domain.slug == 'ca_cma_cs') ...[
          const SizedBox(height: AppSpacing.sm),
          Text(l10n.institute_caCmaCsNote),
        ],
      ],
    );
  }
}

/// Opens a list of choices; a chosen one can be cleared on the chip.
class _FilterChip extends StatelessWidget {
  final IconData icon;
  final String label;
  final String chooseLabel;
  final VoidCallback onChoose;
  final String clearLabel;

  /// Null when nothing is chosen.
  final VoidCallback? onClear;

  const _FilterChip({
    super.key,
    required this.icon,
    required this.label,
    required this.chooseLabel,
    required this.onChoose,
    required this.clearLabel,
    required this.onClear,
  });

  @override
  Widget build(BuildContext context) => InputChip(
    avatar: Icon(icon),
    showCheckmark: false,
    selected: onClear != null,
    label: Text(label),
    onPressed: onChoose,
    onDeleted: onClear ?? onChoose,
    deleteIcon: Icon(
      onClear == null ? Icons.arrow_drop_down_rounded : Icons.close_rounded,
      size: 18,
    ),
    deleteButtonTooltipMessage: onClear == null ? chooseLabel : clearLabel,
  );
}

/// The step of the ladder a list of colleges stands on.
class _RungHeader extends StatelessWidget {
  final LadderTier rung;
  final Map<String, InstitutionFamily> familiesBySlug;

  const _RungHeader({required this.rung, required this.familiesBySlug});

  String _countLabel(AppLocalizations l10n) {
    final slugs = rung.tier.familySlugList;
    final family = slugs.length == 1 ? familiesBySlug[slugs.single] : null;
    if (family?.nationalCount case final count?) {
      return l10n.institute_coverageInIndia(count, rung.institutes.length);
    }
    return l10n.institute_coverageListed(rung.institutes.length);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    return Padding(
      key: Key('ladder-tier-${rung.tier.tier}'),
      padding: const EdgeInsets.only(top: AppSpacing.xl, bottom: AppSpacing.sm),
      child: MergeSemantics(
        child: Semantics(
          header: true,
          child: Row(
            children: [
              CircleAvatar(
                radius: 14,
                backgroundColor: theme.colorScheme.primaryContainer,
                child: Text(
                  '${rung.tier.tier}',
                  textScaler: TextScaler.noScaling,
                  style: theme.textTheme.labelLarge?.copyWith(
                    color: theme.colorScheme.onPrimaryContainer,
                  ),
                ),
              ),
              const SizedBox(width: AppSpacing.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(rung.tier.label, style: theme.textTheme.titleLarge),
                    Text(_countLabel(l10n), style: theme.textTheme.bodySmall),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RouteStepCard extends StatelessWidget {
  final int index;
  final ({String title, String detail, IconData icon}) step;

  const _RouteStepCard({required this.index, required this.step});

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.md),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          CircleAvatar(
            radius: 18,
            backgroundColor: colorScheme.primaryContainer,
            child: Text('$index'),
          ),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Card(
              margin: EdgeInsets.zero,
              child: ListTile(
                leading: Icon(step.icon),
                title: Text(step.title),
                subtitle: Text(step.detail),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _LadderData {
  final CareerRoute? route;
  final List<InstitutionFamily> families;
  final List<InstitutionGroup> groups;
  final List<LadderTier> ladder;

  /// For the empty message; correct for all India only when a state has none.
  final int listedInIndia;

  const _LadderData({
    required this.route,
    required this.families,
    required this.groups,
    required this.ladder,
    required this.listedInIndia,
  });
}
