import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../models/institute_catalog.dart';
import '../services/course_display.dart';

/// Opens [url] in the browser, which also handles plain `http` pages and PDFs.
/// False when it is not a web address or could not be opened.
Future<bool> openExternalLink(String? url) async {
  final uri = webUri(url);
  if (uri == null) return false;
  try {
    return await launchUrl(uri, mode: LaunchMode.externalApplication);
  } catch (_) {
    return false;
  }
}

/// [url] as an `http(s)` address, else null.
Uri? webUri(String? url) {
  final uri = Uri.tryParse(url?.trim() ?? '');
  return uri != null &&
          (uri.isScheme('https') || uri.isScheme('http')) &&
          uri.host.isNotEmpty
      ? uri
      : null;
}

String courseLevelLabel(AppLocalizations l10n, CourseLevelGroup group) =>
    switch (group) {
      CourseLevelGroup.ug => l10n.course_levelUg,
      CourseLevelGroup.integrated => l10n.course_levelIntegrated,
      CourseLevelGroup.pg => l10n.course_levelPg,
      CourseLevelGroup.pgDiploma => l10n.course_levelPgDiploma,
      CourseLevelGroup.fellowship => l10n.course_levelFellowship,
      CourseLevelGroup.doctoral => l10n.course_levelDoctoral,
      CourseLevelGroup.diploma => l10n.course_levelDiploma,
      CourseLevelGroup.certificate => l10n.course_levelCertificate,
      CourseLevelGroup.other => l10n.course_levelOther,
    };

String? _durationLabel(AppLocalizations l10n, InstituteCourse course) {
  final duration = CourseDisplay.duration(course.duration);
  if (duration == null) return null;
  if (duration.years case final years?) return l10n.course_years(years);
  if (duration.months case final months?) return l10n.course_months(months);
  return duration.text;
}

String? _modeLabel(AppLocalizations l10n, InstituteCourse course) {
  final modes = CourseDisplay.modes(course.mode);
  if (modes.isEmpty) return null;
  return modes
      .map(
        (mode) => switch (mode) {
          CourseMode.online => l10n.course_modeOnline,
          CourseMode.distance => l10n.course_modeDistance,
          CourseMode.blended => l10n.course_modeBlended,
          CourseMode.partTime => l10n.course_modePartTime,
          CourseMode.fullTime => l10n.course_modeFullTime,
          CourseMode.evening => l10n.course_modeEvening,
          CourseMode.onCampus => l10n.course_modeOnCampus,
        },
      )
      .join(' / ');
}

/// One course in a list: title, then level, duration and mode when known.
class CourseTile extends StatelessWidget {
  final InstituteCourse course;

  const CourseTile({super.key, required this.course});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final facts = [
      courseLevelLabel(l10n, CourseDisplay.levelGroup(course)),
      ?_durationLabel(l10n, course),
      ?_modeLabel(l10n, course),
    ];
    return Card(
      margin: const EdgeInsets.only(bottom: AppSpacing.sm),
      clipBehavior: Clip.antiAlias,
      child: MergeSemantics(
        child: ListTile(
          key: Key('course-${course.id}'),
          title: Text(
            CourseDisplay.title(course),
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: theme.textTheme.titleSmall,
          ),
          subtitle: Text(
            facts.join(' · '),
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
          ),
          trailing: const Icon(Icons.chevron_right_rounded),
          onTap: () => showCourseSheet(context, course),
        ),
      ),
    );
  }
}

Future<void> showCourseSheet(BuildContext context, InstituteCourse course) =>
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      constraints: BoxConstraints(
        maxWidth: 640,
        maxHeight: MediaQuery.sizeOf(context).height * 0.9,
      ),
      builder: (_) => _CourseSheet(course: course),
    );

class _CourseSheet extends StatefulWidget {
  final InstituteCourse course;

  const _CourseSheet({required this.course});

  @override
  State<_CourseSheet> createState() => _CourseSheetState();
}

class _CourseSheetState extends State<_CourseSheet> {
  // Shown inside the sheet: a snack bar would open behind it.
  bool _linkFailed = false;

  Future<void> _openSource() async {
    final opened = await openExternalLink(widget.course.officialUrl);
    if (mounted) setState(() => _linkFailed = !opened);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final course = widget.course;
    final source = webUri(course.officialUrl);
    final facts = [
      (
        l10n.course_level,
        courseLevelLabel(l10n, CourseDisplay.levelGroup(course)),
      ),
      (l10n.course_duration, _durationLabel(l10n, course)),
      (l10n.course_mode, _modeLabel(l10n, course)),
      (l10n.course_eligibility, CourseDisplay.eligibility(course.eligibility)),
    ];
    return SafeArea(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Align(
            alignment: AlignmentDirectional.centerEnd,
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.xs),
              child: IconButton(
                tooltip: MaterialLocalizations.of(context).closeButtonTooltip,
                onPressed: () => Navigator.pop(context),
                icon: const Icon(Icons.close_rounded),
              ),
            ),
          ),
          Flexible(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.lg),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Semantics(
                    header: true,
                    child: Text(
                      CourseDisplay.title(course),
                      style: theme.textTheme.titleLarge,
                    ),
                  ),
                  if (course.verificationStatus ==
                      'verified_programme_family') ...[
                    const SizedBox(height: AppSpacing.xs),
                    Text(
                      l10n.course_programmeFamily,
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                  const SizedBox(height: AppSpacing.base),
                  for (final (label, value) in facts)
                    if (value != null)
                      Padding(
                        padding: const EdgeInsets.only(bottom: AppSpacing.md),
                        child: MergeSemantics(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                label,
                                style: theme.textTheme.bodySmall?.copyWith(
                                  color: theme.colorScheme.onSurfaceVariant,
                                ),
                              ),
                              Text(value, style: theme.textTheme.bodyLarge),
                            ],
                          ),
                        ),
                      ),
                  Text(
                    l10n.course_checkOfficial,
                    style: theme.textTheme.bodySmall,
                  ),
                  const SizedBox(height: AppSpacing.base),
                ],
              ),
            ),
          ),
          if (_linkFailed)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.lg),
              child: Semantics(
                liveRegion: true,
                child: Text(
                  l10n.common_linkFailed,
                  style: TextStyle(color: theme.colorScheme.error),
                ),
              ),
            ),
          if (source != null)
            Padding(
              padding: const EdgeInsets.all(AppSpacing.lg),
              child: FilledButton.icon(
                key: const Key('course-official-source'),
                onPressed: _openSource,
                icon: const Icon(Icons.open_in_new_rounded, size: 18),
                label: Text(
                  source.path.toLowerCase().endsWith('.pdf')
                      ? l10n.course_officialSourcePdf
                      : l10n.course_officialSource,
                ),
              ),
            )
          else
            const SizedBox(height: AppSpacing.lg),
        ],
      ),
    );
  }
}
