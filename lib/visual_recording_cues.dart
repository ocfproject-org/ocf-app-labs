// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';

/// Distinguish heart-centered sphere from crown/outside-body REBAL.
enum RecordingVisualScene { conversionBox, energyBall, rebal, energyBar, livingBodyMap, chakras }

/// An exact, independently authored/verified phase of one recording.
/// Gaps are deliberately unsupported (no visual is inferred or extrapolated).
class RecordingVisualCue {
  const RecordingVisualCue(this.scene, this.phase, this.startMs, this.endMs);
  final RecordingVisualScene scene;
  final String phase;
  final int startMs, endMs;

  double progressAt(int positionMs) =>
      ((positionMs - startMs) / (endMs - startMs)).clamp(0, 1).toDouble();
}

class VerifiedRecordingVisualCues {
  VerifiedRecordingVisualCues._({
    required this.assetId,
    required this.assetSha,
    required this.publicationManifestSha,
    required this.sourceCueReceiptSha,
    required this.durationMs,
    required this.cues,
  });

  final String assetId, assetSha, publicationManifestSha, sourceCueReceiptSha;
  final int durationMs;
  final List<RecordingVisualCue> cues;
  static final _digest = RegExp(r'^[a-f0-9]{64}$');
  static final _phase = RegExp(r'^[a-z0-9-]{1,48}$');

  /// Only a bounded exact source-controlled record is accepted. A receipt
  /// digest identifies the reviewed cue source; callers must admit that
  /// receipt before adding a bundled record. Never accept user/web guesses.
  factory VerifiedRecordingVisualCues.decodeReviewed(String raw) {
    if (raw.length > 64 * 1024) throw const FormatException('Cue manifest limit');
    final v = jsonDecode(raw);
    if (v is! Map<String, dynamic> || v.keys.toSet().difference({
      'schema', 'assetId', 'assetSha', 'publicationManifestSha',
      'sourceCueReceiptSha', 'durationMs', 'cues',
    }).isNotEmpty || v.length != 7 || v['schema'] != 1) {
      throw const FormatException('Cue manifest shape');
    }
    final id = v['assetId'], hash = v['assetSha'], publication = v['publicationManifestSha'],
        source = v['sourceCueReceiptSha'], duration = v['durationMs'], rows = v['cues'];
    if (id is! String || !id.startsWith('asset-') || !_digest.hasMatch(id.substring(6)) ||
        hash is! String || !_digest.hasMatch(hash) || publication is! String ||
        !_digest.hasMatch(publication) || source is! String || !_digest.hasMatch(source) ||
        duration is! int || duration <= 0 || duration > 24 * 60 * 60 * 1000 ||
        rows is! List || rows.isEmpty || rows.length > 512) {
      throw const FormatException('Cue manifest identity');
    }
    final cues = <RecordingVisualCue>[];
    var prior = 0;
    for (final row in rows) {
      if (row is! Map<String, dynamic> || row.length != 4 ||
          row.keys.toSet().difference({'scene', 'phase', 'startMs', 'endMs'}).isNotEmpty) {
        throw const FormatException('Visual phase shape');
      }
      final scene = row['scene'], phase = row['phase'], start = row['startMs'], end = row['endMs'];
      if (scene is! String || phase is! String || !_phase.hasMatch(phase) ||
          start is! int || end is! int || start < prior || end <= start || end > duration) {
        throw const FormatException('Visual phase bounds');
      }
      final type = RecordingVisualScene.values.where((s) => s.name == scene).firstOrNull;
      if (type == null) throw const FormatException('Unknown visual scene');
      cues.add(RecordingVisualCue(type, phase, start, end));
      prior = end;
    }
    return VerifiedRecordingVisualCues._(assetId: id, assetSha: hash,
      publicationManifestSha: publication, sourceCueReceiptSha: source,
      durationMs: duration, cues: List.unmodifiable(cues));
  }

  /// The *selected encoding's* verified bytes and manifest must match. A
  /// logical title/voice/duration or MP3/FLAC sibling is not interchangeable.
  bool matches({required String exactAssetId, required String exactAssetSha,
      required String manifestSha, required int exactDurationMs}) =>
      assetId == exactAssetId && assetSha == exactAssetSha &&
      publicationManifestSha == manifestSha && durationMs == exactDurationMs;

  /// Playback can seek forward or backward; position is always native
  /// recording time, never a standalone visual-cycle counter.
  RecordingVisualCue? at(int positionMs) {
    if (positionMs < 0 || positionMs >= durationMs) return null;
    for (final cue in cues) {
      if (positionMs < cue.startMs) return null;
      if (positionMs < cue.endMs) return cue;
    }
    return null;
  }
}

/// Held until exact, authorized recording cue receipts and scene adapters
/// are reviewed. The current catalog supplies no such timestamp maps.
/// Do not infer from the 80/26-second original interactive examples.
const List<String> reviewedRecordingVisualCueRecords = [];
