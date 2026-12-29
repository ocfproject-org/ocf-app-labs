// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'energy_bar_audio.dart';
import 'media.dart';
import 'paths_model.dart';
import 'portable_store_access.dart';
import 'stillwater_labs.dart';
import 'visual_guided_pacing.dart';
import 'visual_practice_centers.dart';
import 'visual_practice_labs.dart';
import 'visual_practice_modules.dart';

const guidedPreferenceMaxBytes = 128 * 1024;
const _format = 'ocf-guided-preferences';

/// Fixed logical IDs, not user-controlled file paths. The first file is the
/// current format; a legacy file counts as occupied and is never overwritten.
final class _Slot {
  const _Slot(this.files, this.limit, this.normalize);
  final List<String> files;
  final int limit;
  final Map<String, Object?> Function(Map<String, Object?>) normalize;
}

Map<String, Object?> _strictCanonical(
  Map<String, Object?> input,
  Map<String, Object?> canonical, {
  int? legacy,
}) {
  final expected = Map<String, Object?>.of(canonical);
  if (legacy != null && input['schema'] == legacy) {
    expected['schema'] = legacy;
    expected.remove('scene');
  }
  // Existing readers deliberately return defaults for malformed state. Do not
  // accidentally accept that fallback as a valid imported personalized state.
  if (jsonEncode(input) != jsonEncode(expected)) {
    throw const FormatException('Invalid guided preference record');
  }
  return canonical;
}

Map<String, Object?> _motion(Map<String, Object?> input) {
  if (input.length != 2 || input['schema'] != 1 || input['reduce'] is! bool) {
    throw const FormatException('Invalid visual motion preference');
  }
  return {'schema': 1, 'reduce': input['reduce']};
}

String _audioFile(VisualAudioScene scene) => switch (scene) {
  VisualAudioScene.energyBar => 'energy-bar',
  VisualAudioScene.stillwater => 'stillwater',
  VisualAudioScene.focusFlight => 'focus-flight',
  VisualAudioScene.conversionBox3D => 'conversion-box-3d',
  VisualAudioScene.paths => 'paths',
};

final _slots = <String, _Slot>{
  'energyBall': _Slot(
    ['visual-practice-labs-v1.json'],
    4096,
    (x) => _strictCanonical(
      x,
      VisualPracticePreferences.decode(jsonEncode(x)).toJson(),
    ),
  ),
  'conversionBox': _Slot(
    ['visual-box-labs-v1.json'],
    4096,
    (x) => _strictCanonical(x, BoxChoices.decode(jsonEncode(x)).toJson()),
  ),
  'rebal': _Slot(
    ['visual-rebal-labs-v2.json', 'visual-rebal-labs-v1.json'],
    4096,
    (x) => _strictCanonical(
      x,
      RebalChoices.decode(jsonEncode(x)).toJson(),
      legacy: 1,
    ),
  ),
  'centers': _Slot(
    ['visual-centers-labs-v2.json', 'visual-centers-labs-v1.json'],
    8192,
    (x) => _strictCanonical(
      x,
      CenterPreferences.decode(jsonEncode(x)).toJson(),
      legacy: 1,
    ),
  ),
  'stillwater': _Slot(
    ['stillwater-appearance-v1.json'],
    4096,
    (x) => StillwaterAppearance.decode(jsonEncode(x)).toJson(),
  ),
  'paths': _Slot(
    ['labs-paths-v1.json'],
    pathsMaxBytes,
    (x) => PathsMap.decode(jsonEncode(x)).toJson(),
  ),
  for (final scene in const ['box', 'trip'])
    'motion.$scene': _Slot(
      ['labs-light-box-$scene-motion-v1.json'],
      256,
      _motion,
    ),
  for (final scene in GuidedPracticeScene.values)
    'pacing.${scene.name}': _Slot(
      ['labs-paced-${scene.name}-v1.json'],
      256,
      (x) => _strictCanonical(
        x,
        jsonDecode(GuidedPracticePacing.decode(jsonEncode(x)).encode())
            as Map<String, Object?>,
      ),
    ),
  for (final scene in VisualAudioScene.values)
    'audio.${scene.name}': _Slot(
      [
        '${_audioFile(scene)}-audio-v2.json',
        '${_audioFile(scene)}-audio-v1.json',
      ],
      1024,
      (x) => EnergyBarAudioPreferences.decode(jsonEncode(x)).toJson(),
    ),
};

/// A bounded export of preference objects only. No raw designs, pictures,
/// recorded content, paths, library titles, user identifiers, or playback phase.
/// The existing dedicated Box design export remains the explicit picture path.
final class GuidedPreferenceBundle {
  GuidedPreferenceBundle._(this._encoded);
  final Map<String, String> _encoded;
  Set<String> get ids => Set.unmodifiable(_encoded.keys);

  static GuidedPreferenceBundle decode(String raw) {
    if (raw.isEmpty || utf8.encode(raw).length > guidedPreferenceMaxBytes) {
      throw const FormatException('Guided preference transfer bounds');
    }
    final x = jsonDecode(raw);
    if (x is! Map<String, Object?> ||
        x.length != 3 ||
        x['format'] != _format ||
        x['version'] is! int ||
        x['version'] != 1 ||
        x['preferences'] is! Map<String, Object?>) {
      throw const FormatException('Unsupported guided preference transfer');
    }
    final rows = x['preferences'] as Map<String, Object?>;
    if (rows.length > _slots.length)
      throw const FormatException('Too many guided preferences');
    final result = <String, String>{};
    for (final e in rows.entries) {
      final slot = _slots[e.key];
      final value = e.value;
      if (slot == null ||
          value is! Map<String, Object?> ||
          utf8.encode(jsonEncode(value)).length > slot.limit) {
        throw const FormatException('Unknown guided preference record');
      }
      result[e.key] = jsonEncode(slot.normalize(value));
    }
    return GuidedPreferenceBundle._(Map.unmodifiable(result));
  }

  String encode() => jsonEncode({
    'format': _format,
    'version': 1,
    'preferences': {
      for (final e in _encoded.entries) e.key: jsonDecode(e.value),
    },
  });
}

final class GuidedPreferenceTransfer {
  const GuidedPreferenceTransfer(this.library);
  final ManagedLibrary library;
  Directory get _root => library.root;

  Future<File?> _existing(_Slot slot) async {
    for (final name in slot.files) {
      final file = File('${_root.path}/$name');
      final type = await FileSystemEntity.type(file.path, followLinks: false);
      if (type == FileSystemEntityType.notFound) continue;
      if (type != FileSystemEntityType.file ||
          await file.length() > slot.limit) {
        throw const FormatException('Existing guided preference unavailable');
      }
      return file;
    }
    return null;
  }

  Future<String?> _read(_Slot slot) async {
    final file = await _existing(slot);
    if (file == null) return null;
    final value = jsonDecode(await file.readAsString());
    if (value is! Map<String, Object?>)
      throw const FormatException('Invalid existing guide preference');
    return jsonEncode(slot.normalize(value));
  }

  /// Explicit user's export action only; no cross-package discovery or access.
  Future<GuidedPreferenceBundle> snapshot() =>
      PortableStoreAccess.exclusive(_root, () async {
        final rows = <String, Object?>{};
        for (final e in _slots.entries) {
          final value = await _read(e.value);
          if (value != null) rows[e.key] = jsonDecode(value);
        }
        return GuidedPreferenceBundle.decode(
          jsonEncode({'format': _format, 'version': 1, 'preferences': rows}),
        );
      });
}
