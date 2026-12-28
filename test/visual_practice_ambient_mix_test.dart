// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/energy_bar_audio.dart';
import 'package:ocf_preview/energy_bar_labs.dart';
import 'package:ocf_preview/engine.dart';
import 'package:ocf_preview/l10n/app_localizations.dart';
import 'package:ocf_preview/level_slider.dart';
import 'package:ocf_preview/media.dart';
import 'package:ocf_preview/managed_source_picker.dart';

const bed = LocalAudio(
  'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
  'wav',
  'Bed',
  MediaRole.signalBed,
  2,
);
const voice = LocalAudio(
  'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
  'wav',
  'Voice',
  MediaRole.narration,
  2,
);
const ambient = LocalAudio(
  'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc',
  'wav',
  'Ambience',
  MediaRole.ambience,
  2,
);

class PickerLibrary extends ManagedLibrary {
  PickerLibrary(super.root);
  File? next;
  MediaRole? requested;
  @override
  Future<LocalAudio?> pickAndImport(MediaRole role) async {
    requested = role;
    final file = next;
    if (file == null) return null;
    return importFile(file, file.uri.pathSegments.last, role);
  }
}

Future<File> waveFile(Directory root, String name, int sample) async {
  const frames = 48000 * 2;
  final bytes = ByteData(44 + frames * 4);
  void text(int at, String value) {
    for (final (i, c) in value.codeUnits.indexed) {
      bytes.setUint8(at + i, c);
    }
  }

  text(0, 'RIFF');
  bytes.setUint32(4, bytes.lengthInBytes - 8, Endian.little);
  text(8, 'WAVE');
  text(12, 'fmt ');
  bytes.setUint32(16, 16, Endian.little);
  bytes.setUint16(20, 1, Endian.little);
  bytes.setUint16(22, 2, Endian.little);
  bytes.setUint32(24, 48000, Endian.little);
  bytes.setUint32(28, 192000, Endian.little);
  bytes.setUint16(32, 4, Endian.little);
  bytes.setUint16(34, 16, Endian.little);
  text(36, 'data');
  bytes.setUint32(40, frames * 4, Endian.little);
  for (var i = 0; i < frames; i++) {
    bytes.setInt16(44 + i * 4, sample, Endian.little);
    bytes.setInt16(46 + i * 4, sample, Endian.little);
  }
  return File('${root.path}/$name.wav')
      .writeAsBytes(bytes.buffer.asUint8List());
}

Future<void> until(WidgetTester tester, bool Function() ready) async {
  for (var i = 0; i < 300 && !ready(); i++) {
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 10)),
    );
    await tester.pump(const Duration(milliseconds: 20));
  }
  expect(ready(), isTrue);
}

Future<void> tap(WidgetTester tester, Finder finder) async {
  if (finder.evaluate().isEmpty) {
    await tester.scrollUntilVisible(
      finder,
      250,
      scrollable: find.byType(Scrollable).first,
    );
  }
  await tester.ensureVisible(finder);
  await tester.tap(finder.hitTestable());
  await tester.pump(const Duration(milliseconds: 400));
}

MaterialApp host(Widget page, [Locale locale = const Locale('en')]) =>
    MaterialApp(
      locale: locale,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        ...GlobalMaterialLocalizations.delegates,
      ],
      home: page,
    );

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('All eight roles resolve, legacy files are not overwritten, and each scene restores independently', () async {
    final dir = await Directory.systemTemp.createTemp('visual-mix-v2-');
    addTearDown(() => dir.delete(recursive: true));
    final legacy = File('${dir.path}/energy-bar-audio-v1.json');
    final old = jsonEncode({
      'schema': 1,
      'bed': bed.key,
      'narration': voice.key,
      'bedGain': .37,
      'narrationGain': .82,
      'durationSeconds': 300,
    });
    await legacy.writeAsString(old);
    final store = EnergyBarAudioStore(dir);
    final before = await store.load();
    expect(before.bedKey, bed.key);
    expect(before.narrationKey, voice.key);
    expect(before.ambienceKey, isNull);
    expect(before.bedGain, .37);
    expect(before.narrationGain, .82);
    expect(before.ambienceGain, .25);
    expect(before.masterGain, isNull);
    for (var mask = 0; mask < 8; mask++) {
      final prefs = EnergyBarAudioPreferences(
        bedKey: mask & 1 != 0 ? bed.key : null,
        narrationKey: mask & 2 != 0 ? voice.key : null,
        ambienceKey: mask & 4 != 0 ? ambient.key : null,
        bedGain: .4,
        narrationGain: .6,
        ambienceGain: .8,
        masterGain: .42,
      );
      expect(prefs.hasAudio, mask != 0);
      final resolved = resolveEnergyBarAudio(prefs, [bed, voice, ambient], {});
      expect(resolved.bed, mask & 1 != 0 ? bed : null);
      expect(resolved.narration, mask & 2 != 0 ? voice : null);
      expect(resolved.ambience, mask & 4 != 0 ? ambient : null);
      await store.save(prefs);
      expect((await store.load()).toJson(), prefs.toJson());
    }
    expect(await legacy.readAsString(), old);
    for (final scene in VisualAudioScene.values.where(
      (s) => s != VisualAudioScene.energyBar,
    )) {
      final s = EnergyBarAudioStore(dir, scene: scene);
      expect((await s.load()).hasAudio, isFalse);
      await s.save(
        const EnergyBarAudioPreferences(ambienceKey: null, ambienceGain: .9),
      );
      expect((await s.load()).ambienceGain, .9);
    }
    expect((await store.load()).ambienceGain, .8);
    expect(
      () => resolveEnergyBarAudio(
        EnergyBarAudioPreferences(ambienceKey: bed.key),
        [bed],
        {},
      ),
      throwsFormatException,
    );
    expect(
      () => resolveEnergyBarAudio(
        EnergyBarAudioPreferences(ambienceKey: ambient.key),
        [ambient],
        {ambient.key},
      ),
      throwsFormatException,
    );
    expect(
      () => resolveEnergyBarAudio(
        EnergyBarAudioPreferences(ambienceKey: ambient.key),
        [ambient],
        {},
        officialBedKeys: {ambient.key},
      ),
      throwsFormatException,
    );
    expect(
      () => EnergyBarAudioPreferences.decode(
        jsonEncode({...before.toJson(), 'ambienceGain': 2}),
      ),
      throwsFormatException,
    );
    expect(
      () => EnergyBarAudioPreferences.decode(
        jsonEncode({...before.toJson(), 'ambience': '/unmanaged/path'}),
      ),
      throwsFormatException,
    );
  });

  for (final (locale, label, level, title, individual) in [
    (
      const Locale('en'),
      'Optional background ambience',
      'Background volume',
      'Live audio mix',
      'Individual audio levels',
    ),
    (
      const Locale('es'),
      'Sonido ambiental opcional',
      'Volumen del ambiente',
      'Mezcla de audio en directo',
      'Niveles de audio individuales',
    ),
    (
      const Locale('pt', 'BR'),
      'Som ambiente opcional',
      'Volume do ambiente',
      'Mixagem de áudio ao vivo',
      'Níveis de áudio individuais',
    ),
    (
      const Locale('fr'),
      'Ambiance sonore facultative',
      'Volume de l’ambiance',
      'Mixage audio en direct',
      'Niveaux audio individuels',
    ),
  ]) {
    testWidgets('Audio source and live mix labels in $locale', (tester) async {
      final dir = Directory.systemTemp.createTempSync('visual-mix-locale-');
      addTearDown(() => dir.deleteSync(recursive: true));
      final lib = ManagedLibrary(dir);
      final engine = NativeEngine(independent: true);
      addTearDown(engine.dispose);
      final source = await tester.runAsync(() async {
        final file = await waveFile(dir, 'Fixture ambient', 1000);
        return lib.importFile(file, 'Fixture ambient.wav', MediaRole.ambience);
      });
      final prefs = EnergyBarAudioPreferences(ambienceKey: source!.key);
      final access = EnergyBarAudioAccess(
        library: lib,
        engine: engine,
        acceptedTakeKeys: {},
        start: (_, _, _) async => false,
        changed: () {},
        resume: () async {},
        focusPicker: (_) => const SizedBox(),
        masterVolume: () => 1,
        setMasterVolume: (_) {},
      );
      await tester.binding.setSurfaceSize(const Size(410, 1500));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.runAsync(() async {
        await tester.pumpWidget(
          host(
            EnergyBarAudioSettings(
              access: access,
              initial: prefs,
              scene: VisualAudioScene.paths,
            ),
            locale,
          ),
        );
        await Future<void>.delayed(const Duration(milliseconds: 50));
      });
      await until(
        tester,
        () =>
            find.text(label).evaluate().isNotEmpty &&
            find.byType(LinearProgressIndicator).evaluate().isEmpty,
      );
      expect(find.text(label), findsOneWidget);
      expect(
        find.byWidgetPredicate((w) => w is LevelSlider && w.label == level),
        findsOneWidget,
      );
      await tester.pumpWidget(
        host(
          Scaffold(
            body: VisualAudioVolumeButton(
              access: access,
              settings: prefs,
              scene: VisualAudioScene.paths,
              onSaved: (_) {},
            ),
          ),
          locale,
        ),
      );
      expect(
        find.byKey(const Key('visual-audio-master-inline')),
        findsOneWidget,
      );
      await tap(tester, find.byKey(const Key('visual-audio-volume')));
      final dialog = find.byType(AlertDialog);
      expect(
        find.descendant(of: dialog, matching: find.text(title)),
        findsOneWidget,
      );
      final sliders = find.descendant(
        of: dialog,
        matching: find.byType(LevelSlider),
      );
      expect(sliders, findsOneWidget);
      expect(find.text(individual), findsOneWidget);
      await tap(tester, find.text(individual));
      expect(sliders, findsNWidgets(4));
      expect(
        find.byWidgetPredicate((w) => w is LevelSlider && w.label == level),
        findsOneWidget,
      );
      await tap(tester, find.text(individual));
      expect(sliders, findsOneWidget);
      await tap(
        tester,
        find.descendant(of: dialog, matching: find.byType(TextButton)),
      );
      await tap(tester, find.byKey(const Key('visual-audio-volume')));
      expect(sliders, findsOneWidget);
      await tester.pumpWidget(const SizedBox());
    }, skip: Platform.environment['OCF_VISUAL_MIX_PACED_NULL'] != '1');
  }

  testWidgets('live mix rejects stale fullscreen gain and dialog callbacks', (tester) async {
    final dir = Directory.systemTemp.createTempSync('visual-mix-action-gate-');
    addTearDown(() => dir.deleteSync(recursive: true));
    final engine = NativeEngine(independent: true);
    addTearDown(engine.dispose);
    var allowed = false;
    var master = .6;
    var saves = 0;
    final access = EnergyBarAudioAccess(
      library: ManagedLibrary(dir), engine: engine, acceptedTakeKeys: {},
      start: (_, _, _) async => false, changed: () {}, resume: () async {},
      focusPicker: (_) => const SizedBox(), masterVolume: () => master,
      setMasterVolume: (value) => master = value,
    );
    await tester.pumpWidget(host(Scaffold(body: VisualAudioVolumeButton(
      access: access, settings: const EnergyBarAudioPreferences(),
      scene: VisualAudioScene.stillwater,
      canInteract: () => allowed, onSaved: (_) => saves++,
    ))));
    final slider = find.byKey(const Key('visual-audio-master-inline'));
    final button = find.byKey(const Key('visual-audio-volume'));
    // Deliberately bypass widget hit-testing, as native Android replay can.
    tester.widget<LevelSlider>(slider).onChanged!(.2);
    tester.widget<OutlinedButton>(button).onPressed!();
    await tester.pump();
    expect(master, .6);
    expect(saves, 0);
    expect(find.byType(AlertDialog), findsNothing);
    allowed = true;
    await tester.runAsync(() async {
      tester.widget<LevelSlider>(slider).onChanged!(.8);
      await tester.pump();
      final deadline = Stopwatch()..start();
      final store = EnergyBarAudioStore(dir, scene: VisualAudioScene.stillwater);
      while ((await store.load()).masterGain != .8 &&
          deadline.elapsed < const Duration(seconds: 2)) {
        await Future<void>.delayed(const Duration(milliseconds: 10));
      }
      expect((await store.load()).masterGain, .8);
    });
    expect(master, .8);
    expect(saves, 1);
    await tap(tester, button);
    expect(find.byType(AlertDialog), findsOneWidget);
    expect(find.text('Individual audio levels'), findsOneWidget);
    await tap(tester, find.descendant(of: find.byType(AlertDialog), matching: find.byType(TextButton)));
    await tester.pumpWidget(const SizedBox());
  }, skip: Platform.environment['OCF_VISUAL_MIX_PACED_NULL'] != '1');

  testWidgets(
    'Actual lesson audio settings route: distinct source library, existing presets, file, live mix, persisted gains and unchanged clock',
    (tester) async {
      final dir = Directory.systemTemp.createTempSync('visual-mix-route-');
      addTearDown(() => dir.deleteSync(recursive: true));
      final lib = PickerLibrary(dir);
      final engine = NativeEngine(independent: true);
      addTearDown(engine.dispose);
      final chosen = await tester.runAsync(() async {
        final f1 = await waveFile(dir, 'Fixture bed', 1000),
            f2 = await waveFile(dir, 'Fixture narration', 2000),
            f3 = await waveFile(dir, 'Fixture ambience', 3000);
        return [
          await lib.importFile(f1, 'Fixture bed.wav', MediaRole.signalBed),
          await lib.importFile(
            f2,
            'Fixture narration.wav',
            MediaRole.narration,
          ),
          await lib.importFile(f3, 'Fixture ambience.wav', MediaRole.ambience),
        ];
      });
      print('QA route fixtures imported');
      var master = .75;
      var starts = 0;
      final access = EnergyBarAudioAccess(
        library: lib,
        engine: engine,
        acceptedTakeKeys: {},
        start: (selection, duration, scene) async {
          starts++;
          if (selection.masterGain case final level?) {
            master = level;
            engine.setVolume(level);
          }
          final resolved = await resolveVisualAudioForPlayback(
            selection,
            lib,
            await lib.list(),
            {},
            [],
          );
          engine.playVisualPracticeMix(
            energyBarAudioBlock(
              settings: selection,
              duration: duration,
              scene: scene,
              bedPath: resolved.bed == null ? null : lib.pathOf(resolved.bed!),
              narrationPath: resolved.narration == null
                  ? null
                  : lib.pathOf(resolved.narration!),
            ),
            ambiencePath: resolved.ambience == null
                ? null
                : lib.pathOf(resolved.ambience!),
            ambienceGain: selection.ambienceGain,
          );
          return true;
        },
        changed: () {},
        resume: () async => engine.resume(),
        focusPicker: (_) => const Text('Focus catalog'),
        masterVolume: () => master,
        setMasterVolume: (value) {
          master = value;
          engine.setVolume(value);
        },
      );
      await tester.binding.setSurfaceSize(const Size(410, 1500));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final messenger =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      final channels = <MethodChannel>[];
      messenger.setMockMethodCallHandler(SystemChannels.platform_views, (
        call,
      ) async {
        if (call.method == 'create') {
          final args = call.arguments as Map;
          final ch = MethodChannel('${args['viewType']}/${args['id']}');
          channels.add(ch);
          messenger.setMockMethodCallHandler(ch, (_) async => true);
        }
        return null;
      });
      addTearDown(() {
        messenger.setMockMethodCallHandler(SystemChannels.platform_views, null);
        for (final ch in channels) messenger.setMockMethodCallHandler(ch, null);
      });
      await tester.runAsync(() async {
        await tester.pumpWidget(
          host(EnergyBarLabsPage(audio: access, root: dir)),
        );
        await Future<void>.delayed(const Duration(milliseconds: 60));
      });
      await tester.pump();
      final settingsButton = find.byKey(const Key('energy-bar-audio-settings'));
      await until(
        tester,
        () =>
            settingsButton.evaluate().isNotEmpty &&
            tester.widget<OutlinedButton>(settingsButton).onPressed != null,
      );
      print('QA lesson loaded');
      await tester.runAsync(() async {
        await tap(tester, settingsButton);
        await Future<void>.delayed(const Duration(milliseconds: 70));
      });
      await until(
        tester,
        () =>
            find.byType(EnergyBarAudioSettings).evaluate().isNotEmpty &&
            find.byType(LinearProgressIndicator).evaluate().isEmpty,
      );
      Future<void> choose(
        String key,
        String label,
        List<String> excluded,
      ) async {
        final chooser = find.byKey(Key(key));
        final button = find.descendant(
          of: chooser,
          matching: find.widgetWithText(OutlinedButton, 'Library'),
        );
        await tap(tester, button);
        final dialog = find.byType(AlertDialog);
        expect(
          find.descendant(of: dialog, matching: find.text(label)),
          findsOneWidget,
        );
        for (final text in excluded)
          expect(
            find.descendant(of: dialog, matching: find.text(text)),
            findsNothing,
          );
        await tap(
          tester,
          find.descendant(of: dialog, matching: find.text(label)),
        );
      }

      print('QA settings loaded');
      await choose('energy-bar-bed-source', chosen![0].title, [
        chosen[1].title,
        chosen[2].title,
      ]);
      await choose('energy-bar-narration-source', chosen[1].title, [
        chosen[0].title,
        chosen[2].title,
      ]);
      await choose('visual-ambience-source', chosen[2].title, [
        chosen[0].title,
        chosen[1].title,
      ]);
      print('QA three library roles selected');
      final ambientChooser = find.byKey(const Key('visual-ambience-source'));
      // Existing verified local field asset presets (no network). Inspect real picker.
      await tap(
        tester,
        find.descendant(
          of: ambientChooser,
          matching: find.widgetWithText(OutlinedButton, 'Presets'),
        ),
      );
      expect(find.byType(ManagedSourcePresets), findsOneWidget);
      expect(
        find.descendant(
          of: find.byType(ManagedSourcePresets),
          matching: find.byType(ListTile),
        ),
        findsNWidgets(managedAmbiencePresets.length),
      );
      await tester.runAsync(() async {
        await tap(
          tester,
          find
              .descendant(
                of: find.byType(ManagedSourcePresets),
                matching: find.byType(ListTile),
              )
              .first,
        );
        await Future<void>.delayed(const Duration(milliseconds: 50));
      });
      await until(tester, () => find.byType(AlertDialog).evaluate().isEmpty);
      final presetLibrary = await tester.runAsync(() => lib.list());
      expect(
        presetLibrary!.any(
          (item) =>
              item.role == MediaRole.ambience &&
              item.title.toLowerCase().contains('rain'),
        ),
        isTrue,
      );
      print('QA existing preset imported');
      // A real local chosen file, same existing picker interface; Android SAF is
      // not available in this host test, so only its file-return boundary is faked.
      lib.next = await tester.runAsync(
        () => waveFile(dir, 'Personal background', 4000),
      );
      await tester.runAsync(() async {
        await tap(
          tester,
          find.descendant(
            of: ambientChooser,
            matching: find.widgetWithText(OutlinedButton, 'Choose file'),
          ),
        );
        await Future<void>.delayed(const Duration(milliseconds: 60));
      });
      await until(
        tester,
        () => find.text('Personal background.wav').evaluate().isNotEmpty,
      );
      expect(lib.requested, MediaRole.ambience);
      await tester.runAsync(() async {
        await tap(tester, find.byKey(const Key('energy-bar-save-audio')));
        await Future<void>.delayed(const Duration(milliseconds: 60));
      });
      await until(
        tester,
        () => find
            .byKey(const Key('energy-bar-play-audio'))
            .evaluate()
            .isNotEmpty,
      );
      print('QA source settings saved');
      final saved = await tester.runAsync(
        () => EnergyBarAudioStore(dir).load(),
      );
      expect(saved!.bedKey, chosen[0].key);
      expect(saved.narrationKey, chosen[1].key);
      expect(saved.ambienceKey, isNotNull);
      await tester.runAsync(() async {
        await tap(tester, find.byKey(const Key('energy-bar-play-audio')));
        await Future<void>.delayed(const Duration(milliseconds: 60));
      });
      await until(
        tester,
        () =>
            engine.state == PlaybackState.playing &&
            find.byKey(const Key('visual-audio-volume')).evaluate().isNotEmpty,
      );
      print('QA actual native playback started');
      final before = engine.timelineElapsed;
      await tap(tester, find.byIcon(Icons.fullscreen));
      await tester.binding.setSurfaceSize(const Size(410, 850));
      await tester.pump();
      expect(find.byIcon(Icons.fullscreen_exit), findsOneWidget);
      final inline = find.descendant(
        of: find.byKey(const Key('visual-audio-master-inline')),
        matching: find.byType(Slider),
      );
      expect(inline, findsOneWidget);
      await tester.ensureVisible(inline);
      final inlineBounds = tester.getRect(inline);
      await tester.tapAt(
        Offset(
          inlineBounds.left + inlineBounds.width * .6,
          inlineBounds.center.dy,
        ),
      );
      await tester.pump();
      expect(master, closeTo(.6, .08));
      expect(engine.state, PlaybackState.playing);
      expect(starts, 1);
      await tap(tester, find.byKey(const Key('visual-audio-volume')));
      final dialog = find.byType(AlertDialog);
      expect(find.text('Live audio mix'), findsWidgets);
      final sliders = find.descendant(
        of: dialog,
        matching: find.byType(LevelSlider),
      );
      expect(sliders, findsOneWidget);
      await tap(tester, find.byKey(const Key('visual-audio-individual-mixer')));
      expect(sliders, findsNWidgets(4));
      for (var i = 0; i < 4; i++) {
        final slider = find.descendant(
          of: sliders.at(i),
          matching: find.byType(Slider),
        );
        await tester.ensureVisible(slider);
        await tester.pump(const Duration(milliseconds: 400));
        expect(
          slider.hitTestable(),
          findsOneWidget,
          reason: 'lane $i must be reachable',
        );
        final bounds = tester.getRect(slider);
        await tester.tapAt(
          Offset(bounds.left + bounds.width * .23, bounds.center.dy),
        );
        await tester.pump(const Duration(milliseconds: 400));
        expect(
          dialog,
          findsOneWidget,
          reason: 'lane $i must not dismiss the dialog',
        );
      }
      expect(engine.state, PlaybackState.playing);
      expect(starts, 1);
      final close = find.descendant(
        of: dialog,
        matching: find.byType(TextButton),
      );
      await tap(tester, close);
      await until(
        tester,
        () =>
            find.byType(AlertDialog).evaluate().isEmpty &&
            engine.timelineElapsed > before,
      );
      EnergyBarAudioPreferences? mixed;
      for (var i = 0; i < 100; i++) {
        mixed = await tester.runAsync(() => EnergyBarAudioStore(dir).load());
        if (mixed!.bedGain < .5 &&
            mixed.narrationGain < .5 &&
            mixed.ambienceGain < .2)
          break;
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 10)),
        );
      }
      expect(mixed!.bedGain, lessThan(.5));
      expect(mixed.narrationGain, lessThan(.5));
      expect(mixed.ambienceGain, lessThan(.25));
      expect(mixed.bedKey, saved.bedKey);
      expect(mixed.narrationKey, saved.narrationKey);
      expect(mixed.ambienceKey, saved.ambienceKey);
      expect(master, lessThan(.5));
      expect(mixed.masterGain, closeTo(master, .000001));
      expect(starts, 1);
      expect(find.byIcon(Icons.fullscreen_exit), findsOneWidget);
      await tap(tester, find.byIcon(Icons.fullscreen_exit));
      await tap(tester, find.byKey(const Key('energy-bar-stop-audio')));
      expect(engine.state, PlaybackState.stopped);
      final savedOverall = mixed.masterGain;
      master = .9;
      engine.setVolume(master);
      await tester.runAsync(() async {
        await tap(tester, find.byKey(const Key('energy-bar-play-audio')));
        await Future<void>.delayed(const Duration(milliseconds: 60));
      });
      await until(
        tester,
        () => engine.state == PlaybackState.playing && starts == 2,
      );
      expect(master, closeTo(savedOverall!, .000001));
      await until(
        tester,
        () => find
            .byKey(const Key('energy-bar-stop-audio'))
            .evaluate()
            .isNotEmpty,
      );
      await tap(tester, find.byKey(const Key('energy-bar-stop-audio')));
      await tester.pumpWidget(const SizedBox());
    },
    skip: Platform.environment['OCF_VISUAL_MIX_PACED_NULL'] != '1',
    timeout: const Timeout(Duration(minutes: 2)),
  );
}
