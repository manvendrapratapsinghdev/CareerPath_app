import 'dart:io';

import 'package:career_path/data/local_database_platform_io.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;

void main() {
  late Directory folder;
  late String path;

  setUp(() async {
    folder = await Directory.systemTemp.createTemp('install_db');
    path = p.join(folder.path, 'career_path.db');
  });
  tearDown(() => folder.delete(recursive: true));

  /// A folder in the temporary file's place makes every write fail.
  Future<void> blockWrites() => Directory('$path.new').create();

  test('installs, then replaces, leaving no temporary file', () async {
    await installDatabase(path, [1, 2, 3]);
    await installDatabase(path, [4]);
    expect(await File(path).readAsBytes(), [4]);
    expect(await File('$path.new').exists(), isFalse);
  });

  test('a failed write keeps the previous copy', () async {
    await installDatabase(path, [1, 2, 3]);
    await blockWrites();
    await installDatabase(path, [4]);
    expect(await File(path).readAsBytes(), [1, 2, 3]);
  });

  test('a failed swap leaves no partial copy filling the phone', () async {
    await Directory(p.join(path, 'in_the_way')).create(recursive: true);
    await expectLater(
      installDatabase(path, [4]),
      throwsA(isA<FileSystemException>()),
    );
    expect(await File('$path.new').exists(), isFalse);
  });

  test('a failed write with no previous copy is reported', () async {
    await blockWrites();
    await expectLater(
      installDatabase(path, [4]),
      throwsA(isA<FileSystemException>()),
    );
  });
}
