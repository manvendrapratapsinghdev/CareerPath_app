import 'package:flutter/material.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../services/institute_catalog_service.dart';

/// One institute in a list: rank, name, place and approval. Rows of one list
/// touch and share their outer corners.
class InstituteListingCard extends StatelessWidget {
  final InstituteListing listing;
  final VoidCallback? onTap;

  /// Courses for the career whose list this is; null when there is no career.
  final int? courseCount;

  /// Names the group of an unranked institute. False under a heading that
  /// already does.
  final bool showGroup;
  final bool isFirst;
  final bool isLast;

  const InstituteListingCard({
    super.key,
    required this.listing,
    this.onTap,
    this.courseCount,
    this.showGroup = true,
    this.isFirst = true,
    this.isLast = true,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final l10n = AppLocalizations.of(context)!;
    final courseCount = this.courseCount ?? 0;
    final rank = listing.ranking;
    final place = _placeOf(listing);
    final group = listing.familyName ?? listing.groupName;
    final approval = _approvalOf(l10n, listing);
    final muted = theme.textTheme.bodySmall?.copyWith(
      color: scheme.onSurfaceVariant,
    );
    const corner = Radius.circular(AppRadius.lg);
    return Card(
      key: Key('institute-card-${listing.instituteId}'),
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        side: BorderSide(color: scheme.outline, width: 0.5),
        borderRadius: BorderRadius.vertical(
          top: isFirst ? corner : Radius.zero,
          bottom: isLast ? corner : Radius.zero,
        ),
      ),
      child: MergeSemantics(
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.md),
            child: Row(
              children: [
                _RankBox(listing: listing),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        listing.name,
                        maxLines: 3,
                        overflow: TextOverflow.ellipsis,
                        style: theme.textTheme.titleMedium,
                      ),
                      const SizedBox(height: 2),
                      Text(
                        place.isEmpty
                            ? l10n.institute_locationUnavailable
                            : place,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: muted,
                      ),
                      if (rank != null || listing.naacGrade != null)
                        Text(
                          rank?.label ?? 'NAAC ${listing.naacGrade}',
                          // The badge shows the number; this says it in full.
                          semanticsLabel: rank == null
                              ? null
                              : '${rank.label} #${rank.rankLabel}',
                          style: muted,
                        ),
                      if (showGroup && rank == null && group != null)
                        Text(
                          group,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: muted,
                        ),
                      if (approval != null) ...[
                        const SizedBox(height: AppSpacing.xs),
                        Row(
                          children: [
                            Icon(
                              approval.icon,
                              size: 16,
                              color: approval.color(scheme),
                            ),
                            const SizedBox(width: AppSpacing.xs),
                            Expanded(
                              child: Text(
                                approval.label,
                                style: theme.textTheme.labelMedium?.copyWith(
                                  color: scheme.onSurface,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ],
                      if (courseCount > 0) ...[
                        const SizedBox(height: AppSpacing.xs),
                        Text(
                          l10n.institute_coursesForCareer(courseCount),
                          style: theme.textTheme.labelMedium?.copyWith(
                            color: scheme.primary,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (onTap != null) ...[
                  const SizedBox(width: AppSpacing.xs),
                  Icon(
                    Icons.chevron_right_rounded,
                    color: scheme.onSurfaceVariant,
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// The NIRF rank, filled for the top 10, or an icon when there is none.
class _RankBox extends StatelessWidget {
  final InstituteListing listing;

  const _RankBox({required this.listing});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final rank = listing.ranking;
    final (background, foreground) = switch (listing.highlight) {
      RankHighlight.top10 => (scheme.primary, scheme.onPrimary),
      RankHighlight.top100 => (
        scheme.primaryContainer,
        scheme.onPrimaryContainer,
      ),
      RankHighlight.none => (
        scheme.surfaceContainerHighest,
        rank == null ? scheme.onSurfaceVariant : scheme.onSurface,
      ),
    };
    return ExcludeSemantics(
      child: Container(
        width: 48,
        height: 48,
        padding: const EdgeInsets.all(6),
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: background,
          borderRadius: AppRadius.mdAll,
        ),
        child: rank == null
            ? Icon(Icons.account_balance_outlined, size: 22, color: foreground)
            : FittedBox(
                fit: BoxFit.scaleDown,
                child: Text(
                  // A band ("151-200") is readable only over two lines.
                  rank.rank == null
                      ? rank.rankLabel.replaceFirst('-', '-\n')
                      : '#${rank.rankLabel}',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    color: foreground,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
      ),
    );
  }
}

/// Where an institute is, its group, rank and approval, for its own page.
class InstituteFacts extends StatelessWidget {
  final InstituteListing listing;

  const InstituteFacts({super.key, required this.listing});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final l10n = AppLocalizations.of(context)!;
    final rank = listing.ranking;
    final place = _placeOf(listing);
    final approval = _approvalOf(l10n, listing);
    final hasUnverifiedLocation = listing.campuses.isEmpty
        ? place.isNotEmpty
        : listing.campuses.any(
            (campus) =>
                campus.sourceUrl?.trim().isNotEmpty != true ||
                campus.verifiedAt?.trim().isNotEmpty != true,
          );
    final accreditationLines = listing.accreditations
        .where((entry) => entry.body == 'NBA')
        .map(
          (entry) => [
            'NBA',
            if (entry.programme.isNotEmpty) entry.programme,
            if (entry.grade?.isNotEmpty == true) entry.grade,
            if (entry.status?.isNotEmpty == true) entry.status,
          ].join(' · '),
        )
        .toSet();
    final facts = <({IconData icon, Color? color, String title, String? note})>[
      (
        icon: Icons.location_on_outlined,
        color: null,
        title: place.isEmpty ? l10n.institute_locationUnavailable : place,
        note: hasUnverifiedLocation
            ? l10n.institute_mappedLocationDisclaimer
            : null,
      ),
      (
        icon: Icons.emoji_events_outlined,
        color: listing.highlight == RankHighlight.none ? null : scheme.primary,
        title: rank != null
            ? '${rank.label} #${rank.rankLabel}'
            : listing.naacGrade != null
            ? 'NAAC ${listing.naacGrade}'
            : l10n.institute_notRanked,
        note: switch (listing.highlight) {
          RankHighlight.top10 when rank != null => l10n.institute_top10(
            rank.label,
          ),
          RankHighlight.top100 when rank != null => l10n.institute_nirfTop100(
            rank.year,
          ),
          _ => null,
        },
      ),
      if (listing.familyName ?? listing.groupName case final title?)
        (
          icon: Icons.account_balance_outlined,
          color: null,
          title: title,
          note: listing.familyName == null ? null : listing.groupName,
        ),
      if (approval != null)
        (
          icon: approval.icon,
          color: approval.color(scheme),
          title: approval.label,
          note: null,
        ),
      for (final line in accreditationLines)
        (
          icon: Icons.workspace_premium_outlined,
          color: null,
          title: line,
          note: null,
        ),
    ];
    return Card(
      child: Column(
        children: [
          for (final fact in facts)
            ListTile(
              leading: Icon(
                fact.icon,
                color: fact.color ?? scheme.onSurfaceVariant,
              ),
              title: Text(fact.title),
              subtitle: fact.note == null ? null : Text(fact.note!),
            ),
        ],
      ),
    );
  }
}

String _placeOf(InstituteListing listing) => listing.campuses.isNotEmpty
    ? listing.campuses.map((campus) => campus.placeLabel).toSet().join(' · ')
    : [listing.city, listing.state]
          .whereType<String>()
          .where((part) => part.trim().isNotEmpty)
          .toSet()
          .join(', ');

/// What is known about the approval of a private or unchecked institute.
/// Null for a government one, which needs none.
({IconData icon, String label, Color Function(ColorScheme) color})? _approvalOf(
  AppLocalizations l10n,
  InstituteListing listing,
) {
  final classification = listing.classification;
  if (classification == null) {
    return (
      icon: Icons.help_outline_rounded,
      label: l10n.institute_approvalNotChecked,
      color: (scheme) => scheme.onSurfaceVariant,
    );
  }
  if (!classification.isPrivate) return null;
  return switch (listing.ugcBadge) {
    UgcBadge.verified => (
      icon: Icons.verified_rounded,
      // The icon is the tick.
      label: l10n.institute_ugcVerified.replaceFirst(' ✓', ''),
      color: (scheme) => scheme.primary,
    ),
    UgcBadge.notVerified => (
      icon: Icons.error_outline_rounded,
      label: l10n.institute_ugcNotVerified,
      color: (scheme) => scheme.error,
    ),
    UgcBadge.pending => (
      icon: Icons.schedule_rounded,
      label: l10n.institute_ugcPending,
      color: (scheme) => scheme.onSurfaceVariant,
    ),
    UgcBadge.notApplicable => null,
  };
}
