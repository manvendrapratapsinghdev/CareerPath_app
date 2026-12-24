import 'package:career_path/models/institute_catalog.dart';
import 'package:career_path/services/course_display.dart';
import 'package:flutter_test/flutter_test.dart';

InstituteCourse _course(
  String name, {
  String level = '',
  String? specialization,
}) => InstituteCourse(
  id: 1,
  name: name,
  level: level,
  specialization: specialization,
);

void main() {
  test('title adds the specialization once and collapses spaces', () {
    String title(String name, [String? specialization]) =>
        CourseDisplay.title(_course(name, specialization: specialization));

    expect(title('M.Sc.  \n Physics '), 'M.Sc. Physics');
    expect(title('MBA', 'Finance'), 'MBA - Finance');
    expect(title('MBA (Finance)', 'finance'), 'MBA (Finance)');
    expect(title('MBA', 'Not stated'), 'MBA');
    expect(title('MBA', ''), 'MBA');
    final long = 'Programmes ' * 73;
    expect(title(long), long.trim());
  });

  test('puts every stored spelling of a level under one heading', () {
    for (final (stored, group) in [
      ('UG', CourseLevelGroup.ug),
      ('Under Graduate', CourseLevelGroup.ug),
      ('undergraduate_lateral', CourseLevelGroup.ug),
      ('graduate', CourseLevelGroup.ug),
      ('BACHELOR', CourseLevelGroup.ug),
      ('Post Graduate', CourseLevelGroup.pg),
      ("Master's", CourseLevelGroup.pg),
      ('UG/PG', CourseLevelGroup.pg),
      ('POST GRADUATE DIPLOMA', CourseLevelGroup.pgDiploma),
      ('postgraduate_diploma', CourseLevelGroup.pgDiploma),
      ('PG Diploma', CourseLevelGroup.pgDiploma),
      ('Advanced Diploma', CourseLevelGroup.diploma),
      ('integrated undergraduate-postgraduate', CourseLevelGroup.integrated),
      ('dual_degree', CourseLevelGroup.integrated),
      ('super_specialty', CourseLevelGroup.fellowship),
      ('Fellowship', CourseLevelGroup.fellowship),
      ('Ph.D', CourseLevelGroup.doctoral),
      ('postdoctoral', CourseLevelGroup.doctoral),
      ('Certificate', CourseLevelGroup.certificate),
      ('Value-added', CourseLevelGroup.certificate),
      ('Minor degree', CourseLevelGroup.certificate),
    ]) {
      expect(
        CourseDisplay.levelGroup(_course('X', level: stored)),
        group,
        reason: stored,
      );
    }
  });

  test('reads the level from the name when the stored one says nothing', () {
    CourseLevelGroup of(String name) =>
        CourseDisplay.levelGroup(_course(name, level: 'mixed'));

    expect(of('B.Pharma (Lateral Entry)'), CourseLevelGroup.ug);
    expect(of('M.Tech in VLSI'), CourseLevelGroup.pg);
    expect(of('Ph.D. in Physics'), CourseLevelGroup.doctoral);
    expect(of('Fine Arts programmes'), CourseLevelGroup.other);

    const teaching = 'Teachers Training Programmes';
    expect(
      CourseDisplay.levelGroup(_course('M.Ed. Education', level: teaching)),
      CourseLevelGroup.pg,
    );
    expect(
      CourseDisplay.levelGroup(_course('B.Ed.', level: teaching)),
      CourseLevelGroup.ug,
    );
  });

  test('names each study mode and drops placeholders', () {
    for (final (stored, modes) in [
      (null, <CourseMode>[]),
      ('Not stated on official page', <CourseMode>[]),
      ('not_specified', <CourseMode>[]),
      ('unspecified', <CourseMode>[]),
      ('Merit', <CourseMode>[]),
      ('Hindi Or English', <CourseMode>[]),
      ('Online self-paced', [CourseMode.online]),
      ('open_and_distance_learning', [CourseMode.distance]),
      ('Executive blended', [CourseMode.blended]),
      ('full_time', [CourseMode.fullTime]),
      ('Full-time and part-time', [CourseMode.fullTime, CourseMode.partTime]),
      ('self-financed evening course', [CourseMode.evening]),
      ('Regular, university campus', [CourseMode.onCampus]),
      ('On-campus residential', [CourseMode.onCampus]),
    ]) {
      expect(CourseDisplay.modes(stored), modes, reason: '$stored');
    }
  });

  test('reads whole years and months, shows other text, hides the rest', () {
    expect(CourseDisplay.duration('03 Years'), (
      years: 3,
      months: null,
      text: null,
    ));
    expect(CourseDisplay.duration('3 Year Programme')?.years, 3);
    expect(CourseDisplay.duration('6 Months')?.months, 6);
    expect(
      CourseDisplay.duration('03 Years / 6 Semester')?.text,
      '3 Years / 6 Semester',
    );
    expect(CourseDisplay.duration('5.5 years')?.text, '5.5 years');
    for (final hidden in [
      null,
      '',
      '3',
      '3+1',
      '3/4',
      'Not stated',
      'As per UGC norms',
      '0 Year Programme',
    ]) {
      expect(CourseDisplay.duration(hidden), isNull, reason: '$hidden');
    }
  });

  test('keeps real eligibility text that starts with "Not"', () {
    expect(
      CourseDisplay.eligibility('Not less than 50% in 10+2'),
      'Not less than 50% in 10+2',
    );
    expect(CourseDisplay.eligibility('Not stated by official source'), isNull);
    expect(CourseDisplay.eligibility(' '), isNull);
  });
}
