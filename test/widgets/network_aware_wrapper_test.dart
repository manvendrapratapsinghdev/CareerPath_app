import 'dart:async';

import 'package:career_path/services/network_service.dart';
import 'package:career_path/widgets/network_aware_wrapper.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/app_wrapper.dart';

class _FakeNetwork extends NetworkService {
  final changes = StreamController<bool>.broadcast();
  final bool startsConnected;

  _FakeNetwork({required this.startsConnected});

  @override
  Future<bool> get isConnected async => startsConnected;

  @override
  Stream<bool> get onConnectivityChanged => changes.stream;
}

/// A page with a button in its top corner, as on the home screen.
class _Page extends StatefulWidget {
  const _Page();

  @override
  State<_Page> createState() => _PageState();
}

class _PageState extends State<_Page> {
  int taps = 0;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Align(
        alignment: Alignment.topRight,
        child: TextButton(
          onPressed: () => setState(() => taps++),
          child: Text('Search $taps'),
        ),
      ),
    ),
  );
}

void main() {
  const statusBar = 24.0;
  final banner = find.byIcon(Icons.wifi_off);

  Future<_FakeNetwork> pump(
    WidgetTester tester, {
    required bool connected,
    String language = 'en',
    double textScale = 1,
  }) async {
    tester.view.padding = const FakeViewPadding(top: statusBar);
    final network = _FakeNetwork(startsConnected: connected);
    addTearDown(network.changes.close);
    await pumpApp(
      tester,
      NetworkAwareWrapper(networkService: network, child: const _Page()),
      language: language,
      textScale: textScale,
    );
    await tester.pumpAndSettle();
    return network;
  }

  testWidgets('offline, the page starts below the banner and can be tapped', (
    tester,
  ) async {
    await pump(tester, connected: false);

    expect(tester.getTopLeft(banner).dy, greaterThanOrEqualTo(statusBar));
    // One status bar gap only: the page does not add its own under the banner.
    final page = tester.getTopLeft(find.byType(_Page)).dy;
    expect(tester.getBottomLeft(banner).dy, lessThanOrEqualTo(page));
    expect(tester.getTopLeft(find.byType(TextButton)).dy, page);

    await tester.tap(find.text('Search 0'));
    await tester.pump();
    expect(find.text('Search 1'), findsOneWidget);
  });

  testWidgets('going offline and back keeps the page as it was', (
    tester,
  ) async {
    final network = await pump(tester, connected: true);
    expect(banner, findsNothing);
    final top = tester.getTopLeft(find.byType(TextButton)).dy;
    expect(top, statusBar);
    await tester.tap(find.text('Search 0'));

    network.changes.add(false);
    await tester.pumpAndSettle();
    expect(banner, findsOneWidget);
    expect(find.text('Search 1'), findsOneWidget);

    network.changes.add(true);
    await tester.pumpAndSettle();
    expect(banner, findsNothing);
    expect(find.text('Search 1'), findsOneWidget);
    expect(tester.getTopLeft(find.byType(TextButton)).dy, top);
  });

  testWidgets('a long message in large text wraps', (tester) async {
    await pump(tester, connected: false, language: 'ml', textScale: 3);
    expect(tester.takeException(), isNull);
  });
}
