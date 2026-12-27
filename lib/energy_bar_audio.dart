// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import 'audio_source_chooser.dart';
import 'audio_source_roles.dart';
import 'engine.dart';
import 'l10n/strings.dart';
import 'level_slider.dart';
import 'media.dart';
import 'official_focus_beds.dart';
import 'portable_store_access.dart';
import 'timeline.dart';
import 'visual_practice_labs.dart';

enum VisualAudioScene {
  energyBar,
  stillwater,
  focusFlight,
  conversionBox3D,
  paths,
}

/// Only managed content keys and bounded gains persist. No absolute paths,
/// script, URL, recording contents or identity is written to this document.
class EnergyBarAudioPreferences {
  const EnergyBarAudioPreferences({
    this.bedKey,
    this.narrationKey,
    this.bedGain = .65,
    this.narrationGain = 1,
    this.durationSeconds = 300,
  });
  final String? bedKey, narrationKey;
  final double bedGain, narrationGain;
  final int durationSeconds;
  bool get hasAudio => bedKey != null || narrationKey != null;

  Map<String, Object?> toJson() => {
    'schema': 1,
    'bed': bedKey,
    'narration': narrationKey,
    'bedGain': bedGain,
    'narrationGain': narrationGain,
    'durationSeconds': durationSeconds,
  };
  static EnergyBarAudioPreferences decode(String raw) {
    if (raw.length > 1024)
      throw const FormatException('Audio preferences bounds');
    final x = jsonDecode(raw);
    if (x is! Map<String, dynamic> ||
        x.keys.toSet().difference({
          'schema',
          'bed',
          'narration',
          'bedGain',
          'narrationGain',
          'durationSeconds',
        }).isNotEmpty ||
        !x.keys.toSet().containsAll({
          'schema',
          'bed',
          'narration',
          'bedGain',
          'narrationGain',
        }) ||
        x['schema'] != 1)
      throw const FormatException('Audio preferences');
    String? key(String field) {
      final value = x[field];
      if (value == null) return null;
      if (value is! String ||
          !RegExp(r'^[a-f0-9]{64}\.(flac|mp3|wav)$').hasMatch(value))
        throw const FormatException('Invalid audio key');
      return value;
    }

    double gain(String field) {
      final value = x[field];
      if (value is! num || !value.isFinite || value < 0 || value > 1)
        throw const FormatException('Invalid audio gain');
      return value.toDouble();
    }

    final duration = x['durationSeconds'] ?? 300;
    if (duration is! int || duration < 60 || duration > 3600)
      throw const FormatException('Invalid visual audio duration');
    return EnergyBarAudioPreferences(
      durationSeconds: duration,
      bedKey: key('bed'),
      narrationKey: key('narration'),
      bedGain: gain('bedGain'),
      narrationGain: gain('narrationGain'),
    );
  }
}

class EnergyBarAudioStore {
  EnergyBarAudioStore(this.root, {this.scene = VisualAudioScene.energyBar});
  final VisualAudioScene scene;
  final Directory root;
  File get _file => File(
    '${root.path}/${switch (scene) {
      VisualAudioScene.energyBar => 'energy-bar',
      VisualAudioScene.stillwater => 'stillwater',
      VisualAudioScene.focusFlight => 'focus-flight',
      VisualAudioScene.conversionBox3D => 'conversion-box-3d',
      VisualAudioScene.paths => 'paths',
    }}-audio-v1.json',
  );
  Future<EnergyBarAudioPreferences> load() =>
      PortableStoreAccess.read(root, () async {
        if (await FileSystemEntity.type(_file.path, followLinks: false) !=
                FileSystemEntityType.file ||
            await _file.length() > 1024)
          return const EnergyBarAudioPreferences();
        try {
          return EnergyBarAudioPreferences.decode(await _file.readAsString());
        } catch (_) {
          return const EnergyBarAudioPreferences();
        }
      });
  Future<void> save(EnergyBarAudioPreferences value) =>
      PortableStoreAccess.write(root, () async {
        final validated = EnergyBarAudioPreferences.decode(
          jsonEncode(value.toJson()),
        );
        final type = await FileSystemEntity.type(
          _file.path,
          followLinks: false,
        );
        if (type != FileSystemEntityType.file &&
            type != FileSystemEntityType.notFound)
          throw const FileSystemException('Invalid audio preferences target');
        final temp = await root.createTemp('.energy-bar-audio-');
        try {
          final output = await File('${temp.path}/selection')
              .writeAsString(jsonEncode(validated.toJson()), flush: true);
          await output.rename(_file.path);
        } finally {
          await temp.delete(recursive: true);
        }
      });
}

/// Existing app-owned engine and media library, not a second device or mixer.
class EnergyBarAudioAccess {
  const EnergyBarAudioAccess({
    required this.library,
    required this.engine,
    required this.acceptedTakeKeys,
    required this.start,
    required this.changed,
    required this.resume,
    required this.focusPicker,
    required this.masterVolume,
    required this.setMasterVolume,
  });
  final ManagedLibrary library;
  final NativeEngine engine;
  final Set<String> acceptedTakeKeys;
  final Future<bool> Function(
    EnergyBarAudioPreferences selection,
    double duration,
    VisualAudioScene scene,
  )
  start;
  final VoidCallback changed;
  final Future<void> Function() resume;
  final Widget Function(ValueChanged<LocalAudio>) focusPicker;
  final double Function() masterVolume;
  final ValueChanged<double> setMasterVolume;

  Future<({LocalAudio? bed, LocalAudio? narration})> resolve(
    EnergyBarAudioPreferences selection,
  ) async => resolveEnergyBarAudio(
    selection,
    await library.list(),
    acceptedTakeKeys,
    officialBedKeys: (await visualOfficialBeds()).map((bed) => bed.key).toSet(),
  );
}

/// Only the bundled, pinned Focus manifest can admit an existing ambience-role
/// copy. The official preset picker intentionally accepts that legacy role.
/// Regular ambience recordings and scripted takes remain ineligible.
bool isVisualFocusBed(
  LocalAudio audio,
  Set<String> acceptedTakeKeys,
  Set<String> officialBedKeys,
) =>
    isSignalBed(audio, acceptedTakeKeys: acceptedTakeKeys) ||
    (officialBedKeys.contains(audio.key) &&
        isGenericBed(audio, acceptedTakeKeys: acceptedTakeKeys));

/// File imports can return an existing content-addressed Library row with its
/// original role. Do not silently save a choice that the playback resolver
/// would subsequently reject, or rewrite the user's existing media role.
bool isVisualAudioChoice(
  LocalAudio audio,
  MediaRole requested,
  Set<String> acceptedTakeKeys,
  Set<String> officialBedKeys,
) => switch (requested) {
  MediaRole.signalBed => isVisualFocusBed(
    audio,
    acceptedTakeKeys,
    officialBedKeys,
  ),
  MediaRole.narration => isOrdinaryNarration(
    audio,
    acceptedTakeKeys: acceptedTakeKeys,
  ),
  _ => false,
};

Future<List<OfficialFocusBed>> visualOfficialBeds() async {
  try {
    return await loadQuickPlayFocusBeds();
  } catch (_) {
    // A missing bundled manifest must not break ordinary local sound beds.
    return const [];
  }
}

/// Resolve again immediately before opening the engine. A source removed or
/// truncated after a selection was saved cannot produce a misleading run.
Future<({LocalAudio? bed, LocalAudio? narration})>
resolveVisualAudioForPlayback(
  EnergyBarAudioPreferences settings,
  ManagedLibrary library,
  Iterable<LocalAudio> media,
  Set<String> acceptedTakeKeys,
  List<OfficialFocusBed> officialBeds,
) async {
  final resolved = resolveEnergyBarAudio(
    settings,
    media,
    acceptedTakeKeys,
    officialBedKeys: officialBeds.map((bed) => bed.key).toSet(),
  );
  final pinned = officialBeds
      .where((bed) => bed.key == resolved.bed?.key)
      .firstOrNull;
  if (pinned != null) {
    final bed = resolved.bed!;
    if ((bed.role == MediaRole.ambience && !library.isStandalone(bed)) ||
        await File(library.pathOf(bed)).length() != pinned.bytes ||
        (bed.seconds - pinned.seconds).abs() > .005) {
      throw const FormatException(
        'Selected Focus bed is unavailable or changed.',
      );
    }
    // Ambience-role compatibility is permitted only for the actual verified
    // pinned bytes, never a generic file with coincidentally matching title.
    if (bed.role == MediaRole.ambience &&
        await findInstalledOfficialFocusBed(library, pinned) == null) {
      throw const FormatException('Selected Focus bed is unavailable.');
    }
  }
  for (final source in [resolved.bed, resolved.narration]) {
    if (source == null) continue;
    final path = library.pathOf(source);
    if (await FileSystemEntity.type(path, followLinks: false) !=
            FileSystemEntityType.file ||
        await File(path).length() == 0 ||
        !source.seconds.isFinite ||
        source.seconds <= 0) {
      throw const FormatException('Selected lesson audio is unavailable.');
    }
  }
  return resolved;
}

/// Global output remains the same as ordinary OCF playback. Expose it without
/// leaving the scene or changing the separately saved source gains.
class VisualAudioVolumeButton extends StatelessWidget {
  const VisualAudioVolumeButton({super.key, required this.access});
  final EnergyBarAudioAccess access;

  @override
  Widget build(BuildContext context) {
    final copy = ocfStrings(context);
    return OutlinedButton.icon(
      key: const Key('visual-audio-volume'),
      icon: const Icon(Icons.volume_up_outlined),
      label: Text(copy.playerVolume),
      onPressed: () async {
        var volume = access.masterVolume();
        await showDialog<void>(
          context: context,
          builder: (dialog) => StatefulBuilder(
            builder: (context, setState) => AlertDialog(
              title: Text(copy.playerVolume),
              content: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(copy.playerLevel(levelDisplay(volume))),
                  LevelSlider(
                    label: copy.playerVolume,
                    value: volume,
                    onChanged: (value) {
                      access.setMasterVolume(value);
                      setState(() => volume = value);
                    },
                  ),
                  Text(copy.playerVolumeHelp),
                ],
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.of(dialog).pop(),
                  child: Text(
                    MaterialLocalizations.of(dialog).closeButtonLabel,
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

({LocalAudio? bed, LocalAudio? narration}) resolveEnergyBarAudio(
  EnergyBarAudioPreferences settings,
  Iterable<LocalAudio> media,
  Set<String> acceptedTakeKeys, {
  Set<String> officialBedKeys = const {},
}) {
  final bed = media
      .where(
        (x) =>
            x.key == settings.bedKey &&
            isVisualFocusBed(x, acceptedTakeKeys, officialBedKeys),
      )
      .firstOrNull;
  final narration = media
      .where(
        (x) =>
            x.key == settings.narrationKey &&
            isOrdinaryNarration(x, acceptedTakeKeys: acceptedTakeKeys),
      )
      .firstOrNull;
  if ((settings.bedKey != null && bed == null) ||
      (settings.narrationKey != null && narration == null))
    throw const FormatException(
      'Selected lesson audio is missing or no longer has the correct role.',
    );
  return (bed: bed, narration: narration);
}

/// An absolute timeline, not a track clock. Short beds repeat and narration
/// ends naturally without ending/resetting the full lesson.
NativeTimelineBlock energyBarAudioBlock({
  required EnergyBarAudioPreferences settings,
  required double duration,
  String? bedPath,
  String? narrationPath,
  VisualAudioScene scene = VisualAudioScene.energyBar,
}) {
  if (!duration.isFinite ||
      duration < (scene == VisualAudioScene.energyBar ? 80 : 26) ||
      duration > 3600 ||
      (settings.bedKey == null) != (bedPath == null) ||
      (settings.narrationKey == null) != (narrationPath == null))
    throw const FormatException('Invalid lesson audio plan');
  return (
    bed: bedPath,
    frames: (duration * timelineRate).round(),
    voices: [
      if (narrationPath != null)
        (path: narrationPath, startFrame: 0, gain: settings.narrationGain),
    ],
    bedRepeat: bedPath != null,
    bedGain: settings.bedGain,
    bedOffset: 0,
    bedWindowStart: 0,
    bedOriginalFrames: 0,
  );
}

class EnergyBarAudioSettings extends StatefulWidget {
  const EnergyBarAudioSettings({
    super.key,
    required this.access,
    required this.initial,
    this.scene = VisualAudioScene.energyBar,
  });
  final VisualAudioScene scene;
  final EnergyBarAudioAccess access;
  final EnergyBarAudioPreferences initial;
  @override
  State<EnergyBarAudioSettings> createState() => _EnergyBarAudioSettingsState();
}

class _EnergyBarAudioSettingsState extends State<EnergyBarAudioSettings> {
  List<LocalAudio> _media = [];
  Set<String> _officialBedKeys = {};
  late double _masterVolume = widget.access.masterVolume();
  LocalAudio? _bed, _narration;
  late double _bedGain = widget.initial.bedGain,
      _narrationGain = widget.initial.narrationGain;
  late int _duration = widget.initial.durationSeconds;
  bool _busy = true, _saving = false, _missing = false, _roleConflict = false;
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final list = await widget.access.library.list();
      final official = await visualOfficialBeds();
      if (!mounted) return;
      setState(() {
        _media = list;
        _officialBedKeys = official.map((bed) => bed.key).toSet();
        _bed = _beds.where((x) => x.key == widget.initial.bedKey).firstOrNull;
        _narration = _narrations
            .where((x) => x.key == widget.initial.narrationKey)
            .firstOrNull;
        _missing =
            (widget.initial.bedKey != null && _bed == null) ||
            (widget.initial.narrationKey != null && _narration == null);
        _busy = false;
      });
    } catch (_) {
      if (mounted)
        setState(() {
          _busy = false;
          _missing = true;
        });
    }
  }

  Iterable<LocalAudio> get _beds => _media.where(
    (x) =>
        isVisualFocusBed(x, widget.access.acceptedTakeKeys, _officialBedKeys) &&
        (x.role != MediaRole.ambience || widget.access.library.isStandalone(x)),
  );
  Iterable<LocalAudio> get _narrations => _media.where(
    (x) => isOrdinaryNarration(
      x,
      acceptedTakeKeys: widget.access.acceptedTakeKeys,
    ),
  );
  AudioSourceChoice<LocalAudio> _choice(
    LocalAudio audio, [
    AudioSourceKind kind = AudioSourceKind.library,
  ]) => AudioSourceChoice(audio, audio.title, kind);
  void _include(LocalAudio audio) {
    if (!_media.any((x) => x.key == audio.key)) _media = [..._media, audio];
  }

  Future<AudioSourceChoice<LocalAudio>?> _file(MediaRole role) async {
    final audio = await widget.access.library.pickAndImport(role);
    if (!mounted || audio == null) return null;
    if (!isVisualAudioChoice(
          audio,
          role,
          widget.access.acceptedTakeKeys,
          _officialBedKeys,
        ) ||
        (audio.role == MediaRole.ambience &&
            !widget.access.library.isStandalone(audio))) {
      setState(() => _roleConflict = true);
      return null;
    }
    setState(() {
      _roleConflict = false;
      _include(audio);
    });
    return _choice(audio, AudioSourceKind.file);
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    final settings = EnergyBarAudioPreferences(
      bedKey: _bed?.key,
      narrationKey: _narration?.key,
      bedGain: _bedGain,
      narrationGain: _narrationGain,
      durationSeconds: _duration,
    );
    try {
      await EnergyBarAudioStore(
        widget.access.library.root,
        scene: widget.scene,
      ).save(settings);
      if (mounted) Navigator.of(context).pop(settings);
    } catch (_) {
      if (mounted) setState(() => _missing = true);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final base = VisualPracticeCopy.of(context);
    String t(String en, String es, String pt, String fr) =>
        base.t(en, es, pt, fr);
    final copy = ocfStrings(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(
          t(
            widget.scene == VisualAudioScene.energyBar
                ? 'Lesson audio settings'
                : 'Visual practice audio settings',
            widget.scene == VisualAudioScene.energyBar
                ? 'Audio de la lección'
                : 'Audio para la práctica visual',
            widget.scene == VisualAudioScene.energyBar
                ? 'Áudio da lição'
                : 'Áudio para a prática visual',
            widget.scene == VisualAudioScene.energyBar
                ? 'Son de la leçon'
                : 'Son de la pratique visuelle',
          ),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            t(
              'Both sound sources are optional. Choose your own audio; no recording is included. The bed repeats for the full audio timeline. Narration plays once.',
              'Las dos fuentes son opcionales. Elige tu propio audio; no se incluyen grabaciones. La base se repite durante todo el audio y la narración suena una vez.',
              'As duas fontes são opcionais. Escolha seu áudio; não há gravações inclusas. A base se repete durante todo o áudio e a narração toca uma vez.',
              'Les deux sources sont facultatives. Choisissez vos fichiers ; aucun enregistrement n’est fourni. Le fond se répète pendant tout le son et la narration est jouée une fois.',
            ),
          ),
          Text(copy.playerLevel(levelDisplay(_masterVolume))),
          LevelSlider(
            label: copy.playerVolume,
            value: _masterVolume,
            onChanged: (value) {
              widget.access.setMasterVolume(value);
              setState(() => _masterVolume = value);
            },
          ),
          Text(copy.playerVolumeHelp),
          if (_masterVolume == 0 ||
              (_bed != null || _narration != null) &&
                  (_bed == null || _bedGain == 0) &&
                  (_narration == null || _narrationGain == 0))
            Text(
              t(
                'Audio is muted by the output or selected source levels.',
                'El audio está silenciado por el volumen de salida o de las fuentes seleccionadas.',
                'O áudio está silenciado pelo volume de saída ou das fontes selecionadas.',
                'Le son est coupé par le volume de sortie ou des sources sélectionnées.',
              ),
            ),
          if (_busy) const LinearProgressIndicator(),
          if (_missing)
            Text(
              t(
                'A saved audio source is unavailable or settings could not be saved. Select again.',
                'Una fuente guardada no está disponible o no se pudo guardar. Elige de nuevo.',
                'Uma fonte salva não está disponível ou não foi possível salvar. Selecione novamente.',
                'Une source enregistrée est indisponible ou les réglages n’ont pas été enregistrés. Sélectionnez à nouveau.',
              ),
            ),
          if (_roleConflict)
            Text(
              t(
                'This file already exists in Library with a different audio role. Choose an eligible sound bed or narration. Your existing file was not changed.',
                'Este archivo ya existe en la biblioteca con otra función de audio. Elige una base o narración compatible. No se cambió el archivo existente.',
                'Este arquivo já existe na Biblioteca com outra função de áudio. Escolha uma base ou narração compatível. O arquivo existente não foi alterado.',
                'Ce fichier existe déjà dans la bibliothèque avec un autre rôle audio. Choisissez un fond sonore ou une narration compatible. Le fichier existant n’a pas été modifié.',
              ),
            ),
          AudioSourceChooser<LocalAudio>(
            key: const Key('energy-bar-bed-source'),
            label: t(
              'Focus sound bed',
              'Base sonora Focus',
              'Base sonora Focus',
              'Fond sonore Focus',
            ),
            selection: _bed == null ? null : _choice(_bed!),
            libraryChoices: _beds.map(_choice).toList(),
            allowNone: true,
            enabled: !_busy && !_saving,
            presetPicker: (choose) => widget.access.focusPicker((audio) {
              setState(() => _include(audio));
              choose(_choice(audio, AudioSourceKind.preset));
            }),
            chooseFile: () => _file(MediaRole.signalBed),
            onChanged: (x) => setState(() {
              _bed = x?.value;
              _roleConflict = false;
            }),
          ),
          if (_bed != null) ...[
            Text('${copy.quickFocusBedVolume}: ${levelDisplay(_bedGain)}'),
            LevelSlider(
              label: copy.quickFocusBedVolume,
              value: _bedGain,
              onChanged: (v) => setState(() => _bedGain = v),
            ),
          ],
          AudioSourceChooser<LocalAudio>(
            key: const Key('energy-bar-narration-source'),
            label: t(
              'Optional narration',
              'Narración opcional',
              'Narração opcional',
              'Narration facultative',
            ),
            selection: _narration == null ? null : _choice(_narration!),
            libraryChoices: _narrations.map(_choice).toList(),
            allowNone: true,
            enabled: !_busy && !_saving,
            chooseFile: () => _file(MediaRole.narration),
            onChanged: (x) => setState(() {
              _narration = x?.value;
              _roleConflict = false;
            }),
          ),
          if (_narration != null) ...[
            Text(
              '${t('Narration volume', 'Volumen de narración', 'Volume da narração', 'Volume de narration')}: ${levelDisplay(_narrationGain)}',
            ),
            LevelSlider(
              label: t(
                'Narration volume',
                'Volumen de narración',
                'Volume da narração',
                'Volume de narration',
              ),
              value: _narrationGain,
              onChanged: (v) => setState(() => _narrationGain = v),
            ),
          ],
          if (widget.scene != VisualAudioScene.energyBar) ...[
            Text(
              t(
                'Audio duration (minutes)',
                'Duración del audio (minutos)',
                'Duração do áudio (minutos)',
                'Durée du son (minutes)',
              ),
            ),
            Slider(
              key: const Key('stillwater-audio-duration'),
              value: _duration / 60,
              min: 1,
              max: 60,
              divisions: 59,
              label: '${(_duration / 60).round()} min',
              onChanged: (value) =>
                  setState(() => _duration = value.round() * 60),
            ),
            Text('${(_duration / 60).round()} min'),
            if (_narration != null)
              Text(
                t(
                  'Longer narration extends the selected duration.',
                  'Una narración más larga amplía la duración seleccionada.',
                  'Narração mais longa estende a duração selecionada.',
                  'Une narration plus longue allonge la durée choisie.',
                ),
              ),
          ],
          const SizedBox(height: 16),
          if (widget.scene == VisualAudioScene.energyBar && _narration != null)
            Text(
              t(
                'Longer narration extends the lesson and scales visual cue timing proportionally; this is not automatic speech alignment.',
                'Una narración más larga amplía la lección y escala los pasos de forma proporcional; no es alineación automática.',
                'Narração mais longa estende a lição e escala as etapas proporcionalmente; não há alinhamento automático.',
                'Une narration plus longue allonge la leçon et adapte proportionnellement les étapes ; il ne s’agit pas d’un alignement automatique.',
              ),
            ),
          FilledButton(
            key: const Key('energy-bar-save-audio'),
            onPressed: _busy || _saving ? null : _save,
            child: Text(
              t(
                'Save audio choices',
                'Guardar audio',
                'Salvar áudio',
                'Enregistrer le son',
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// The authored 80 seconds stays the minimum even if narration ends early.
double energyBarDuration(LocalAudio? narration) =>
    math.max(80.0, narration?.seconds ?? 0);

/// An independent visual-practice session uses its chosen length or longer narration.
double stillwaterAudioDuration(
  EnergyBarAudioPreferences settings,
  LocalAudio? narration,
) => math.max(settings.durationSeconds.toDouble(), narration?.seconds ?? 0);
