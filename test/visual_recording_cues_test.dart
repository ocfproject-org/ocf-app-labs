// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:ocf_preview/visual_recording_cues.dart';

void main() {
  final a = 'a' * 64, b = 'b' * 64, c = 'c' * 64, d = 'd' * 64;
  Map<String, Object> fixture() => {
    'schema': 1, 'assetId': 'asset-$a', 'assetSha': b,
    'publicationManifestSha': c, 'sourceCueReceiptSha': d,
    'durationMs': 12000, 'cues': [
      {'scene':'energyBall','phase':'heart','startMs':2000,'endMs':4000},
      {'scene':'rebal','phase':'circulate','startMs':6500,'endMs':10000},
    ],
  };
  test('exact recording identity, explicit gaps and absolute native seek position', () {
    final map = VerifiedRecordingVisualCues.decodeReviewed(jsonEncode(fixture()));
    expect(map.matches(exactAssetId:'asset-$a', exactAssetSha:b, manifestSha:c, exactDurationMs:12000), true);
    expect(map.matches(exactAssetId:'asset-$a', exactAssetSha:a, manifestSha:c, exactDurationMs:12000), false);
    expect(map.at(0), isNull);
    expect(map.at(3000)!.scene, RecordingVisualScene.energyBall);
    expect(map.at(3000)!.progressAt(3000), .5);
    expect(map.at(5000), isNull);
    expect(map.at(8000)!.scene, RecordingVisualScene.rebal);
    expect(map.at(3000)!.scene, RecordingVisualScene.energyBall);
    expect(map.at(12000), isNull);
    expect(reviewedRecordingVisualCueRecords, isEmpty); // do not advertise unsupported recordings
  });
  test('reject unbound, out-of-range, unknown or overlapping positions', () {
    for (final bad in [
      {...fixture(), 'sourceCueReceiptSha': ''},
      {...fixture(), 'cues': [{'scene':'energyBall','phase':'heart','startMs':5000,'endMs':13000}]},
      {...fixture(), 'cues': [{'scene':'unknown','phase':'x','startMs':0,'endMs':1}]},
      {...fixture(), 'cues': [{'scene':'energyBar','phase':'x','startMs':0,'endMs':100},
        {'scene':'conversionBox','phase':'x','startMs':90,'endMs':200}]},
    ]) {
      expect(() => VerifiedRecordingVisualCues.decodeReviewed(jsonEncode(bad)), throwsFormatException);
    }
  });
}
