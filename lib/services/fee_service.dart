import '../data/local_database.dart';
import '../models/fee.dart';

/// A one-line fee range for an institute, from its newest published year.
///
/// Only yearly tuition for general (or all) category seats is compared, since
/// programme totals, semester fees and reserved-category fees are not
/// comparable. An institute with no such fee has no summary.
class FeeSummary {
  /// The academic year every amount comes from, e.g. `2025-26`.
  final String academicYear;
  final int minPerYear;
  final int maxPerYear;

  /// How many courses the range covers.
  final int courseCount;

  const FeeSummary({
    required this.academicYear,
    required this.minPerYear,
    required this.maxPerYear,
    required this.courseCount,
  });

  /// `₹50,000 – ₹1,25,000 per year`, or one amount when the range is flat.
  String get label => minPerYear == maxPerYear
      ? '${formatInr(minPerYear)} per year'
      : '${formatInr(minPerYear)} – ${formatInr(maxPerYear)} per year';

  @override
  String toString() => 'FeeSummary($academicYear, $label, $courseCount)';
}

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

  /// The yearly tuition range across an institute's courses, or null when no
  /// comparable fee is published.
  Future<FeeSummary?> summaryForInstitute(int instituteId) async {
    final fees = await _db.getCourseFeesForInstitute(
      instituteId,
      latestYearOnly: true,
    );
    final comparable = fees
        .where(
          (fee) =>
              fee.feeType == 'tuition' &&
              fee.per == 'year' &&
              (fee.category == 'all' || fee.category == 'general'),
        )
        .toList(growable: false);
    if (comparable.isEmpty) return null;

    // Courses can have different newest years; compare only the newest one.
    final year = comparable
        .map((fee) => fee.academicYear)
        .reduce((a, b) => a.compareTo(b) >= 0 ? a : b);
    final inYear = comparable.where((fee) => fee.academicYear == year);
    final amounts = inYear.map((fee) => fee.amountInr);
    return FeeSummary(
      academicYear: year,
      minPerYear: amounts.reduce((a, b) => a < b ? a : b),
      maxPerYear: amounts.reduce((a, b) => a > b ? a : b),
      courseCount: inYear.map((fee) => fee.courseId).toSet().length,
    );
  }
}
