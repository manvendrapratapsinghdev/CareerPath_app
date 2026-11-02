/// Formats an amount in rupees with Indian digit grouping: `125000` becomes
/// `₹1,25,000`.
String formatInr(int amount) {
  final digits = amount.abs().toString();
  String grouped;
  if (digits.length <= 3) {
    grouped = digits;
  } else {
    final head = digits.substring(0, digits.length - 3);
    final tail = digits.substring(digits.length - 3);
    final pairs = RegExp(r'(\d)(?=(\d\d)+$)');
    grouped = '${head.replaceAllMapped(pairs, (m) => '${m[1]},')},$tail';
  }
  return '${amount < 0 ? '-' : ''}₹$grouped';
}

/// One official fee for a course in one academic year (`course_fees`).
///
/// Every fee names the source that states it, so the app can say where a
/// number came from and never shows an undated amount.
class CourseFee {
  final int courseId;

  /// `2025-26` style.
  final String academicYear;

  /// `tuition`, `programme_total`, `admission`, `exam` or `other`.
  final String feeType;
  final int amountInr;

  /// `year`, `term`, `semester` or `programme`.
  final String per;

  /// `all`, `general`, `obc`, `sc`, `st`, `ews`, `pwd`, `management`, `nri`.
  final String category;
  final String seatType;

  /// Tells apart several fees of one type in a year, e.g. `registration`.
  final String label;
  final String sourceUrl;

  /// `institute`, `regulator` or `state_fee_committee`.
  final String sourceKind;
  final String verifiedAt;
  final String confidence;
  final String? notes;

  const CourseFee({
    required this.courseId,
    required this.academicYear,
    required this.feeType,
    required this.amountInr,
    required this.per,
    this.category = 'all',
    this.seatType = '',
    this.label = '',
    required this.sourceUrl,
    required this.sourceKind,
    required this.verifiedAt,
    required this.confidence,
    this.notes,
  });

  factory CourseFee.fromJson(Map<String, dynamic> json) => CourseFee(
    courseId: (json['course_id'] as num).toInt(),
    academicYear: json['academic_year'] as String,
    feeType: json['fee_type'] as String,
    amountInr: (json['amount_inr'] as num).toInt(),
    per: json['per'] as String,
    category: json['category'] as String? ?? 'all',
    seatType: json['seat_type'] as String? ?? '',
    label: json['label'] as String? ?? '',
    sourceUrl: json['source_url'] as String? ?? '',
    sourceKind: json['source_kind'] as String? ?? 'institute',
    verifiedAt: json['verified_at'] as String? ?? '',
    confidence: json['confidence'] as String? ?? 'medium',
    notes: json['notes'] as String?,
  );

  Map<String, dynamic> toJson() => {
    'course_id': courseId,
    'academic_year': academicYear,
    'fee_type': feeType,
    'amount_inr': amountInr,
    'per': per,
    'category': category,
    'seat_type': seatType,
    'label': label,
    'source_url': sourceUrl,
    'source_kind': sourceKind,
    'verified_at': verifiedAt,
    'confidence': confidence,
    'notes': notes,
  };

  /// `₹50,000 per year`.
  String get amountLabel => '${formatInr(amountInr)} per $per';

  @override
  String toString() =>
      'CourseFee($courseId, $academicYear, $feeType, $amountLabel)';
}

/// An official institute-level fee such as hostel or caution deposit
/// (`institute_fees`).
class InstituteFee {
  final int instituteId;
  final String academicYear;

  /// `hostel`, `mess`, `caution_deposit`, `admission` or `other`.
  final String feeType;
  final int amountInr;

  /// `month`, `term`, `semester`, `year` or `one_time`.
  final String per;

  /// Tells apart several fees of one type in a year, e.g. `electricity and water`.
  final String label;
  final String sourceUrl;
  final String sourceKind;
  final String verifiedAt;
  final String confidence;
  final String? notes;

  const InstituteFee({
    required this.instituteId,
    required this.academicYear,
    required this.feeType,
    required this.amountInr,
    required this.per,
    this.label = '',
    required this.sourceUrl,
    required this.sourceKind,
    required this.verifiedAt,
    required this.confidence,
    this.notes,
  });

  factory InstituteFee.fromJson(Map<String, dynamic> json) => InstituteFee(
    instituteId: (json['institute_id'] as num).toInt(),
    academicYear: json['academic_year'] as String,
    feeType: json['fee_type'] as String,
    amountInr: (json['amount_inr'] as num).toInt(),
    per: json['per'] as String,
    label: json['label'] as String? ?? '',
    sourceUrl: json['source_url'] as String? ?? '',
    sourceKind: json['source_kind'] as String? ?? 'institute',
    verifiedAt: json['verified_at'] as String? ?? '',
    confidence: json['confidence'] as String? ?? 'medium',
    notes: json['notes'] as String?,
  );

  Map<String, dynamic> toJson() => {
    'institute_id': instituteId,
    'academic_year': academicYear,
    'fee_type': feeType,
    'amount_inr': amountInr,
    'per': per,
    'label': label,
    'source_url': sourceUrl,
    'source_kind': sourceKind,
    'verified_at': verifiedAt,
    'confidence': confidence,
    'notes': notes,
  };

  /// `₹3,000 per month` (`one_time` reads `₹10,000 one time`).
  String get amountLabel => per == 'one_time'
      ? '${formatInr(amountInr)} one time'
      : '${formatInr(amountInr)} per $per';

  @override
  String toString() => 'InstituteFee($instituteId, $academicYear, $feeType)';
}
