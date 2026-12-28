// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/guided_native_practice.dart';
import 'package:ocf_preview/energy_ball_cycle.dart';
import 'package:ocf_preview/guided_playback.dart';
import 'package:ocf_preview/guided_visual_slots.dart';
import 'package:ocf_preview/timeline.dart';
import 'package:ocf_preview/stillwater_labs.dart';

void main() {
  test('actual typed 3D sphere expands, retains, contracts and preserves optional overlay', () {
    const appearance = StillwaterAppearance(pose: 'supine', expansion: .25);
    for (final style in [GuidedNativeStyle.energyBall, GuidedNativeStyle.rebal]) {
      final track = guidedNativeField(appearance, style);
      for (final duration in [10.0, 1200.0, 1800.0]) {
        for (final fraction in [0.0, .27, .60, .90, 1.0]) {
          final elapsed = duration * fraction;
          final ms = EnergyBallCycle.positionMs(elapsed, duration);
          final expected = EnergyBallCycle.atPosition(ms);
          final frame = stillwaterFrame(track.frameAt(ms), motionMs: elapsed * 1000, playing: false);
          expect(frame['pose'], 'supine');
          expect(frame['field'], 'sphere');
          expect(frame['overlay'], style == GuidedNativeStyle.rebal && expected.rebalOverlay);
          expect(frame['expansion'], closeTo(expected.expansion, 1e-9));
          expect(frame['motion_ms'], elapsed * 1000);
          expect(frame['playing'], false);
        }
        expect(track.frameAt(EnergyBallCycle.positionMs(duration * .27, duration)).expansion, closeTo(.5, 1e-9));
        expect(track.frameAt(EnergyBallCycle.positionMs(duration * .90, duration)).expansion, closeTo(.5, 1e-9));
      }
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
    final native = find.byKey(const Key('guided-native-platform-view'));
    expect(native, findsOneWidget);
    expect(find.byKey(const Key('guided-live-background')), findsNothing);
    final view = tester.element(native);
    final exit = find.byKey(const Key('guided-fullscreen'));
    await tester.tap(exit);
    await tester.pump();
    final rect = tester.getRect(native);
    final channelCount = channels.length;
    await tester.pump(const Duration(seconds: 4));
    await tester.pump(const Duration(milliseconds: 200));
    expect(exit.hitTestable(), findsNothing);
    expect(tester.getRect(native), rect);
    expect(tester.element(native), same(view));
    expect(channels.length, channelCount);
    await tester.tapAt(rect.center);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 200));
    expect(exit.hitTestable(), findsOneWidget);
    await tester.tap(exit);
    await tester.pump();
    expect(tester.element(native), same(view));
    expect(channels.length, channelCount);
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

  testWidgets('recording box restores private design and drives exact phase positions without local playback', (tester) async {
    final root = (await tester.runAsync(() => Directory.systemTemp.createTemp('guided-recording-box-')))!;
    addTearDown(() => root.delete(recursive: true));
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    final channels = <MethodChannel>[];
    final calls = <(String,Object?)>[];
    messenger.setMockMethodCallHandler(SystemChannels.platform_views, (call) async {
      if (call.method == 'create') {
        final args = call.arguments as Map;
        final ch = MethodChannel('${args['viewType']}/${args['id']}');
        channels.add(ch);
        messenger.setMockMethodCallHandler(ch, (call) async {
          calls.add((call.method,call.arguments));
          return call.method == 'status' ? '{"chosenCount":13}' : true;
        });
      }
      return null;
    });
    addTearDown(() {
      messenger.setMockMethodCallHandler(SystemChannels.platform_views, null);
      for (final ch in channels) messenger.setMockMethodCallHandler(ch, null);
    });
    Widget host(String phase, double progress) => MaterialApp(home: Scaffold(body: GuidedNativePractice(
      root: root, style: GuidedNativeStyle.box, elapsedSeconds: 0, durationSeconds: 1,
      playing: false, reducedMotion: false, fallback: const Text('fallback'),
      recordingBoxPhase: phase, recordingBoxProgress: progress, testNativeOverride: true)));
    await tester.runAsync(() async {
      await tester.pumpWidget(host('open', .5));
      await Future<void>.delayed(const Duration(milliseconds: 100));
    });
    await tester.pump();
    expect(calls.any((c) => c.$1 == 'restoreDesign'), isTrue);
    double lastPosition() => (calls.lastWhere((c) => c.$1 == 'position').$2 as num).toDouble();
    expect(lastPosition(), closeTo(80 * guidedRecordingBoxPosition('open', .5, 13), 1e-8));
    await tester.pumpWidget(host('place', .5)); await tester.pump();
    expect(lastPosition(), closeTo(80 * guidedRecordingBoxPosition('place', .5, 13), 1e-8));
    await tester.pumpWidget(host('close', .5)); await tester.pump();
    expect(lastPosition(), closeTo(80 * guidedRecordingBoxPosition('close', .5, 13), 1e-8));
    await tester.pumpWidget(host('open', 0)); await tester.pump();
    expect(lastPosition(), 0);
    expect(calls.any((c) => c.$1 == 'play'), isFalse);
    await tester.pumpWidget(const SizedBox()); await tester.pump();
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
        durationSeconds: 60,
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
    expect(lastFrame()['expansion'], 1);
    await tester.pumpWidget(host(GuidedNativeStyle.energyBall, 37, false));
    await tester.pump();
    expect(lastFrame()['motion_ms'], 37000);
    expect(lastFrame()['playing'], false);
    await tester.pumpWidget(host(GuidedNativeStyle.energyBall, 54, false));
    await tester.pump();
    expect(lastFrame()['expansion'], closeTo(.5, 1e-9)); // paused seek, contracting
    await tester.pumpWidget(host(GuidedNativeStyle.energyBall, 0, false));
    await tester.pump();
    expect(lastFrame()['expansion'], 0);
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
