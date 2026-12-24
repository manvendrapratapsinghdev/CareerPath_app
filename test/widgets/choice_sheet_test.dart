import 'package:career_path/widgets/choice_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/app_wrapper.dart';

void main() {
  Choice<int?>? picked;

  Future<void> open(WidgetTester tester, int count) async {
    picked = null;
    await pumpApp(
      tester,
      Builder(
        builder: (context) => TextButton(
          onPressed: () async => picked = await showChoiceSheet<int?>(
            context,
            title: 'State',
            selected: null,
            choices: [
              (key: const Key('all'), value: null, label: 'All India'),
              for (var i = 1; i < count; i++)
                (key: Key('choice-$i'), value: i, label: 'State $i'),
            ],
          ),
          child: const Text('Open'),
        ),
      ),
      size: const Size(360, 640),
    );
    await tester.tap(find.text('Open'));
    await tester.pumpAndSettle();
  }

  testWidgets('one tap picks, and "all" is a choice too', (tester) async {
    await open(tester, 5);
    expect(find.byKey(const Key('choice-search')), findsNothing);
    expect(find.byIcon(Icons.check_rounded), findsOneWidget);
    await tester.tap(find.byKey(const Key('all')));
    await tester.pumpAndSettle();
    expect(picked, isNotNull);
    expect(picked!.value, isNull);
  });

  testWidgets('closing it picks nothing', (tester) async {
    await open(tester, 5);
    await tester.tapAt(const Offset(10, 10));
    await tester.pumpAndSettle();
    expect(find.text('State 1'), findsNothing);
    expect(picked, isNull);
  });

  testWidgets('a long list can be searched, above the keyboard', (
    tester,
  ) async {
    await open(tester, 37);
    tester.view.viewInsets = const FakeViewPadding(bottom: 300);
    await tester.enterText(find.byKey(const Key('choice-search')), 'state 36');
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('choice-36')).hitTestable());
    await tester.pumpAndSettle();
    expect(picked!.value, 36);
  });
}
