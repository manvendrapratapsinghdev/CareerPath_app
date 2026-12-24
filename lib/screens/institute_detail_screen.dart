import 'package:flutter/material.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../models/institute_catalog.dart';
import '../services/course_display.dart';
import '../services/institute_catalog_service.dart';
import '../widgets/course_sheet.dart';
import '../widgets/empty_state.dart';
import '../widgets/institute_listing_card.dart';
import '../widgets/page_transitions.dart';
import '../widgets/shimmer_loading.dart';
import 'resource_list_screen.dart';

/// One institute: where it is, its rank and approval, and its courses.
/// Pass an id from [InstituteCatalogService.publicInstituteId].
class InstituteDetailScreen extends StatefulWidget {
  final int instituteId;
  final InstituteCatalogService catalog;

  /// The career it was opened from, with its courses there. Absent when it
  /// was opened from search, the ladder or the AI Guide.
  final String? careerName;
  final List<InstituteCourse> careerCourses;

  /// Prefers this subject's NIRF category for the rank shown.
  final String? domainSlug;

  const InstituteDetailScreen({
    super.key,
    required this.instituteId,
    required this.catalog,
    this.careerName,
    this.careerCourses = const [],
    this.domainSlug,
  });

  @override
  State<InstituteDetailScreen> createState() => _InstituteDetailScreenState();
}

class _InstituteDetailScreenState extends State<InstituteDetailScreen> {
  static const _firstCourses = 5;

  final _nameScrolledOff = ValueNotifier(false);

  late Future<InstituteListing?> _listing = _load();

  @override
  void dispose() {
    _nameScrolledOff.dispose();
    super.dispose();
  }

  Future<InstituteListing?> _load() => widget.catalog.displayInfo(
    widget.instituteId,
    domainSlug: widget.domainSlug,
  );

  void _openCourses(String title, List<InstituteCourse> courses) {
    final l10n = AppLocalizations.of(context)!;
    Navigator.push(
      context,
      SmoothPageRoute(
        page: ResourceListScreen<InstituteCourse>(
          title: title,
          searchHint: l10n.home_searchTooltip,
          noResultsTitle: l10n.search_noResultsTitle,
          noResultsSubtitle: '',
          items: courses,
          searchableText: CourseDisplay.title,
          itemBuilder: (course) => CourseTile(course: course),
        ),
      ),
    );
  }

  Future<void> _openWebsite(String website) async {
    final messenger = ScaffoldMessenger.of(context);
    final message = AppLocalizations.of(context)!.common_linkFailed;
    if (!await openExternalLink(website)) {
      messenger.showSnackBar(SnackBar(content: Text(message)));
    }
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<InstituteListing?>(
    future: _listing,
    builder: (context, snapshot) {
      final listing = snapshot.data;
      return Scaffold(
        appBar: AppBar(
          // The page starts with the name; the bar takes over once it is gone.
          title: ValueListenableBuilder(
            valueListenable: _nameScrolledOff,
            builder: (_, scrolledOff, _) => AnimatedOpacity(
              opacity: scrolledOff ? 1 : 0,
              duration: const Duration(milliseconds: 150),
              child: ExcludeSemantics(
                excluding: !scrolledOff,
                child: Text(listing?.name ?? ''),
              ),
            ),
          ),
        ),
        bottomNavigationBar: listing == null ? null : _websiteBar(context),
        body: snapshot.connectionState == ConnectionState.waiting
            ? const Padding(
                padding: AppSpacing.pagePadding,
                child: SkeletonList(itemCount: 4),
              )
            : listing == null
            ? ErrorState(
                onRetry: () => setState(() {
                  _listing = _load();
                }),
              )
            : NotificationListener<ScrollNotification>(
                onNotification: (scroll) {
                  if (scroll.depth == 0) {
                    _nameScrolledOff.value = scroll.metrics.pixels > 56;
                  }
                  return false;
                },
                child: _buildPage(context, listing),
              ),
      );
    },
  );

  Widget? _websiteBar(BuildContext context) {
    final website = widget.catalog
        .recordById(widget.instituteId)
        ?.institute
        .website;
    if (webUri(website) == null) return null;
    final theme = Theme.of(context);
    return DecoratedBox(
      decoration: BoxDecoration(
        color: theme.colorScheme.surface,
        border: Border(top: BorderSide(color: theme.colorScheme.outline)),
      ),
      child: SafeArea(
        top: false,
        minimum: const EdgeInsets.only(bottom: AppSpacing.md),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.base,
            AppSpacing.md,
            AppSpacing.base,
            0,
          ),
          child: FilledButton.icon(
            key: const Key('institute-website'),
            onPressed: () => _openWebsite(website!),
            icon: const Icon(Icons.open_in_new_rounded, size: 18),
            label: Text(AppLocalizations.of(context)!.common_visitWebsite),
          ),
        ),
      ),
    );
  }

  Widget _buildPage(BuildContext context, InstituteListing listing) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final career = widget.careerName;
    final careerCourses = widget.careerCourses;
    final courses = widget.catalog.coursesOf(widget.instituteId);
    final byLevel = <CourseLevelGroup, List<InstituteCourse>>{};
    for (final course in courses) {
      (byLevel[CourseDisplay.levelGroup(course)] ??= []).add(course);
    }

    Widget heading(String text) => Padding(
      padding: const EdgeInsets.only(top: AppSpacing.xl, bottom: AppSpacing.sm),
      child: Semantics(
        header: true,
        child: Text(text, style: theme.textTheme.titleMedium),
      ),
    );

    return ListView(
      padding: AppSpacing.pagePadding,
      children: [
        Semantics(
          header: true,
          child: Text(listing.name, style: theme.textTheme.headlineSmall),
        ),
        const SizedBox(height: AppSpacing.base),
        InstituteFacts(listing: listing),
        if (career != null && careerCourses.isNotEmpty) ...[
          heading(l10n.institute_forCareer(career, careerCourses.length)),
          for (final course in careerCourses.take(_firstCourses))
            CourseTile(course: course),
          if (careerCourses.length > _firstCourses)
            TextButton(
              key: const Key('career-courses-all'),
              onPressed: () => _openCourses(career, careerCourses),
              child: Text(l10n.institute_showAll(careerCourses.length)),
            ),
        ],
        if (courses.isEmpty) ...[
          const SizedBox(height: AppSpacing.xl),
          Text(
            l10n.institute_noCourseDetails,
            style: theme.textTheme.bodyMedium?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
          ),
        ] else ...[
          heading(
            courses.any((course) => course.isFromPartialList)
                ? l10n.institute_partialCourses(courses.length)
                : l10n.institute_allCourses(courses.length),
          ),
          Card(
            clipBehavior: Clip.antiAlias,
            child: Column(
              children: [
                for (final group in CourseLevelGroup.values)
                  if (byLevel[group] case final levelCourses?)
                    MergeSemantics(
                      child: ListTile(
                        key: Key('course-level-${group.name}'),
                        title: Text(courseLevelLabel(l10n, group)),
                        subtitle: Text(
                          l10n.institute_courseCount(levelCourses.length),
                        ),
                        trailing: const Icon(Icons.chevron_right_rounded),
                        onTap: () => _openCourses(
                          courseLevelLabel(l10n, group),
                          levelCourses,
                        ),
                      ),
                    ),
              ],
            ),
          ),
        ],
      ],
    );
  }
}
