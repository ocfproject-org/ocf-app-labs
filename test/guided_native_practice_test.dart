// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/guided_native_practice.dart';
import 'package:ocf_preview/guided_playback.dart';
import 'package:ocf_preview/guided_visual_slots.dart';
import 'package:ocf_preview/timeline.dart';
import 'package:ocf_preview/stillwater_labs.dart';

void main() {
  test('actual typed 3D fields preserve pose and never fabricate phase progress', () {
    const appearance = StillwaterAppearance(pose: 'supine');
    for (final style in [GuidedNativeStyle.energyBall, GuidedNativeStyle.rebal]) {
      final track = guidedNativeField(appearance, style);
      final a = stillwaterFrame(track.frameAt(3000), motionMs: 3000, playing: true);
      final b = stillwaterFrame(track.frameAt(9000), motionMs: 9000, playing: false);
      expect(a['pose'], 'supine');
      expect(a['field'], style == GuidedNativeStyle.energyBall ? 'sphere' : 'rebal');
      expect(a['overlay'], style == GuidedNativeStyle.rebal);
      expect(a['expansion'], 1);
      expect(b['expansion'], 1);
      expect(a['motion_ms'], 3000);
      expect(b['motion_ms'], 9000);
      expect(a['playing'], true);
      expect(b['playing'], false);
    }
  });

  testWidgets('live playback selects one native foreground or lightweight plus Paths, never two native views', (tester) async {
    final root = (await tester.runAsync(() => Directory.systemTemp.createTemp('guided-one-viewport-')))!;
    addTearDown(() => root.delete(recursive: true));
    final timeline = SessionTimeline(title: 'Typed', blocks: [
      withGuidedPreparationSlot(SessionSegment(title: 'Energy', voices: const [], fixedFrames: 30 * timelineRate), GuidedPreparationSlot.energyBall),
    ]);
    final plan = GuidedPlaybackPlan.fromTimeline(timeline, [30 * timelineRate], 0)!;
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    final channels = <MethodChannel>[];
    messenger.setMockMethodCallHandler(SystemChannels.platform_views, (call) async {
      if (call.method == 'create') {
        final args = call.arguments as Map;
        final ch = MethodChannel('${args['viewType']}/${args['id']}');
        channels.add(ch);
        messenger.setMockMethodCallHandler(ch, (_) async => true);
        return null;
      }
      return null;
    });
    addTearDown(() {
      messenger.setMockMethodCallHandler(SystemChannels.platform_views, null);
      for (final ch in channels) messenger.setMockMethodCallHandler(ch, null);
    });
    await tester.runAsync(() async {
      await tester.pumpWidget(MaterialApp(home: GuidedPlaybackPage(
        root: root, plan: plan, testNativeOverride: true,
        readTransport: () => (seconds: 10.0, playing: true, active: true),
      )));
      await Future<void>.delayed(const Duration(milliseconds: 100));
    });
    await tester.pump();
    expect(find.byKey(const Key('guided-native-platform-view')), findsOneWidget);
    expect(find.byKey(const Key('guided-live-background')), findsNothing);
    await tester.ensureVisible(find.byKey(const Key('guided-style-lightweight')));
    await tester.tap(find.byKey(const Key('guided-style-lightweight')));
    await tester.pump();
    expect(find.byKey(const Key('guided-native-platform-view')), findsNothing);
    expect(find.byKey(const Key('guided-live-background')), findsOneWidget);
    await tester.ensureVisible(find.byKey(const Key('guided-style-3d')));
    await tester.tap(find.byKey(const Key('guided-style-3d')));
    await tester.pump();
    expect(find.byKey(const Key('guided-native-platform-view')), findsOneWidget);
    expect(find.byKey(const Key('guided-live-background')), findsNothing);
    await tester.pumpWidget(const SizedBox());
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  testWidgets('native guided foreground sends real transport, then explicit lightweight fallback; box restores only local design', (tester) async {
    final root = (await tester.runAsync(() => Directory.systemTemp.createTemp('guided-native-')))!;
    addTearDown(() => root.delete(recursive: true));
    await tester.runAsync(() => File('${root.path}/labs-light-box-box-motion-v1.json').writeAsString('{"schema":1,"reduce":true}'));
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    final channels = <MethodChannel>[];
    final calls = <(String, Object?)>[];
    bool admitFrame = true;
    messenger.setMockMethodCallHandler(SystemChannels.platform_views, (call) async {
      if (call.method == 'create') {
        final args = call.arguments as Map;
        final ch = MethodChannel('${args['viewType']}/${args['id']}');
        channels.add(ch);
        messenger.setMockMethodCallHandler(ch, (call) async {
          calls.add((call.method, call.arguments));
          return call.method == 'frame' ? admitFrame : true;
        });
        return null;
      }
      return null;
    });
    addTearDown(() {
      messenger.setMockMethodCallHandler(SystemChannels.platform_views, null);
      for (final ch in channels) {
        messenger.setMockMethodCallHandler(ch, null);
      }
    });
    Widget host(GuidedNativeStyle style, double elapsed, bool playing) => MaterialApp(
      home: Scaffold(body: GuidedNativePractice(
        key: ValueKey(style.name),
        root: root,
        style: style,
        elapsedSeconds: elapsed,
        playing: playing,
        reducedMotion: false,
        fallback: const Center(child: Text('Lightweight')),
        testNativeOverride: true,
      )),
    );
    await tester.runAsync(() async {
      await tester.pumpWidget(host(GuidedNativeStyle.energyBall, 35, true));
      await Future<void>.delayed(const Duration(milliseconds: 100));
    });
    await tester.pump();
    expect(find.byKey(const Key('guided-native-platform-view')), findsOneWidget);
    Map<dynamic,dynamic> lastFrame() => jsonDecode(calls.where((c) => c.$1 == 'frame').last.$2 as String) as Map;
    expect(lastFrame()['motion_ms'], 35000);
    expect(lastFrame()['field'], 'sphere');
    expect(lastFrame()['overlay'], false);
    expect(lastFrame()['playing'], true);
    await tester.pumpWidget(host(GuidedNativeStyle.energyBall, 37, false));
    await tester.pump();
    expect(lastFrame()['motion_ms'], 37000);
    expect(lastFrame()['playing'], false);
    admitFrame = false;
    await tester.pumpWidget(host(GuidedNativeStyle.energyBall, 40, true));
    await tester.pump();
    expect(find.byKey(const Key('guided-native-fallback')), findsOneWidget);
    expect(find.text('Lightweight'), findsOneWidget);
    expect(find.byKey(const Key('guided-native-platform-view')), findsNothing);

    calls.clear();
    await tester.runAsync(() async {
      await tester.pumpWidget(host(GuidedNativeStyle.box, 9, true));
      await Future<void>.delayed(const Duration(milliseconds: 100));
    });
    await tester.pump();
    expect(find.byKey(const Key('guided-native-platform-view')), findsOneWidget);
    expect(calls.map((c) => c.$1), containsAll(['ready','pause','restoreDesign','presentationFullscreen','motion']));
    expect(calls.where((c) => c.$1 == 'motion').last.$2, true);
    expect(calls.map((c) => c.$1), isNot(contains('play')));
    expect(calls.map((c) => c.$1), isNot(contains('position')));
    expect(calls.map((c) => c.$1), isNot(contains('saveDesign')));
    await tester.pumpWidget(const SizedBox());
    await tester.pump();
    expect(tester.takeException(), isNull);
  });
}
