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
import 'portable_store_access.dart';
import 'timeline.dart';
import 'visual_practice_labs.dart';

/// Only managed content keys and bounded gains persist. No absolute paths,
/// script, URL, recording contents or identity is written to this document.
class EnergyBarAudioPreferences {
  const EnergyBarAudioPreferences({
    this.bedKey,
    this.narrationKey,
    this.bedGain = .65,
    this.narrationGain = 1,
  });
  final String? bedKey, narrationKey;
  final double bedGain, narrationGain;
  bool get hasAudio => bedKey != null || narrationKey != null;

  Map<String, Object?> toJson() => {
    'schema': 1,
    'bed': bedKey,
    'narration': narrationKey,
    'bedGain': bedGain,
    'narrationGain': narrationGain,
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
        }).isNotEmpty ||
        x.length != 5 ||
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

    return EnergyBarAudioPreferences(
      bedKey: key('bed'),
      narrationKey: key('narration'),
      bedGain: gain('bedGain'),
      narrationGain: gain('narrationGain'),
    );
  }
}

class EnergyBarAudioStore {
  EnergyBarAudioStore(this.root);
  final Directory root;
  File get _file => File('${root.path}/energy-bar-audio-v1.json');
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
  });
  final ManagedLibrary library;
  final NativeEngine engine;
  final Set<String> acceptedTakeKeys;
  final Future<bool> Function(
    EnergyBarAudioPreferences selection,
    double duration,
  )
  start;
  final VoidCallback changed;
  final Future<void> Function() resume;
  final Widget Function(ValueChanged<LocalAudio>) focusPicker;
}

({LocalAudio? bed, LocalAudio? narration}) resolveEnergyBarAudio(
  EnergyBarAudioPreferences settings,
  Iterable<LocalAudio> media,
  Set<String> acceptedTakeKeys,
) {
  final bed = media
      .where(
        (x) =>
            x.key == settings.bedKey &&
            isSignalBed(x, acceptedTakeKeys: acceptedTakeKeys),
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
}) {
  if (!duration.isFinite ||
      duration < 80 ||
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
    bedRepeat: true,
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
  });
  final EnergyBarAudioAccess access;
  final EnergyBarAudioPreferences initial;
  @override
  State<EnergyBarAudioSettings> createState() => _EnergyBarAudioSettingsState();
}

class _EnergyBarAudioSettingsState extends State<EnergyBarAudioSettings> {
  List<LocalAudio> _media = [];
  LocalAudio? _bed, _narration;
  late double _bedGain = widget.initial.bedGain,
      _narrationGain = widget.initial.narrationGain;
  bool _busy = true, _saving = false, _missing = false;
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final list = await widget.access.library.list();
      if (!mounted) return;
      setState(() {
        _media = list;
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
    (x) => isSignalBed(x, acceptedTakeKeys: widget.access.acceptedTakeKeys),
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
    setState(() => _include(audio));
    return _choice(audio, AudioSourceKind.file);
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    final settings = EnergyBarAudioPreferences(
      bedKey: _bed?.key,
      narrationKey: _narration?.key,
      bedGain: _bedGain,
      narrationGain: _narrationGain,
    );
    try {
      await EnergyBarAudioStore(widget.access.library.root).save(settings);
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
            'Lesson audio settings',
            'Audio de la lección',
            'Áudio da lição',
            'Son de la leçon',
          ),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            t(
              'Both sound sources are optional. Choose your own audio; no recording is included with this lesson. The bed repeats for the full visual timeline. Narration plays once.',
              'Las dos fuentes son opcionales. Elige tu propio audio; la lección no incluye grabaciones. La base se repite durante la lección y la narración suena una vez.',
              'As duas fontes são opcionais. Escolha seu áudio; a lição não inclui gravações. A base se repete durante toda a lição e a narração toca uma vez.',
              'Les deux sources sont facultatives. Choisissez vos fichiers ; aucun enregistrement n’est fourni. Le fond se répète pendant la leçon et la narration est jouée une fois.',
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
            onChanged: (x) => setState(() => _bed = x?.value),
          ),
          if (_bed != null)
            LevelSlider(
              label: copy.quickFocusBedVolume,
              value: _bedGain,
              onChanged: (v) => setState(() => _bedGain = v),
            ),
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
            onChanged: (x) => setState(() => _narration = x?.value),
          ),
          if (_narration != null)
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
          const SizedBox(height: 16),
          if (_narration != null)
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
