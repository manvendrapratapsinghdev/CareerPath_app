import 'package:career_path/config/app_theme.dart';
import 'package:career_path/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// Pumps [home] in the app's theme and language.
Future<void> pumpApp(
  WidgetTester tester,
  Widget home, {
  String language = 'en',
  bool dark = false,
  double textScale = 1,
  Size size = const Size(400, 900),
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      locale: Locale(language),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(
          context,
        ).copyWith(textScaler: TextScaler.linear(textScale)),
        child: child!,
      ),
      home: home,
    ),
  );
}

/// Lets data loaded outside the test's fake clock reach the page: each `await`
/// on it needs one real turn and one pump.
Future<void> pumpLoaded(WidgetTester tester) async {
  for (var turn = 0; turn < 20; turn++) {
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 2)),
    );
    await tester.pump();
  }
  await tester.pumpAndSettle();
}

/// The layouts every new screen must fit without overflowing.
const strictLayouts = [
  (language: 'en', dark: false, textScale: 2.0),
  (language: 'ta', dark: true, textScale: 2.0),
  (language: 'hi', dark: false, textScale: 1.0),
];

/// Records the addresses opened in the browser; [opens] false fails them.
List<String> mockUrlLauncher(WidgetTester tester, {bool opens = true}) {
  final launched = <String>[];
  const channel = MethodChannel('plugins.flutter.io/url_launcher');
  tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (
    call,
  ) async {
    if (call.method == 'launch') {
      launched.add((call.arguments as Map)['url'] as String);
    }
    return opens;
  });
  addTearDown(
    () => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      channel,
      null,
    ),
  );
  return launched;
}
