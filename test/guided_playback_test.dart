// SPDX-License-Identifier: Apache-2.0
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/guided_playback.dart';
import 'package:ocf_preview/visual_practice_modules.dart';
import 'package:ocf_preview/guided_visual_slots.dart';
import 'package:ocf_preview/template_preparation.dart';
import 'package:ocf_preview/timeline.dart';

SessionSegment typedPrep(PreparationPart part, int seconds) =>
    PreparationStep(
      part: part,
      option: PreparationOption.full,
      mode: PreparationMode.silent,
      durationFrames: seconds * timelineRate,
    ).compileBlocks({}).single;

SessionSegment hold(int level, int seconds) => SessionSegment(
  title: 'Localized title is deliberately irrelevant',
  voices: const [],
  fixedFrames: seconds * timelineRate,
  focusLevel: level,
);

SessionSegment unknown(int seconds) => SessionSegment(
  title: 'REBAL / Energy Ball',
  voices: const [],
  fixedFrames: seconds * timelineRate,
);

void main() {
  test('exact compiled preparation identity, durations, caps, gaps and seeks', () {
    final prep = typedPrep(PreparationPart.energyBall, 10);
    expect(guidedPreparationSlot(prep), GuidedPreparationSlot.energyBall);
    expect(guidedPreparationSlot(prep.rename('Changed entirely')), GuidedPreparationSlot.energyBall);
    expect(guidedPreparationSlot(prep.withLevels()), GuidedPreparationSlot.energyBall);
    expect(guidedPreparationSlot(SessionSegment.fromJson(prep.toJson())), isNull);
    final timeline = SessionTimeline(title: 'Test', blocks: [
      typedPrep(PreparationPart.box, 5), prep, unknown(5), hold(15, 10), hold(21, 20),
    ]);
    final plan = GuidedPlaybackPlan.fromTimeline(
      timeline, [5, 10, 5, 10, 20].map((s) => s * timelineRate).toList(),
      35 * timelineRate,
    )!;
    expect(plan.totalFrames, 35 * timelineRate);
    expect(plan.at(0)?.slot, 'part.preparation');
    expect(plan.at(4.99)?.slot, 'part.preparation');
    expect(plan.at(5)?.slot, 'part.energy-ball');
    expect(plan.at(15), isNull);
    expect(plan.at(20)?.slot, 'focus.15');
    expect(plan.at(30)?.slot, 'focus.21');
    expect(plan.at(35), isNull);
    expect(plan.at(5)?.slot, 'part.energy-ball');
    expect(plan.at(double.nan), isNull);
    final customHold = withGuidedFocusLevel(unknown(10), 49);
    expect(GuidedPlaybackPlan.fromTimeline(SessionTimeline(title: 'Local explicit hold', blocks: [customHold]), [10 * timelineRate], 0)!.at(0)?.slot, 'focus.49');
    expect(guidedFocusLevel(customHold.withLevels()), 49);
    expect(GuidedPlaybackPlan.fromTimeline(timeline, [10], 0), isNull);
    expect(GuidedPlaybackPlan.fromTimeline(SessionTimeline(title: 'No cues', blocks: [unknown(5)]), [5 * timelineRate], 0), isNull);
    expect(GuidedPlaybackPlan.fromTimeline(timeline, [5,10,5,10,20].map((s)=>s*timelineRate).toList(), 2 * timelineRate)!.at(2), isNull);
  });

  testWidgets('one live visual route follows transport, gaps, pause, seek and release without changing audio', (tester) async {
    final root = (await tester.runAsync(() => Directory.systemTemp.createTemp('guided-playback-')))!;
    addTearDown(() => root.delete(recursive: true));
    final timeline = SessionTimeline(title: 'Typed', blocks: [
      typedPrep(PreparationPart.box, 5), typedPrep(PreparationPart.energyBall, 10), unknown(5), hold(15, 10),
    ]);
    final plan = GuidedPlaybackPlan.fromTimeline(
      timeline, [5, 10, 5, 10].map((s) => s * timelineRate).toList(), 0,
    )!;
    GuidedTransport transport = (seconds: 0, active: true, playing: true);
    int toggles = 0;
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 760);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.view.resetPhysicalSize);
    await tester.runAsync(() async {
      await tester.pumpWidget(MaterialApp(home: GuidedPlaybackPage(
        root: root,
        plan: plan,
        forceLightweight: true,
        readTransport: () => transport,
        onToggle: () => toggles++,
      )));
      await Future<void>.delayed(const Duration(milliseconds: 100));
    });
    await tester.pump();
    expect(find.byKey(const Key('guided-current-block')), findsOneWidget);
    expect(find.byKey(const Key('guided-live-background')), findsOneWidget);
    expect(toggles, 0);
    transport = (seconds: 6, active: true, playing: true);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.text('Energy Ball'), findsOneWidget);
    final ballCanvas = find.byKey(const Key('guided-energy-ball-canvas'));
    expect(find.text('Begin at the heart center · 0%'), findsOneWidget);
    final startPainter = tester.widget<CustomPaint>(ballCanvas).painter!;
    transport = (seconds: 7.7, active: true, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.text('Expand around the body · 50%'), findsOneWidget);
    final middlePainter = tester.widget<CustomPaint>(ballCanvas).painter!;
    expect(middlePainter.shouldRepaint(startPainter), isTrue);
    transport = (seconds: 8.6, active: true, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.text('Expand around the body · 80%'), findsOneWidget);
    expect(tester.widget<CustomPaint>(ballCanvas).painter!.shouldRepaint(middlePainter), isTrue,
        reason: 'Radius changes within the same phase must trigger a real repaint');
    await tester.ensureVisible(find.byKey(const Key('guided-style-rebal')));
    await tester.tap(find.byKey(const Key('guided-style-rebal')));
    await tester.pump();
    expect(find.byType(GuidedBlockRebal), findsNothing);
    transport = (seconds: 11, active: true, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.text('Let the field circulate · 100%'), findsOneWidget);
    expect(ballCanvas, findsOneWidget);
    expect(find.byType(GuidedBlockRebal), findsOneWidget);
    transport = (seconds: 14, active: true, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.text('Draw the sphere back toward the heart · 50%'), findsOneWidget);
    expect(ballCanvas, findsOneWidget);
    transport = (seconds: 17, active: true, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.byKey(const Key('guided-no-cue')), findsOneWidget);
    expect(find.byKey(const Key('guided-live-background')), findsNothing);
    transport = (seconds: 23, active: true, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.text('Focus 15'), findsOneWidget);
    await tester.tap(find.byKey(const Key('guided-fullscreen')));
    await tester.pump();
    expect(find.byKey(const Key('guided-current-block')), findsNothing);
    expect(find.byKey(const Key('guided-live-background')), findsOneWidget);
    await tester.tap(find.byKey(const Key('guided-fullscreen')));
    await tester.pump();
    tester.view.physicalSize = const Size(760,390);
    await tester.pump();
    expect(find.text('Focus 15'), findsOneWidget);
    transport = (seconds: 6, active: true, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.text('Energy Ball'), findsOneWidget);
    transport = (seconds: 0, active: false, playing: false);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 170)));
    await tester.pump();
    expect(find.byKey(const Key('guided-no-cue')), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await tester.pump();
    expect(toggles, 0);
    expect(tester.takeException(), isNull);
  });
}
