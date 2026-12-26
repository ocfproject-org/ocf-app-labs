// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:ocf_preview/stillwater_labs.dart';
import 'package:ocf_preview/visual_scene_cues.dart';

void main() {
  test('Stillwater default/appearance round-trip strict allowlist; ordinary build marker off', () async {
    expect(stillwaterLabsBuild, isFalse);
    expect(await installedStillwaterLabs(), isFalse);
    const a = StillwaterAppearance(
      pose: 'supine',
      field: 'sphere',
      expansion: .42,
      chakra: 'chakra-heart',
      system: 'combined',
      labels: true,
      overlay: true,
      clockwise: true,
      speed: .75,
      tint: 'lilac',
      quality: 'balanced',
      region: 'body-heart',
    );
    expect(
      StillwaterAppearance.decode(jsonEncode(a.toJson())).toJson(),
      a.toJson(),
    );
    for (final invalid in [
      {...a.toJson(), 'url': 'https://invalid'},
      {...a.toJson(), 'pose': 'bogus'},
      {...a.toJson(), 'expansion': 1.1},
      {...a.toJson(), 'speed': 3},
      {...a.toJson(), 'region': 'body-unknown'},
      {...a.toJson(), 'chakra': 'eval()'},
    ])
      expect(
        () => StillwaterAppearance.decode(jsonEncode(invalid)),
        throwsFormatException,
      );
    final root = await Directory.systemTemp.createTemp('stillwater-prefs-');
    addTearDown(() => root.delete(recursive: true));
    final prior = File('${root.path}/visual-practice-labs-v1.json');
    await prior.writeAsString('prior-appearance');
    final store = LocalStillwaterAppearance(root);
    await store.save(a);
    expect((await store.load()).toJson(), a.toJson());
    expect(await prior.readAsString(), 'prior-appearance');
    final file = File('${root.path}/stillwater-appearance-v1.json');
    await file.delete();
    await Link(file.path).create(prior.path);
    expect(
      (await store.load()).toJson(),
      const StillwaterAppearance().toJson(),
    );
    await expectLater(store.save(a), throwsA(isA<FileSystemException>()));
  });
  test('typed guide supports all actual modes, expansion and independent center state', () {
    final track = VisualCueTrack.decode(stillwaterSampleCueScript);
    expect(
      VisualCueTrack.decode(jsonEncode(track.toJson())).toJson(),
      track.toJson(),
    );
    final a = stillwaterFrame(track.frameAt(5500));
    expect(a['field'], 'sphere');
    expect(a['expansion'], closeTo(.5, 1e-8));
    expect(a['overlay'], isFalse);
    expect(stillwaterFrame(track.frameAt(7500))['expansion'], 1);
    expect(
      stillwaterFrame(track.frameAt(9000))['expansion'],
      closeTo(.5, 1e-8),
    );
    for (final pair in [
      (10000, 'nerves'),
      (12000, 'circulation'),
      (14000, 'muscles-bones'),
      (16000, 'organs-glands'),
      (18000, 'combined'),
    ]) {
      expect(stillwaterFrame(track.frameAt(pair.$1))['system'], pair.$2);
    }
    expect(stillwaterFrame(track.frameAt(20500))['region'], 'body-heart');
    final z = stillwaterFrame(track.frameAt(23000));
    expect(z['pose'], 'supine');
    expect(z['overlay'], isTrue);
    expect(z['selected'], 'chakra-crown');
    expect((z['centers'] as List).length, 7);
    expect(z.keys, isNot(contains('audio')));
    expect(
      stillwaterFrame(
        track.frameAt(23000),
        reducedMotion: true,
      )['reducedMotion'],
      isTrue,
    );
    expect(
      stillwaterFrame(track.frameAt(23000), reducedMotion: true)['centers'],
      everyElement(containsPair('elapsed_ms', 0)),
    );
    expect(stillwaterFrame(track.frameAt(23000)), z);
  });
  test('new cue commands fail closed on unknown or executable content', () {
    final base = {
      'schema': 1,
      'scene': 'energy-practice-v1',
      'duration_ms': 1000,
    };
    for (final cue in [
      {'at_ms': 0, 'action': 'field', 'field': 'file:/secret'},
      {'at_ms': 0, 'action': 'expansion', 'fraction': 2, 'duration_ms': 100},
      {'at_ms': 0, 'action': 'expansion', 'fraction': .2, 'duration_ms': 2000},
      {'at_ms': 0, 'action': 'bodyMap', 'system': 'untrusted'},
      {'at_ms': 0, 'action': 'region', 'region': 'body-unknown'},
      {
        'at_ms': 0,
        'action': 'labels',
        'enabled': true,
        'url': 'https://invalid',
      },
    ]) {
      expect(
        () => VisualCueTrack.decode(
          jsonEncode({
            ...base,
            'cues': [cue],
          }),
        ),
        throwsFormatException,
      );
    }
  });
}
