/// Represents an educational institute for a career path.
class Institute {
  final int id;
  final String? sourceId;

  /// Data-driven institutional grouping from the source inventory.
  final String? institutionType;
  final String name;
  final String? city;
  final String? district;
  final String? state;
  final String? website;
  final String? description;

  /// Its courses for the career it was loaded for; empty when none is listed,
  /// or in bookmarks saved before this field existed.
  final List<int> courseIds;

  const Institute({
    required this.id,
    this.sourceId,
    this.institutionType,
    required this.name,
    this.city,
    this.district,
    this.state,
    this.website,
    this.description,
    this.courseIds = const [],
  });

  factory Institute.fromJson(Map<String, dynamic> json) {
    return Institute(
      id: json['id'] as int,
      sourceId: json['source_id'] as String?,
      institutionType: json['institution_type'] as String?,
      name: json['name'] as String,
      city: json['city'] as String?,
      district: json['district'] as String?,
      state: json['state'] as String?,
      website: json['website'] as String?,
      description: json['description'] as String?,
      courseIds: [
        for (final id in json['course_ids'] as List? ?? const [])
          (id as num).toInt(),
      ],
    );
  }

  String? get location {
    final parts = <String>[];
    for (final value in [district ?? city, state]) {
      if (value != null && value.isNotEmpty && !parts.contains(value)) {
        parts.add(value);
      }
    }
    return parts.isEmpty ? null : parts.join(', ');
  }

  @override
  String toString() => 'Institute($id, $name)';
}
