// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:ocf_preview/guided_preference_transfer.dart';
import 'package:ocf_preview/media.dart';
import 'package:ocf_preview/energy_bar_audio.dart';
import 'package:ocf_preview/paths_model.dart';
import 'package:ocf_preview/stillwater_labs.dart';
import 'package:ocf_preview/visual_guided_pacing.dart';
import 'package:ocf_preview/visual_practice_centers.dart';
import 'package:ocf_preview/visual_practice_labs.dart';
import 'package:ocf_preview/visual_practice_modules.dart';

void main() {
  test('exact Labs export-only producer serializes 22 compatible preference slots without personal content', () async {
    final root = await Directory.systemTemp.createTemp('ocf-labs-producer-');
    addTearDown(() => root.delete(recursive: true));
    await LocalVisualPracticePreferences(root)
        .save(const VisualPracticePreferences(color: BallColor.lilac));
    await LocalModulePreferences(root).saveBox(const BoxChoices(motion: false));
    final legacy = const RebalChoices(size: RebalSize.spacious).toJson()
      ..['schema'] = 1
      ..remove('scene');
    final old = await File('${root.path}/visual-rebal-labs-v1.json')
        .writeAsString(jsonEncode(legacy));
    await LocalCenterPreferences(root).save(CenterPreferences(motion: true));
    await LocalStillwaterAppearance(root)
        .save(const StillwaterAppearance(labels: false));
    await PathsMapStore(root).save(PathsMap(duration: 1800, loop: false));
    for (final s in ['box', 'trip']) {
      await File('${root.path}/labs-light-box-$s-motion-v1.json')
          .writeAsString(jsonEncode({'schema': 1, 'reduce': true}));
    }
    for (final s in GuidedPracticeScene.values) {
      await GuidedPracticePacingStore(
        root,
        s,
      ).save(const GuidedPracticePacing(seconds: 900, loop: false));
    }
    for (final s in VisualAudioScene.values) {
      await EnergyBarAudioStore(root, scene: s).save(
        EnergyBarAudioPreferences(
          narrationKey: '${'a' * 64}.wav',
          durationSeconds: 120,
        ),
      );
    }
    final secret = await File('${root.path}/unrelated-private-pictures.json')
        .writeAsString('synthetic-private-marker');
    final bundle = await GuidedPreferenceTransfer(ManagedLibrary(root))
        .snapshot();
    expect(bundle.ids, hasLength(22));
    expect(
      GuidedPreferenceBundle.decode(bundle.encode()).encode(),
      bundle.encode(),
    );
    expect(bundle.encode(), isNot(contains(root.path)));
    expect(bundle.encode(), isNot(contains('synthetic-private-marker')));
    expect((jsonDecode(bundle.encode())['preferences']['rebal']['schema']), 2);
    expect(await old.readAsString(), jsonEncode(legacy));
    expect(await secret.readAsString(), 'synthetic-private-marker');
  });
}
