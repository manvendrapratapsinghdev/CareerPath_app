import 'sqlite_values.dart';

/// A student-support NGO (`ngos`): scholarship foundations, free coaching,
/// mentoring and skill training. Organisation-level public facts only.
class Ngo {
  final int id;
  final String slug;
  final String name;

  /// `scholarship`, `coaching`, `counselling`, `skill` or `mixed`.
  final String kind;

  /// NGO Darpan unique id, when known.
  final String? registrationId;
  final String? website;

  /// State names the NGO works in; empty means national.
  final List<String> states;
  final String? description;
  final String sourceUrl;
  final String verifiedAt;
  final String confidence;

  const Ngo({
    required this.id,
    required this.slug,
    required this.name,
    required this.kind,
    this.registrationId,
    this.website,
    this.states = const [],
    this.description,
    required this.sourceUrl,
    required this.verifiedAt,
    required this.confidence,
  });

  factory Ngo.fromJson(Map<String, dynamic> json) => Ngo(
    id: (json['id'] as num).toInt(),
    slug: json['slug'] as String,
    name: json['name'] as String,
    kind: json['kind'] as String,
    registrationId: json['registration_id'] as String?,
    website: json['website'] as String?,
    states: splitSqliteList(json['states'] as String?),
    description: json['description'] as String?,
    sourceUrl: json['source_url'] as String? ?? '',
    verifiedAt: json['verified_at'] as String? ?? '',
    confidence: json['confidence'] as String? ?? 'medium',
  );

  Map<String, dynamic> toJson() => {
    'id': id,
    'slug': slug,
    'name': name,
    'kind': kind,
    'registration_id': registrationId,
    'website': website,
    'states': states.isEmpty ? null : states.join(', '),
    'description': description,
    'source_url': sourceUrl,
    'verified_at': verifiedAt,
    'confidence': confidence,
  };

  bool get isNational => states.isEmpty;

  @override
  String toString() => 'Ngo($id, $name)';
}

/// One programme an NGO runs (`ngo_programmes`), such as a merit scholarship
/// or a free coaching batch.
class NgoProgramme {
  final int id;
  final int ngoId;
  final String name;

  /// `scholarship`, `free_coaching`, `mentoring`, `counselling`,
  /// `skill_training` or `other`.
  final String type;
  final String? educationLevel;
  final String? eligibility;
  final String? benefit;
  final int? amountInr;
  final String? applicationUrl;

  /// Free text from the source, e.g. `31 July`; not parsed as a date.
  final String? deadlineText;
  final List<String> states;
  final String sourceUrl;
  final String verifiedAt;

  const NgoProgramme({
    required this.id,
    required this.ngoId,
    required this.name,
    required this.type,
    this.educationLevel,
    this.eligibility,
    this.benefit,
    this.amountInr,
    this.applicationUrl,
    this.deadlineText,
    this.states = const [],
    required this.sourceUrl,
    required this.verifiedAt,
  });

  factory NgoProgramme.fromJson(Map<String, dynamic> json) => NgoProgramme(
    id: (json['id'] as num).toInt(),
    ngoId: (json['ngo_id'] as num).toInt(),
    name: json['name'] as String,
    type: json['type'] as String,
    educationLevel: json['education_level'] as String?,
    eligibility: json['eligibility'] as String?,
    benefit: json['benefit'] as String?,
    amountInr: (json['amount_inr'] as num?)?.toInt(),
    applicationUrl: json['application_url'] as String?,
    deadlineText: json['deadline_text'] as String?,
    states: splitSqliteList(json['states'] as String?),
    sourceUrl: json['source_url'] as String? ?? '',
    verifiedAt: json['verified_at'] as String? ?? '',
  );

  Map<String, dynamic> toJson() => {
    'id': id,
    'ngo_id': ngoId,
    'name': name,
    'type': type,
    'education_level': educationLevel,
    'eligibility': eligibility,
    'benefit': benefit,
    'amount_inr': amountInr,
    'application_url': applicationUrl,
    'deadline_text': deadlineText,
    'states': states.isEmpty ? null : states.join(', '),
    'source_url': sourceUrl,
    'verified_at': verifiedAt,
  };

  @override
  String toString() => 'NgoProgramme($id, $name)';
}
