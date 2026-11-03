import '../data/local_database.dart';
import '../models/fee.dart';

/// A one-line tuition range for an institute, from its newest published year.
///
/// Only tuition for general (or all) category seats is compared, in the unit
/// the institute states it in (`year`, `semester` or `term`). Amounts are
/// never converted between units: a per-semester fee is not turned into a
/// yearly one. Programme totals, reserved-category fees and labelled fees (a
/// specific component such as "first-year terms II and III") are not comparable.
/// An institute with no such fee has no summary.
class FeeSummary {
  /// The academic year every amount comes from, e.g. `2025-26`.
  final String academicYear;

  /// The unit the amounts are stated in: `year`, `semester` or `term`.
  final String per;
  final int min;
  final int max;

  /// How many courses the range covers.
  final int courseCount;

  const FeeSummary({
    required this.academicYear,
    this.per = 'year',
    required this.min,
    required this.max,
    required this.courseCount,
  });

  /// `₹50,000 – ₹1,25,000 per semester`, or one amount when the range is flat.
  String get label => min == max
      ? '${formatInr(min)} per $per'
      : '${formatInr(min)} – ${formatInr(max)} per $per';

  @override
  String toString() => 'FeeSummary($academicYear, $label, $courseCount)';
}

/// Units a tuition summary may use, in tie-break order. Never converted.
const _summaryUnits = ['year', 'semester', 'term'];

/// Seat types that do not set a fee apart: none, or the plain statement that a
/// fee is for Indian nationals (the app's audience). Quotas such as NRI or
/// management seats are excluded from the summary.
const _neutralSeatTypes = {'', 'indian nationals'};

/// Official fees for courses and institutes. Fees never carry an estimate:
/// a course with no published fee simply has none.
class FeeService {
  final LocalDatabase _db;

  FeeService(this._db);

  /// Every fee published for a course, newest academic year first.
  Future<List<CourseFee>> feesForCourse(int courseId) =>
      _db.getCourseFees(courseId);

  /// Hostel, mess and deposit fees for an institute, newest year first.
  Future<List<InstituteFee>> instituteFees(int instituteId) =>
      _db.getInstituteFees(instituteId);

  /// The tuition range across an institute's courses, in the unit most of
  /// them are stated in (year, then semester, then term on a tie), or null
  /// when no comparable fee is published.
  Future<FeeSummary?> summaryForInstitute(int instituteId) async {
    final fees = await _db.getCourseFeesForInstitute(instituteId);
    // Comparable means: tuition in a summary unit for general (or all) seats,
    // with no special seat type (management/NRI quota) and a real amount. A zero is
    // a probable parse failure, so it never sets the low end of a range.
    final comparable = fees.where(
      (fee) =>
          fee.feeType == 'tuition' &&
          _summaryUnits.contains(fee.per) &&
          (fee.category == 'all' || fee.category == 'general') &&
          _neutralSeatTypes.contains(fee.seatType.trim().toLowerCase()) &&
          fee.label.isEmpty &&
          fee.amountInr > 0,
    );

    // Each course keeps its newest comparable year (a newer year that only
    // has, say, a reserved-category fee must not hide an older tuition fee).
    final newestPerCourse = <int, String>{};
    for (final fee in comparable) {
      final current = newestPerCourse[fee.courseId];
      if (current == null || fee.academicYear.compareTo(current) > 0) {
        newestPerCourse[fee.courseId] = fee.academicYear;
      }
    }
    if (newestPerCourse.isEmpty) return null;

    // Courses can end on different years; compare only the newest year.
    final year = newestPerCourse.values.reduce(
      (a, b) => a.compareTo(b) >= 0 ? a : b,
    );
    final inYear = comparable
        .where(
          (fee) =>
              fee.academicYear == year && newestPerCourse[fee.courseId] == year,
        )
        .toList(growable: false);

    // One unit only: the one most courses use (year, semester, term on a tie).
    final coursesPerUnit = {
      for (final unit in _summaryUnits)
        unit: inYear
            .where((fee) => fee.per == unit)
            .map((fee) => fee.courseId)
            .toSet()
            .length,
    };
    final unit = _summaryUnits.reduce(
      (best, next) =>
          coursesPerUnit[next]! > coursesPerUnit[best]! ? next : best,
    );
    final inUnit = inYear.where((fee) => fee.per == unit);
    final amounts = inUnit.map((fee) => fee.amountInr);
    return FeeSummary(
      academicYear: year,
      per: unit,
      min: amounts.reduce((a, b) => a < b ? a : b),
      max: amounts.reduce((a, b) => a > b ? a : b),
      courseCount: inUnit.map((fee) => fee.courseId).toSet().length,
    );
  }
}
