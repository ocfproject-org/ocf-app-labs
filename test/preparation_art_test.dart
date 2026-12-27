// SPDX-License-Identifier: Apache-2.0
import 'dart:io';
import 'dart:ui' as ui;

import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/guided_visual_slots.dart';
import 'package:ocf_preview/lightweight_art.dart';
import 'package:ocf_preview/preparation_art.dart';
import 'package:ocf_preview/visual_energy_scene_settings.dart';

const _slots = [
  'part.body-comfort',
  'part.relaxation',
  'part.resonant-tuning',
  'part.focus-ten',
];

PreparationArtPainter _art(
  String slot,
  double seconds, {
  double duration = 36,
  bool reduced = false,
  bool transparent = false,
}) => PreparationArtPainter(
  slot: slot,
  seconds: seconds,
  duration: duration,
  reduced: reduced,
  transparent: transparent,
);

Future<String> _capture(
  PreparationArtPainter painter, {
  Size size = const Size(186, 274),
  String? name,
  bool empty = false,
}) async {
  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder);
  final initial = canvas.getSaveCount();
  painter.paint(canvas, size);
  expect(canvas.getSaveCount(), initial);
  final picture = recorder.endRecording();
  final image = await picture.toImage(size.width.toInt(), size.height.toInt());
  try {
    final raw = await image.toByteData(format: ui.ImageByteFormat.rawRgba);
    final pixels = raw!.buffer.asUint8List();
    if (empty) {
      expect(pixels.every((b) => b == 0), isTrue);
    } else {
      expect(pixels[3], painter.transparent ? 0 : 255);
      expect(pixels.any((b) => b > 120), isTrue);
    }
    final out = Platform.environment['OCF_PREPARATION_ART_DIR'];
    if (out != null && name != null) {
      final encoded = await image.toByteData(format: ui.ImageByteFormat.png);
      await File('$out/$name.png').writeAsBytes(encoded!.buffer.asUint8List());
    }
    return sha256.convert(pixels).toString();
  } finally {
    image.dispose();
    picture.dispose();
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('only four typed preparation slots use the new foreground', () {
    expect(
      GuidedPreparationSlot.values
          .map((e) => e.slot)
          .where(PreparationArtPainter.supports),
      orderedEquals(_slots),
    );
    for (final unsupported in [
      'part.energy-ball',
      'part.preparation',
      'focus.10',
      'free',
    ]) {
      expect(PreparationArtPainter.supports(unsupported), isFalse);
    }
  });

  testWidgets(
    'preparation illustrations follow transport, stop on reduced motion and preserve background transparency',
    (t) async {
      await t.runAsync(() async {
        for (final pose in [HumanoidPose.seated, HumanoidPose.supine]) {
          final plate = PracticePlate.watch(pose);
          await plate.load();
          expect(plate.ready, isTrue);
        }
        final unique = <String>{};
        for (final slot in _slots) {
          final start = await _capture(_art(slot, 0));
          final a = await _capture(_art(slot, 4));
          final b = await _capture(_art(slot, 11));
          expect(a, isNot(start));
          expect(b, isNot(a));
          expect(await _capture(_art(slot, 4)), a);
          expect(
            await _capture(_art(slot, double.nan, duration: double.nan)),
            start,
          );
          expect(await _capture(_art(slot, -1)), start);
          expect(
            await _capture(_art(slot, 36)),
            await _capture(_art(slot, 50)),
          );
          final still = _art(slot, 3, reduced: true);
          final later = _art(slot, 19, reduced: true);
          expect(later.shouldRepaint(still), isFalse);
          expect(_art(slot, 19).shouldRepaint(still), isTrue);
          expect(await _capture(later), await _capture(still));
          expect(await _capture(_art(slot, 11, transparent: true)), isNot(b));
          await _capture(
            _art(slot, 11, transparent: true),
            size: const Size(286, 145),
          );
          unique.add(b);
        }
        expect(unique.length, _slots.length);
        await _capture(_art('focus.10', 12), empty: true);
      });
    },
  );

  testWidgets('optional preparation frames in portrait, landscape and square', (
    t,
  ) async {
    if (Platform.environment['OCF_PREPARATION_ART_DIR'] == null) return;
    await t.runAsync(() async {
      for (final id in [HumanoidPose.seated, HumanoidPose.supine]) {
        await PracticePlate.watch(id).load();
      }
      for (final slot in _slots) {
        for (final (name, size) in [
          ('square', const Size.square(640)),
          ('portrait', const Size(424, 796)),
          ('wide', const Size(796, 424)),
        ]) {
          await _capture(_art(slot, 15), size: size, name: '$name-$slot');
        }
      }
    });
  });
}
