import 'package:career_path/models/ngo.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('Ngo', () {
    test('parses an ngos row, splits states and round-trips it', () {
      final ngo = Ngo.fromJson({
        'id': 1,
        'slug': 'example-foundation',
        'name': 'Example Foundation',
        'kind': 'scholarship',
        'registration_id': 'DL/2020/0123456',
        'website': 'https://example.org',
        'states': 'Rajasthan, Madhya Pradesh',
        'description': 'Merit scholarships for school leavers.',
        'source_url': 'https://ngodarpan.gov.in/',
        'verified_at': '2026-11-02',
        'confidence': 'high',
      });
      expect(ngo.states, ['Rajasthan', 'Madhya Pradesh']);
      expect(ngo.isNational, isFalse);

      final restored = Ngo.fromJson(ngo.toJson());
      expect(restored.states, ngo.states);
      expect(restored.registrationId, 'DL/2020/0123456');
      expect(restored.toJson(), ngo.toJson());
    });

    test('a missing states column means the NGO is national', () {
      final ngo = Ngo.fromJson({
        'id': 2,
        'slug': 'national',
        'name': 'National Trust',
        'kind': 'mixed',
      });
      expect(ngo.isNational, isTrue);
      expect(ngo.toJson()['states'], isNull);
      expect(ngo.registrationId, isNull);
    });
  });

  group('NgoProgramme', () {
    test('parses an ngo_programmes row and round-trips it', () {
      final programme = NgoProgramme.fromJson({
        'id': 5,
        'ngo_id': 1,
        'name': 'Merit scholarship',
        'type': 'scholarship',
        'education_level': 'undergraduate',
        'eligibility': 'Family income below 3 lakh',
        'benefit': 'Tuition support',
        'amount_inr': 50000,
        'application_url': 'https://example.org/apply',
        'deadline_text': '31 July',
        'states': 'Rajasthan',
        'source_url': 'https://example.org/merit',
        'verified_at': '2026-11-02',
      });
      expect(programme.amountInr, 50000);
      expect(programme.states, ['Rajasthan']);
      expect(NgoProgramme.fromJson(programme.toJson()).toJson(),
          programme.toJson());
    });

    test('optional fields may be missing', () {
      final programme = NgoProgramme.fromJson({
        'id': 6,
        'ngo_id': 1,
        'name': 'Free coaching',
        'type': 'free_coaching',
      });
      expect(programme.amountInr, isNull);
      expect(programme.applicationUrl, isNull);
      expect(programme.states, isEmpty);
    });
  });
}
