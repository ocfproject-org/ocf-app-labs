// SPDX-License-Identifier: Apache-2.0
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/practice_fullscreen_chrome.dart';

void main() {
  testWidgets('fullscreen practice hides only chrome, keeps gestures, dialogs and safe exit', (tester) async {
    var full = true;
    late StateSetter change;
    var ticks = 0;
    const canvas = Key('canvas');
    const volume = Key('mix');
    await tester.pumpWidget(MaterialApp(home: StatefulBuilder(builder: (context, setter) {
      change = setter;
      return PracticeFullscreenScaffold(
        fullscreen: full,
        onExitFullscreen: () => setter(() => full = false),
        appBar: AppBar(
          title: const Text('Practice'),
          actions: [IconButton(
            key: volume,
            icon: const Icon(Icons.tune),
            onPressed: () => showDialog<void>(context: context,
              builder: (context) => AlertDialog(
                title: const Text('Live audio mix'),
                actions: [TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Done'))],
              )),
          )],
        ),
        body: Listener(
          behavior: HitTestBehavior.opaque,
          onPointerDown: (_) => ticks++,
          child: const SizedBox.expand(key: canvas),
        ),
      );
    })));
    await tester.pump();
    final surface = tester.element(find.byKey(canvas));
    final bounds = tester.getRect(find.byKey(canvas));
    final controls = find.byKey(volume);
    // A held finger counts as activity, even after the ordinary timeout.
    final gesture = await tester.startGesture(bounds.center);
    await tester.pump(const Duration(seconds: 5));
    expect(controls.hitTestable(), findsOneWidget);
    await gesture.up();
    await tester.pump(const Duration(seconds: 4));
    await tester.pump(const Duration(milliseconds: 200));
    expect(controls.hitTestable(), findsNothing);
    expect(tester.getRect(find.byKey(canvas)), bounds);
    // Tap exactly where the hidden mix control was. A reveal press must
    // never activate it, including when a render frame occurs mid-gesture.
    final hiddenHit = await tester.startGesture(tester.getCenter(controls));
    await tester.pump(const Duration(milliseconds: 300));
    expect(controls.hitTestable(), findsNothing);
    expect(find.text('Live audio mix'), findsNothing);
    await hiddenHit.up();
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 200));
    expect(controls.hitTestable(), findsOneWidget);
    expect(find.text('Live audio mix'), findsNothing);
    expect(ticks, 2);
    expect(tester.element(find.byKey(canvas)), same(surface));
    await tester.tap(controls);
    await tester.pumpAndSettle();
    await tester.pump(const Duration(seconds: 5));
    expect(find.text('Live audio mix'), findsOneWidget);
    await tester.tap(find.text('Done'));
    await tester.pumpAndSettle();
    expect(controls.hitTestable(), findsOneWidget);
    await tester.pump(const Duration(seconds: 4));
    await tester.pump(const Duration(milliseconds: 200));
    expect(controls.hitTestable(), findsNothing);
    await tester.binding.handlePopRoute();
    await tester.pump();
    expect(full, false);
    expect(controls.hitTestable(), findsOneWidget);
    change(() => full = true);
    await tester.pump();
    await tester.pump(const Duration(seconds: 4));
    await tester.pump(const Duration(milliseconds: 200));
    expect(controls.hitTestable(), findsNothing);
    final one = await tester.startGesture(bounds.center - const Offset(40, 0));
    final two = await tester.startGesture(bounds.center + const Offset(40, 0));
    await one.moveBy(const Offset(-40, 0));
    await two.moveBy(const Offset(40, 0));
    await tester.pump();
    expect(controls.hitTestable(), findsNothing);
    await one.up();
    await tester.pump();
    expect(controls.hitTestable(), findsNothing);
    await two.up();
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 200));
    expect(controls.hitTestable(), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  testWidgets('accessible navigation keeps controls visible; reduced motion skips fade', (tester) async {
    Widget host(bool accessible) => MaterialApp(
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(accessibleNavigation: accessible, disableAnimations: true),
        child: child!,
      ),
      home: PracticeFullscreenChrome(fullscreen: true, builder: (context, visible) => Scaffold(
        body: Stack(children: [
          const SizedBox.expand(),
          PracticeChromeVisibility(visible: visible, child: const Text('Controls')),
        ]),
      )),
    );
    await tester.pumpWidget(host(true));
    await tester.pump(const Duration(seconds: 5));
    expect(find.text('Controls').hitTestable(), findsOneWidget);
    await tester.pumpWidget(host(false));
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('Controls').hitTestable(), findsNothing);
    final opacity = tester.widget<AnimatedOpacity>(find.byType(AnimatedOpacity));
    expect(opacity.duration, Duration.zero);
    await tester.pumpWidget(const SizedBox());
    await tester.pump();
  });
}
