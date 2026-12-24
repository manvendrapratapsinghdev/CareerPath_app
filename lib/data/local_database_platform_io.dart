import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

Future<Database> openBundledDatabase({
  required String assetPath,
  required String databaseName,
}) async {
  final dbDir = await getDatabasesPath();
  final dbPath = p.join(dbDir, databaseName);
  await Directory(dbDir).create(recursive: true);

  final data = await rootBundle.load(assetPath);
  final bytes = data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes);
  await installDatabase(dbPath, bytes);
  return openDatabase(dbPath, readOnly: true);
}

/// Replaces the database at [path] with [bytes] in one step, so a write that
/// fails halfway (a full phone, a killed app) leaves the previous copy usable.
/// Throws only when there is no previous copy.
@visibleForTesting
Future<void> installDatabase(String path, List<int> bytes) async {
  final next = File('$path.new');
  try {
    await next.writeAsBytes(bytes, flush: true);
    await next.rename(path);
  } on FileSystemException catch (error) {
    // A partial copy would keep a full phone full.
    try {
      await next.delete();
    } on FileSystemException {
      // Never created.
    }
    if (!await File(path).exists()) rethrow;
    debugPrint('Keeping the previous database: $error');
  }
}
