import '../models/institute_catalog.dart';

/// Level headings on an institute page, in display order.
enum CourseLevelGroup {
  ug,
  integrated,
  pg,
  pgDiploma,
  fellowship,
  doctoral,
  diploma,
  certificate,
  other,
}

enum CourseMode {
  online,
  distance,
  blended,
  partTime,
  fullTime,
  evening,
  onCampus,
}

/// Whole [years] or [months], else the stored [text].
typedef CourseDuration = ({int? years, int? months, String? text});

/// Turns stored course values, which come from hundreds of official pages in
/// as many spellings, into what a student reads. Placeholders such as "Not
/// stated" become null and are never shown. The widgets translate the keys.
///
/// Filtering by level uses `CourseLevels.ofCourse` instead, because one course
/// can answer two levels.
class CourseDisplay {
  const CourseDisplay._();

  static final _spaces = RegExp(r'\s+');
  static final _placeholder = RegExp(
    r'^(not[ _](stated|specified|available|mentioned|given|provided|listed|'
    r'applicable|published|disclosed|shown|separately|found|clear)|'
    r'unspecified|n/?a$|-+$|nil$|none$)',
    caseSensitive: false,
  );

  static String? _value(String? stored) {
    final text = (stored ?? '').replaceAll(_spaces, ' ').trim();
    return text.isEmpty || _placeholder.hasMatch(text) ? null : text;
  }

  /// The name, with the specialization unless the name already has it.
  static String title(InstituteCourse course) {
    final name = course.name.replaceAll(_spaces, ' ').trim();
    final specialization = _value(course.specialization);
    if (specialization == null ||
        name.toLowerCase().contains(specialization.toLowerCase())) {
      return name;
    }
    return '$name - $specialization';
  }

  static final _separators = RegExp(r'[_\-/\s]+');
  static final _splitGraduate = RegExp(r'\b(post|under) (graduat)');

  /// First match wins, so "postgraduate diploma" is not Postgraduate.
  static final _levelRules = <(RegExp, CourseLevelGroup)>[
    (RegExp('integrated|dual'), CourseLevelGroup.integrated),
    (RegExp('super special|fellowship'), CourseLevelGroup.fellowship),
    (RegExp(r'ph\.?d|doctor|research'), CourseLevelGroup.doctoral),
    (RegExp(r'(\bpg\b|postgraduat).*diploma'), CourseLevelGroup.pgDiploma),
    (RegExp('diploma'), CourseLevelGroup.diploma),
    (
      RegExp(
        'certificate|skill|vocational|short|value added|add on|'
        // "Teachers Training" is the B.Ed. family: the name decides.
        r'executive education|(?<!\bteachers? )training|bridge|career oriented|minor|'
        'non degree|preparatory',
      ),
      CourseLevelGroup.certificate,
    ),
    (RegExp(r'\bpg\b|postgraduat|master'), CourseLevelGroup.pg),
    (RegExp(r'\bug\b|graduat|bachelor'), CourseLevelGroup.ug),
  ];

  /// Used only when the stored level names none ("mixed", "professional").
  static final _nameRules = <(RegExp, CourseLevelGroup)>[
    (RegExp(r'\bph\.? ?d\b'), CourseLevelGroup.doctoral),
    (RegExp('diploma'), CourseLevelGroup.diploma),
    (RegExp('certificate'), CourseLevelGroup.certificate),
    (
      RegExp(
        r'\bmaster|\b(m\.? ?(a|sc|tech|com|ed|e|pharm|phil|des|arch)|'
        r'mba|mca|ll\.? ?m|md|ms)\b',
      ),
      CourseLevelGroup.pg,
    ),
    (
      RegExp(
        r'\bbachelor|\b(b\.? ?(a|sc|tech|com|ed|e|pharma?|des|arch)|'
        r'bba|bca|ll\.? ?b|mbbs|bds|gnm)\b',
      ),
      CourseLevelGroup.ug,
    ),
  ];

  static CourseLevelGroup levelGroup(InstituteCourse course) {
    final level = course.level
        .toLowerCase()
        .replaceAll(_separators, ' ')
        .replaceAllMapped(_splitGraduate, (m) => '${m[1]}${m[2]}');
    for (final (pattern, group) in _levelRules) {
      if (pattern.hasMatch(level)) return group;
    }
    final name = course.name.toLowerCase();
    for (final (pattern, group) in _nameRules) {
      if (pattern.hasMatch(name)) return group;
    }
    return CourseLevelGroup.other;
  }

  static final _modeRules = <(RegExp, CourseMode)>[
    (RegExp(r'\bonline'), CourseMode.online),
    (RegExp('distance'), CourseMode.distance),
    (RegExp('blended|hybrid'), CourseMode.blended),
    (RegExp('full time'), CourseMode.fullTime),
    (RegExp('part time'), CourseMode.partTime),
    (RegExp('evening'), CourseMode.evening),
  ];
  static final _campus = RegExp(r'campus|\bregular\b|residential');

  /// Every study mode named ("full-time and part-time" names two); empty for
  /// placeholders and for text that is not a mode ("Merit", "Hindi").
  static List<CourseMode> modes(String? stored) {
    final text = _value(stored)?.toLowerCase().replaceAll(_separators, ' ');
    if (text == null) return const [];
    final modes = [
      for (final (pattern, mode) in _modeRules)
        if (pattern.hasMatch(text)) mode,
    ];
    if (modes.isEmpty && _campus.hasMatch(text)) {
      return const [CourseMode.onCampus];
    }
    return modes;
  }

  static final _wholeNumber = RegExp(
    r'^0*(\d{1,2}) ?(years?|yrs?\.?|months?)( programme)?$',
    caseSensitive: false,
  );
  static final _noUnit = RegExp(
    r'^[\d\s./+–-]+$|^as per',
    caseSensitive: false,
  );
  static final _leadingZero = RegExp(r'\b0(\d)(?![\d.])');

  static CourseDuration? duration(String? stored) {
    final text = _value(stored);
    // A number without a unit ("3", "3+1") could be years or semesters, and
    // "as per norms" says nothing.
    if (text == null || _noUnit.hasMatch(text)) return null;
    final match = _wholeNumber.firstMatch(text);
    if (match != null) {
      final count = int.parse(match[1]!);
      if (count == 0) return null;
      return match[2]!.toLowerCase().startsWith('m')
          ? (years: null, months: count, text: null)
          : (years: count, months: null, text: null);
    }
    return (
      years: null,
      months: null,
      text: text.replaceAllMapped(_leadingZero, (m) => m[1]!),
    );
  }

  static String? eligibility(String? stored) => _value(stored);
}
