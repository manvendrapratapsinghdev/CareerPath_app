import 'package:career_path/models/fee.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('formatInr', () {
    test('uses Indian digit grouping', () {
      expect(formatInr(0), '₹0');
      expect(formatInr(999), '₹999');
      expect(formatInr(1000), '₹1,000');
      expect(formatInr(50000), '₹50,000');
      expect(formatInr(125000), '₹1,25,000');
      expect(formatInr(12345678), '₹1,23,45,678');
    });

    test('keeps the sign of a negative amount', () {
      expect(formatInr(-1500), '-₹1,500');
    });
  });

  group('CourseFee', () {
    final row = {
      'course_id': 12,
      'academic_year': '2025-26',
      'fee_type': 'tuition',
      'amount_inr': 125000,
      'per': 'year',
      'category': 'sc',
      'seat_type': 'state quota',
      'label': '',
      'source_url': 'https://example.edu/fees',
      'source_kind': 'institute',
      'verified_at': '2026-11-02',
      'confidence': 'high',
      'notes': 'Excludes hostel',
    };

    test('parses a course_fees row and round-trips it', () {
      final fee = CourseFee.fromJson(row);
      expect(fee.courseId, 12);
      expect(fee.amountInr, 125000);
      expect(fee.category, 'sc');
      expect(fee.amountLabel, '₹1,25,000 per year');
      expect(fee.label, '');

      expect(CourseFee.fromJson(fee.toJson()).toJson(), row);
    });

    test('defaults category, seat type and notes when missing', () {
      final fee = CourseFee.fromJson({
        'course_id': 1,
        'academic_year': '2025-26',
        'fee_type': 'programme_total',
        'amount_inr': 800000,
        'per': 'programme',
      });
      expect(fee.category, 'all');
      expect(fee.seatType, '');
      expect(fee.notes, isNull);
      expect(fee.sourceUrl, '');
    });

    test('carries a label and the term unit', () {
      final fee = CourseFee.fromJson({
        ...row,
        'per': 'term',
        'label': 'registration',
      });
      expect(fee.label, 'registration');
      expect(fee.amountLabel, '₹1,25,000 per term');
      expect(CourseFee.fromJson(fee.toJson()).label, 'registration');
    });

    test('accepts an amount that arrives as a double', () {
      final fee = CourseFee.fromJson({...row, 'amount_inr': 50000.0});
      expect(fee.amountInr, 50000);
    });
  });

  group('InstituteFee', () {
    test('parses an institute_fees row and labels one-time fees', () {
      final hostel = InstituteFee.fromJson({
        'institute_id': 7,
        'academic_year': '2025-26',
        'fee_type': 'hostel',
        'amount_inr': 3000,
        'per': 'month',
        'source_url': 'https://example.edu/hostel',
        'source_kind': 'institute',
        'verified_at': '2026-11-02',
        'confidence': 'medium',
      });
      expect(hostel.amountLabel, '₹3,000 per month');
      expect(InstituteFee.fromJson(hostel.toJson()).amountInr, 3000);

      final deposit = InstituteFee.fromJson({
        ...hostel.toJson(),
        'fee_type': 'caution_deposit',
        'amount_inr': 10000,
        'per': 'one_time',
      });
      expect(deposit.amountLabel, '₹10,000 one time');

      final light = InstituteFee.fromJson({
        ...hostel.toJson(),
        'fee_type': 'other',
        'label': 'electricity and water',
        'per': 'term',
      });
      expect(light.label, 'electricity and water');
      expect(light.amountLabel, '₹3,000 per term');
      expect(InstituteFee.fromJson(light.toJson()).label, light.label);
    });
  });
}
