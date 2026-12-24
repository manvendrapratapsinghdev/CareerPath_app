import 'package:career_path/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('data that cannot be opened shows a screen that tries again', (
    tester,
  ) async {
    // One failure only: under test, runApp called from a retry blocks the loop.
    var attempts = 0;
    var opened = false;
    openDataOrAskToRetry(() async {
      attempts++;
      if (attempts == 1) throw StateError('no space');
    }, locale: const Locale('en')).then((_) => opened = true);

    await tester.pumpAndSettle();
    expect(find.textContaining('could not open its data'), findsOneWidget);
    await tester.tap(find.text('Try Again'));
    await tester.pumpAndSettle();
    expect((attempts, opened), (2, true));
  });
}
