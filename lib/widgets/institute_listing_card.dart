import 'package:flutter/material.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../services/institute_catalog_service.dart';

/// One institute on the ladder and on a career's list.
class InstituteListingCard extends StatelessWidget {
  final InstituteListing listing;
  final VoidCallback? onTap;

  /// Courses for the career whose list this is; null when there is no career.
  final int? courseCount;

  /// False when the list already says once that locations are not verified.
  final bool showLocationNote;

  const InstituteListingCard({
    super.key,
    required this.listing,
    this.onTap,
    this.courseCount,
    this.showLocationNote = true,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context)!;
    final courseCount = this.courseCount ?? 0;
    return Card(
      key: Key('institute-card-${listing.instituteId}'),
      color: theme.colorScheme.surfaceContainerLow,
      clipBehavior: Clip.antiAlias,
      child: MergeSemantics(
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.base),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(listing.name, style: theme.textTheme.titleMedium),
                      InstituteFacts(
                        listing: listing,
                        showLocationNote: showLocationNote,
                      ),
                      if (courseCount > 0) ...[
                        const SizedBox(height: AppSpacing.sm),
                        Text(
                          l10n.institute_coursesForCareer(courseCount),
                          style: theme.textTheme.labelLarge?.copyWith(
                            color: theme.colorScheme.primary,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (onTap != null)
                  Icon(
                    Icons.chevron_right_rounded,
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Where an institute is, its group, rank and approval, in words.
class InstituteFacts extends StatelessWidget {
  final InstituteListing listing;
  final bool showLocationNote;

  const InstituteFacts({
    super.key,
    required this.listing,
    this.showLocationNote = true,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context)!;
    final rank = listing.ranking;
    final private = listing.classification?.isPrivate ?? false;
    final location = listing.campuses.isNotEmpty
        ? listing.campuses
              .map((campus) => '${campus.placeName}, ${campus.stateName}')
              .toSet()
              .join(' · ')
        : [listing.city, listing.state]
              .whereType<String>()
              .where((part) => part.trim().isNotEmpty)
              .toSet()
              .join(', ');
    final hasUnverifiedLocation = listing.campuses.isEmpty
        ? location.isNotEmpty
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
    final muted = theme.textTheme.bodySmall?.copyWith(
      color: theme.colorScheme.onSurfaceVariant,
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: AppSpacing.xs),
        if (location.isNotEmpty) ...[
          Text(location, style: theme.textTheme.bodySmall),
          if (hasUnverifiedLocation && showLocationNote) ...[
            const SizedBox(height: AppSpacing.xs),
            Text(l10n.institute_mappedLocationDisclaimer, style: muted),
          ],
        ] else
          Text(l10n.institute_locationUnavailable, style: muted),
        if (listing.groupName != null || listing.familyName != null) ...[
          const SizedBox(height: AppSpacing.xs),
          Text(
            [
              listing.familyName,
              listing.groupName,
            ].whereType<String>().join(' · '),
            style: theme.textTheme.bodySmall,
          ),
        ],
        const SizedBox(height: AppSpacing.sm),
        Wrap(
          spacing: AppSpacing.xs,
          runSpacing: AppSpacing.xs,
          children: [
            _InfoBadge(
              key: Key('ranking-${listing.instituteId}'),
              label: rank != null
                  ? '${rank.label} #${rank.rankLabel}'
                  : listing.naacGrade != null
                  ? 'NAAC ${listing.naacGrade}'
                  : l10n.institute_notRanked,
              emphasis: listing.highlight != RankHighlight.none,
            ),
            if (listing.highlight == RankHighlight.top10 && rank != null)
              _InfoBadge(
                label: l10n.institute_top10(rank.label),
                emphasis: true,
              ),
            if (listing.highlight == RankHighlight.top100 && rank != null)
              _InfoBadge(
                label: l10n.institute_nirfTop100(rank.year),
                emphasis: true,
              ),
            ...accreditationLines.map((line) => _InfoBadge(label: line)),
            if (private && listing.ugcBadge == UgcBadge.verified)
              _InfoBadge(label: l10n.institute_ugcVerified, emphasis: true),
            if (private && listing.ugcBadge == UgcBadge.notVerified)
              _InfoBadge(label: l10n.institute_ugcNotVerified),
            if (private && listing.ugcBadge == UgcBadge.pending)
              _InfoBadge(label: l10n.institute_ugcPending),
            if (listing.classification == null)
              _InfoBadge(label: l10n.institute_approvalNotChecked),
          ],
        ),
      ],
    );
  }
}

class _InfoBadge extends StatelessWidget {
  final String label;
  final bool emphasis;

  const _InfoBadge({super.key, required this.label, this.emphasis = false});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: emphasis ? scheme.primaryContainer : scheme.surfaceContainerHigh,
        borderRadius: BorderRadius.circular(40),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        child: Text(
          label,
          style: Theme.of(context).textTheme.labelSmall?.copyWith(
            color: emphasis ? scheme.onPrimaryContainer : scheme.onSurface,
          ),
        ),
      ),
    );
  }
}
