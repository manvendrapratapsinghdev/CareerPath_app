import 'package:career_path/services/fee_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../support/fees_db.dart';

String _fee(
  int course,
  String year,
  String type,
  int amount,
  String per,
  String category,
) =>
    "($course, '$year', '$type', $amount, '$per', '$category', 'u', "
    "'institute', 'd', 'high')";

List<String> _seed(List<String> fees) => [
  "INSERT INTO institute_courses VALUES (1, 10, 'B.Tech'), (2, 10, 'M.Tech'), "
      "(3, 10, 'MBA'), (4, 11, 'MBBS')",
  'INSERT INTO course_fees (course_id, academic_year, fee_type, amount_inr, '
      'per, category, source_url, source_kind, verified_at, confidence) VALUES '
      '${fees.join(', ')}',
];

void main() {
  setUpAll(sqfliteFfiInit);

  test('summary is the yearly tuition range of the newest year', () async {
    final localDb = await openFeesDb([
      ...feesSchema,
      ..._seed([
        _fee(1, '2024-25', 'tuition', 90000, 'year', 'all'),
        _fee(1, '2025-26', 'tuition', 110000, 'year', 'general'),
        _fee(2, '2025-26', 'tuition', 150000, 'year', 'all'),
        // Not comparable: reserved category, programme total, exam fee.
        _fee(1, '2025-26', 'tuition', 0, 'year', 'sc'),
        _fee(3, '2025-26', 'programme_total', 900000, 'programme', 'all'),
        _fee(2, '2025-26', 'exam', 2000, 'year', 'all'),
      ]),
    ]);
    addTearDown(localDb.close);

    final summary = await FeeService(localDb).summaryForInstitute(10);
    expect(summary, isNotNull);
    expect(summary!.academicYear, '2025-26');
    expect(summary.per, 'year');
    expect(summary.min, 110000);
    expect(summary.max, 150000);
    expect(summary.courseCount, 2);
    expect(summary.label, '₹1,10,000 – ₹1,50,000 per year');
  });

  test(
    'a course whose newest fee is older is not mixed into the range',
    () async {
      final localDb = await openFeesDb([
        ...feesSchema,
        ..._seed([
          _fee(1, '2025-26', 'tuition', 120000, 'year', 'all'),
          _fee(2, '2023-24', 'tuition', 40000, 'year', 'all'),
        ]),
      ]);
      addTearDown(localDb.close);

      final summary = await FeeService(localDb).summaryForInstitute(10);
      expect(summary!.academicYear, '2025-26');
      expect(summary.min, 120000);
      expect(summary.courseCount, 1);
      expect(summary.label, '₹1,20,000 per year');
    },
  );

  test(
    'a newer year without comparable tuition does not hide an older one',
    () async {
      final localDb = await openFeesDb([
        ...feesSchema,
        ..._seed([
          _fee(1, '2024-25', 'tuition', 100000, 'year', 'all'),
          // The newest year only has a reserved-category and an admission fee.
          _fee(1, '2025-26', 'tuition', 0, 'year', 'sc'),
          _fee(1, '2025-26', 'admission', 5000, 'programme', 'all'),
        ]),
      ]);
      addTearDown(localDb.close);

      final summary = await FeeService(localDb).summaryForInstitute(10);
      expect(summary, isNotNull);
      expect(summary!.academicYear, '2024-25');
      expect(summary.label, '₹1,00,000 per year');
    },
  );

  test('zero amounts and special seat types never set the range', () async {
    final localDb = await openFeesDb([
      ...feesSchema,
      ..._seed([
        _fee(1, '2025-26', 'tuition', 0, 'year', 'all'),
        _fee(2, '2025-26', 'tuition', 150000, 'year', 'all'),
      ]),
      "UPDATE course_fees SET seat_type = 'NRI quota', amount_inr = 900000 "
          "WHERE course_id = 1",
    ]);
    addTearDown(localDb.close);

    final summary = await FeeService(localDb).summaryForInstitute(10);
    expect(summary!.min, 150000);
    expect(summary.max, 150000);
    expect(summary.courseCount, 1);
  });

  test(
    'semester and term tuition is summarised in its own unit, never converted',
    () async {
      final localDb = await openFeesDb([
        ...feesSchema,
        ..._seed([
          _fee(1, '2026-27', 'tuition', 62500, 'semester', 'general'),
          _fee(2, '2026-27', 'tuition', 35000, 'semester', 'general'),
          _fee(3, '2026-27', 'tuition', 330000, 'term', 'all'),
        ]),
      ]);
      addTearDown(localDb.close);

      final summary = await FeeService(localDb).summaryForInstitute(10);
      expect(summary!.per, 'semester');
      expect(summary.min, 35000);
      expect(summary.max, 62500);
      expect(summary.courseCount, 2);
      expect(summary.label, '₹35,000 – ₹62,500 per semester');
    },
  );

  test('an Indian-nationals fee counts, an NRI quota does not', () async {
    final localDb = await openFeesDb([
      ...feesSchema,
      ..._seed([
        _fee(1, '2026-27', 'tuition', 14500, 'semester', 'all'),
        _fee(2, '2026-27', 'tuition', 2500, 'semester', 'all'),
        _fee(3, '2026-27', 'tuition', 900000, 'semester', 'all'),
      ]),
      "UPDATE course_fees SET seat_type = 'Indian nationals' "
          "WHERE course_id IN (1, 2)",
      "UPDATE course_fees SET seat_type = 'NRI quota' WHERE course_id = 3",
    ]);
    addTearDown(localDb.close);

    final summary = await FeeService(localDb).summaryForInstitute(10);
    expect(summary!.min, 2500);
    expect(summary.max, 14500);
    expect(summary.courseCount, 2);
  });

  test(
    'a labelled fee is a specific component and never sets the range',
    () async {
      final localDb = await openFeesDb([
        ...feesSchema,
        ..._seed([
          _fee(1, '2026-27', 'tuition', 330000, 'term', 'all'),
          _fee(2, '2026-27', 'tuition', 270000, 'term', 'all'),
        ]),
        "UPDATE course_fees SET label = 'first-year terms II and III' "
            "WHERE course_id = 1",
      ]);
      addTearDown(localDb.close);

      final summary = await FeeService(localDb).summaryForInstitute(10);
      expect(summary!.min, 270000);
      expect(summary.max, 270000);
      expect(summary.courseCount, 1);
    },
  );

  test('on a tie between units the yearly fee wins', () async {
    final localDb = await openFeesDb([
      ...feesSchema,
      ..._seed([
        _fee(1, '2026-27', 'tuition', 120000, 'year', 'all'),
        _fee(2, '2026-27', 'tuition', 60000, 'semester', 'all'),
      ]),
    ]);
    addTearDown(localDb.close);

    final summary = await FeeService(localDb).summaryForInstitute(10);
    expect(summary!.per, 'year');
    expect(summary.label, '₹1,20,000 per year');
  });

  test('no comparable fee means no summary', () async {
    final localDb = await openFeesDb([
      ...feesSchema,
      ..._seed([
        _fee(4, '2025-26', 'programme_total', 600000, 'programme', 'all'),
      ]),
    ]);
    addTearDown(localDb.close);

    final service = FeeService(localDb);
    expect(await service.summaryForInstitute(11), isNull);
    expect(await service.summaryForInstitute(99), isNull);
  });

  test('feesForCourse and instituteFees pass through newest first', () async {
    final localDb = await openFeesDb([
      ...feesSchema,
      ..._seed([
        _fee(1, '2024-25', 'tuition', 90000, 'year', 'all'),
        _fee(1, '2025-26', 'tuition', 110000, 'year', 'all'),
      ]),
      "INSERT INTO institute_fees (institute_id, academic_year, fee_type, "
          "amount_inr, per, source_url, source_kind, verified_at, confidence) "
          "VALUES (10, '2025-26', 'hostel', 3000, 'month', 'u', 'institute', "
          "'d', 'medium')",
    ]);
    addTearDown(localDb.close);

    final service = FeeService(localDb);
    expect((await service.feesForCourse(1)).map((f) => f.academicYear), [
      '2025-26',
      '2024-25',
    ]);
    expect(
      (await service.instituteFees(10)).single.amountLabel,
      '₹3,000 per month',
    );
  });

  test('works against a DB without the fee tables', () async {
    final localDb = await openFeesDb(const []);
    addTearDown(localDb.close);

    final service = FeeService(localDb);
    expect(await service.summaryForInstitute(10), isNull);
    expect(await service.feesForCourse(1), isEmpty);
    expect(await service.instituteFees(10), isEmpty);
  });
}
