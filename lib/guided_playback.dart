// SPDX-License-Identifier: Apache-2.0
import 'dart:async';
import 'dart:io';
import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import 'guided_visual_slots.dart';
import 'guided_native_practice.dart';
import 'stillwater_labs.dart' show stillwaterLabsBuild, energyBallPhaseLabel;
import 'energy_ball_cycle.dart';
import 'paths_copy.dart';
import 'paths_model.dart';
import 'paths_surface.dart';
import 'timeline.dart';
import 'visual_guided_pacing.dart';
import 'visual_practice_labs.dart';
import 'visual_practice_modules.dart';
import 'visual_recording_cues.dart';

class GuidedBlockCue {
  const GuidedBlockCue(this.slot, this.startFrame, this.endFrame, {this.recordingPhase});
  final String? recordingPhase;
  final String slot;
  final int startFrame, endFrame;
  double fractionAt(double seconds) => ((seconds * timelineRate - startFrame) /
      (endFrame - startFrame)).clamp(0.0, 1.0);
  /// Narration explicitly starts circulation in the circulate cue. Before
  /// that, the shape expands without an invented spinning cue. Withdrawal
  /// freezes the illustration's turn while its extent draws inward.
  double recordingMotionAt(double seconds) => switch (recordingPhase) {
    'circulate' => seconds,
    'optional-withdraw' => startFrame / timelineRate,
    _ => 0.0,
  };
  // Convert the individually reviewed phase to the reusable visual sample;
  // never stretch the full exercise across a narration phase.
  int ballPosition(double seconds) {
    final p = fractionAt(seconds);
    return switch (recordingPhase) {
      'heart' => 0,
      'expand' => (EnergyBallCycle.expandStartMs + p * .78 *
          (EnergyBallCycle.retainStartMs - EnergyBallCycle.expandStartMs)).round(),
      'surround' => (EnergyBallCycle.expandStartMs + .78 *
          (EnergyBallCycle.retainStartMs - EnergyBallCycle.expandStartMs)).round(),
      'breath-expand' => (EnergyBallCycle.expandStartMs + (.78 + .22 * p) *
          (EnergyBallCycle.retainStartMs - EnergyBallCycle.expandStartMs)).round(),
      'optional-expand' => (EnergyBallCycle.expandStartMs + p *
          (EnergyBallCycle.retainStartMs - EnergyBallCycle.expandStartMs)).round(),
      'circulate' => EnergyBallCycle.retainStartMs,
      'optional-withdraw' => (EnergyBallCycle.withdrawStartMs + p *
          (EnergyBallCycle.withdrawnStartMs - EnergyBallCycle.withdrawStartMs)).round(),
      _ => 0,
    };
  }
}

/// Derived only from the exact resolved native timeline plan. Unmarked blocks
/// are actual gaps, not inferred from title, audio or neighboring cues.
class GuidedPlaybackPlan {
  const GuidedPlaybackPlan._(this.cues, this.totalFrames, {this.recording, this.unmapped = false});
  final bool unmapped;
  bool get trackClock => recording != null || unmapped;
  static GuidedPlaybackPlan withoutVerifiedCues(double durationSeconds) =>
      GuidedPlaybackPlan._(const [], durationSeconds.isFinite && durationSeconds > 0
        ? (durationSeconds.clamp(0.0, 86400.0) * timelineRate).round() : 0,
        unmapped: true);
  final VerifiedRecordingVisualCues? recording;
  static GuidedPlaybackPlan fromRecording(VerifiedRecordingVisualCues record) {
    final cues = <GuidedBlockCue>[
      for (final c in record.cues)
        if (c.scene == RecordingVisualScene.energyBall || c.scene == RecordingVisualScene.conversionBox)
          GuidedBlockCue(c.scene == RecordingVisualScene.energyBall ? 'part.energy-ball' : 'part.preparation',
            c.startMs * timelineRate ~/ 1000, c.endMs * timelineRate ~/ 1000,
            recordingPhase: c.phase),
    ];
    return GuidedPlaybackPlan._(List.unmodifiable(cues), record.durationMs * timelineRate ~/ 1000, recording: record);
  }
  final List<GuidedBlockCue> cues;
  final int totalFrames;

  static GuidedPlaybackPlan? fromTimeline(
    SessionTimeline timeline,
    List<int> durations,
    int stopFrames,
  ) {
    if (timeline.blocks.length != durations.length ||
        durations.isEmpty ||
        durations.any((d) => d <= 0)) return null;
    final total = durations.fold<int>(0, (a, b) => a + b);
    final stop = stopFrames == 0 ? total : stopFrames.clamp(0, total).toInt();
    var start = 0;
    final cues = <GuidedBlockCue>[];
    for (final (index, block) in timeline.blocks.indexed) {
      if (start >= stop) break;
      final end = start + durations[index];
      final level = block.focusLevel ?? guidedFocusLevel(block);
      final slot = guidedPreparationSlot(block)?.slot ??
          (level == null ? null : 'focus.$level');
      if (slot != null && pathsSlots.contains(slot)) {
        final clipped = end.clamp(0, stop).toInt();
        if (cues.isNotEmpty && cues.last.slot == slot && cues.last.endFrame == start) {
          final prior = cues.removeLast();
          cues.add(GuidedBlockCue(slot, prior.startFrame, clipped));
        } else {
          cues.add(GuidedBlockCue(slot, start, clipped));
        }
      }
      start = end;
    }
    return cues.isEmpty ? null : GuidedPlaybackPlan._(List.unmodifiable(cues), stop);
  }

  GuidedBlockCue? nextAfter(double seconds) {
    if (!seconds.isFinite) return null;
    final frame = (seconds * timelineRate).floor();
    return cues.where((cue) => cue.startFrame > frame).firstOrNull;
  }

  GuidedBlockCue? at(double seconds) {
    if (!seconds.isFinite || seconds < 0) return null;
    final frame = (seconds * timelineRate).floor();
    for (final cue in cues) {
      if (frame < cue.startFrame) return null;
      if (frame < cue.endFrame) return cue;
    }
    return null;
  }
}

typedef GuidedTransport = ({double seconds, bool active, bool playing});
enum GuidedSceneChoice { automatic, stars, nebula, lightTunnel }
String guidedSceneLabel(BuildContext c, GuidedSceneChoice choice) => switch (choice) {
  GuidedSceneChoice.automatic => pacingCopy(c, 'Auto', 'Auto', 'Auto', 'Auto', '自动'),
  GuidedSceneChoice.stars => pacingCopy(c, 'Star field', 'Campo estelar', 'Campo estelar', 'Champ étoilé', '星空'),
  GuidedSceneChoice.nebula => pacingCopy(c, 'Nebula', 'Nebulosa', 'Nebulosa', 'Nébuleuse', '星云'),
  GuidedSceneChoice.lightTunnel => pacingCopy(c, 'Light tunnel', 'Túnel de luz', 'Túnel de luz', 'Tunnel de lumière', '光之隧道'),
};

/// Calm, lightweight procedural ambient scenes; not recording cue maps.
/// The existing transport drives the clock only, so pause/seek never starts audio.
class GuidedCosmicSurface extends StatelessWidget {
  const GuidedCosmicSurface({super.key, required this.scene, required this.seconds, required this.reduced});
  final GuidedSceneChoice scene;
  final double seconds;
  final bool reduced;
  @override
  Widget build(BuildContext context) => CustomPaint(
    painter: _CosmicPainter(scene, reduced || !seconds.isFinite ? 0 : seconds),
    child: const SizedBox.expand(),
  );
}
class _CosmicPainter extends CustomPainter {
  const _CosmicPainter(this.scene, this.time);
  final GuidedSceneChoice scene;
  final double time;
  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final center = size.center(Offset.zero);
    final short = size.shortestSide;
    canvas.drawRect(rect, Paint()..color = const Color(0xff070b20));
    if (scene == GuidedSceneChoice.nebula) {
      for (var i = 0; i < 5; i++) {
        final phase = i * 1.7 + time / 35;
        final at = Alignment(.55 * math.sin(phase), .55 * math.cos(phase * .72));
        final hue = [const Color(0xff57379a), const Color(0xff134b85), const Color(0xff68296e)][i % 3];
        canvas.drawRect(rect, Paint()..shader = RadialGradient(center: at, radius: .72,
          colors: [hue.withValues(alpha: .35), hue.withValues(alpha: 0)]).createShader(rect));
      }
    }
    if (scene == GuidedSceneChoice.lightTunnel) {
      for (var i = 0; i < 14; i++) {
        final t = ((i / 14 + time / 45) % 1);
        final radius = short * (.03 + t * .65);
        canvas.drawOval(Rect.fromCenter(center: center, width: radius * 2, height: radius * 2.7),
          Paint()..style = PaintingStyle.stroke..strokeWidth = .7 + t * 2
            ..color = Color.lerp(const Color(0xff19377d), const Color(0xff8a57d0), t)!.withValues(alpha: .45 * (1 - t)));
      }
    }
    for (var i = 0; i < 100; i++) {
      final x = (((i * 0.6180339887) + time / (600 + i * 17)) % 1) * size.width;
      final y = ((i * 0.7548776662) % 1) * size.height;
      final brightness = .25 + .55 * (1 + math.sin(i * 2.31 + time / 8)) / 2;
      canvas.drawCircle(Offset(x, y), .65 + (i % 4) * .32,
        Paint()..color = const Color(0xffd9e8ff).withValues(alpha: brightness));
    }
  }
  @override
  bool shouldRepaint(_CosmicPainter old) => old.scene != scene || old.time != time;
}

String guidedPlaybackTitle(BuildContext context) => pacingCopy(
  context, 'Guided Visualization', 'Visualización guiada',
  'Visualização guiada', 'Visualisation guidée', '引导可视化',
);

/// Read-only visual presentation of the current native transport. This route
/// never opens an audio file, spawns an engine, seeks, or changes a bed.
class GuidedPlaybackPage extends StatefulWidget {
  const GuidedPlaybackPage({
    super.key, required this.root, required this.plan,
    required this.readTransport, this.onToggle, this.forceLightweight = false,
    this.testNativeOverride = false, this.initialChoice = GuidedSceneChoice.automatic, this.onChoice,
  });
  final Directory root;
  final GuidedPlaybackPlan plan;
  final GuidedTransport Function() readTransport;
  final VoidCallback? onToggle;
  final bool forceLightweight;
  final GuidedSceneChoice initialChoice;
  final ValueChanged<GuidedSceneChoice>? onChoice;
  @visibleForTesting
  final bool testNativeOverride;
  @override
  State<GuidedPlaybackPage> createState() => _GuidedPlaybackPageState();
}

class _GuidedPlaybackPageState extends State<GuidedPlaybackPage> with WidgetsBindingObserver {
  Timer? _poll;
  PathsMap? _paths;
  VisualPracticePreferences _ball = const VisualPracticePreferences();
  BoxChoices _box = const BoxChoices();
  RebalChoices _rebal = const RebalChoices();
  GuidedTransport _transport = (seconds: 0, active: false, playing: false);
  bool _full = false, _visible = true, _preferLightweight = false, _preferRebal = false;
  late GuidedSceneChoice _choice = widget.initialChoice;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _read();
    unawaited(_load());
    _poll = Timer.periodic(const Duration(milliseconds: 150), (_) => _read());
  }

  Future<void> _load() async {
    try {
      final paths = await PathsMapStore(widget.root).load();
      final ball = await LocalVisualPracticePreferences(widget.root).load();
      final box = await LocalModulePreferences(widget.root).loadBox();
      final rebal = await LocalModulePreferences(widget.root).loadRebal();
      if (mounted) setState(() { _paths = paths; _ball = ball; _box = box; _rebal = rebal; });
    } catch (_) {
      if (mounted) setState(() => _paths = PathsMap());
    }
  }

  void _read() {
    if (!mounted || !_visible) return;
    GuidedTransport next;
    try { next = widget.readTransport(); } catch (_) {
      next = (seconds: 0, active: false, playing: false);
    }
    if (next != _transport) setState(() => _transport = next);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed && !pathsGenuineBackground(state)) return;
    _visible = state == AppLifecycleState.resumed;
    if (_visible) _read();
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _poll?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  String _clock(double seconds) {
    final s = seconds.isFinite ? seconds.floor().clamp(0, 86400) : 0;
    return '${s ~/ 60}:${(s % 60).toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    final map = _paths;
    final auto = _choice == GuidedSceneChoice.automatic;
    final cue = _transport.active && auto ? widget.plan.at(_transport.seconds) : null;
    final cosmic = _transport.active && cue == null;
    final cosmicScene = auto ? GuidedSceneChoice.stars : _choice;
    final next = auto && cosmic ? widget.plan.nextAfter(_transport.seconds) : null;
    final ambientLabel = auto && widget.plan.recording != null && next != null
        ? pacingCopy(context, 'Ambient visual · next verified cue', 'Visual ambiental · próxima señal verificada', 'Visual ambiente · próximo sinal verificado', 'Visuel ambiant · prochain repère vérifié', '环境画面 · 下一个已验证提示') + ' ${_clock(next.startFrame / timelineRate)}'
        : pacingCopy(context, 'Ambient visual · not synchronized to narration', 'Visual ambiental · no sincronizado con la narración', 'Visual ambiente · não sincronizado com a narração', 'Visuel ambiant · non synchronisé à la narration', '环境画面 · 未与旁白同步');
    final slot = cue?.slot;
    final field = slot == 'part.energy-ball';
    final box = slot == 'part.preparation';
    final canNative = (field || box) && !widget.forceLightweight &&
        (widget.testNativeOverride || (Platform.isAndroid && stillwaterLabsBuild));
    final nativeForeground = canNative && !_preferLightweight;
    final background = !nativeForeground && slot != null && map != null && !map.off(slot);
    final running = _visible && _transport.active && _transport.playing;
    final reduced = MediaQuery.disableAnimationsOf(context) ||
        MediaQuery.reduceMotionOf(context) || (map?.reduced ?? false);
    final phase = cue == null ? 0.0 :
        (_transport.seconds - cue.startFrame / timelineRate).clamp(0.0, 86400.0).toDouble();
    final duration = cue == null ? 0.0 : (cue.endFrame - cue.startFrame) / timelineRate;
    final ballReduced = reduced || !_ball.motion || (_preferRebal && !_rebal.motion);
    final recordingPhase = cue?.recordingPhase;
    final motionSeconds = recordingPhase == null ? phase : cue!.recordingMotionAt(_transport.seconds);
    final visualRunning = running && (recordingPhase == null || box || recordingPhase == 'circulate');
    final cyclePosition = recordingPhase == null
        ? EnergyBallCycle.positionMs(phase, duration)
        : cue!.ballPosition(_transport.seconds);
    final ballSample = EnergyBallCycle.atPosition(
      cyclePosition,
      reducedMotion: ballReduced,
    );
    Widget lightweight(bool transparent) => box
        ? GuidedBlockBox(preferences: _box, transparentBackground: transparent,
            stage: switch (recordingPhase) {
              'open' => BoxStage.opened, 'place' => BoxStage.placed,
              'close' => BoxStage.closed, _ => BoxStage.ready,
            }, progress: recordingPhase == null ? 0 : cue!.fractionAt(_transport.seconds))
        : Stack(
          fit: StackFit.expand,
          children: [
            GuidedBlockEnergyBall(
              preferences: _ball, elapsedSeconds: motionSeconds, durationSeconds: duration,
              playing: visualRunning, reducedMotion: ballReduced,
              transparentBackground: transparent,
              cyclePositionMs: recordingPhase == null ? null : cyclePosition,
            ),
            if (_preferRebal && ballSample.rebalOverlay)
              GuidedBlockRebal(
                preferences: _rebal, elapsedSeconds: motionSeconds, playing: visualRunning,
                reducedMotion: ballReduced, transparentBackground: true,
                overlayOnly: true,
              ),
          ],
        );
    return PopScope(
      canPop: !_full,
      onPopInvokedWithResult: (popped, _) {
        if (!popped && _full) setState(() => _full = false);
      },
      child: Scaffold(
        appBar: _full ? null : AppBar(title: Text(guidedPlaybackTitle(context))),
        body: SafeArea(
          child: Column(
            children: [
              Expanded(
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    if (cosmic)
                      GuidedCosmicSurface(key: const Key('guided-cosmic-surface'), scene: cosmicScene,
                        seconds: _transport.seconds, reduced: reduced),
                    if (background)
                      PathsSurface(
                        key: const Key('guided-live-background'),
                        map: map,
                        slot: slot,
                        seconds: _transport.seconds,
                        running: running,
                        forceLightweight: widget.forceLightweight,
                      ),
                    if (nativeForeground)
                      GuidedNativePractice(
                        key: ValueKey('guided-native-${box ? "box" : _preferRebal ? "rebal" : "sphere"}'),
                        root: widget.root,
                        testNativeOverride: widget.testNativeOverride,
                        style: box ? GuidedNativeStyle.box : _preferRebal ? GuidedNativeStyle.rebal : GuidedNativeStyle.energyBall,
                        elapsedSeconds: motionSeconds,
                        durationSeconds: duration,
                        playing: visualRunning,
                        reducedMotion: reduced ||
                            (field && ballReduced) ||
                            (box && !_box.motion),
                        cyclePositionMs: recordingPhase == null || box ? null : cyclePosition,
                        recordingBoxPhase: box ? recordingPhase : null,
                        recordingBoxProgress: box && recordingPhase != null ? cue!.fractionAt(_transport.seconds) : 0,
                        fallback: lightweight(false),
                      ),
                    if ((field || box) && !nativeForeground)
                      lightweight(background),
                    if (!_transport.active || (map != null && !background && slot != null && slot != 'part.energy-ball' && slot != 'part.preparation'))
                      Center(child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Text(
                          cue != null
                            ? pacingCopy(context, 'Background is Off for this block. Audio continues.', 'El fondo está desactivado para este bloque. El audio continúa.', 'O fundo está desativado para este bloco. O áudio continua.', 'L’arrière-plan est désactivé pour ce bloc. Le son continue.', '此区块的背景已关闭。音频继续播放。')
                            : _transport.active
                            ? widget.plan.recording != null
                              ? pacingCopy(context, 'Waiting for the next verified visual cue. Audio continues.', 'Esperando la próxima señal visual verificada. El audio continúa.', 'Aguardando o próximo sinal visual verificado. O áudio continua.', 'En attente du prochain repère visuel vérifié. Le son continue.', '等待下一个已验证的视觉提示。音频继续播放。')
                              : pacingCopy(context, 'No visual cue for this block. Audio continues.', 'No hay señal visual para este bloque. El audio continúa.', 'Não há sinal visual para este bloco. O áudio continua.', 'Aucun repère visuel pour ce bloc. Le son continue.', '此区块没有视觉提示。音频继续播放。')
                            : pacingCopy(context, 'Playback ended or changed.', 'La reproducción terminó o cambió.', 'A reprodução terminou ou mudou.', 'La lecture a pris fin ou a changé.', '播放已结束或更改。'),
                          key: const Key('guided-no-cue'),
                          textAlign: TextAlign.center,
                        ),
                      )),
                    if (_full && cosmic)
                      Positioned(left: 8, bottom: 8, right: 8,
                        child: Text(ambientLabel, textAlign: TextAlign.center,
                          style: const TextStyle(color: Colors.white70))),
                    Positioned(
                      top: 8, right: 8,
                      child: Material(
                        color: Colors.black.withValues(alpha: .7),
                        borderRadius: BorderRadius.circular(12),
                        child: IconButton(
                          key: const Key('guided-fullscreen'),
                          color: Colors.white,
                          tooltip: pathsCopy(context, _full ? 'exitFull' : 'full'),
                          onPressed: () => setState(() => _full = !_full),
                          icon: Icon(_full ? Icons.fullscreen_exit : Icons.fullscreen),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              if (!_full)
                ConstrainedBox(
                  constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * .45),
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(12),
                    child: Column(
                      children: [
                        if (slot != null)
                          Text(pathsCopy(context, slot), key: const Key('guided-current-block'), style: Theme.of(context).textTheme.titleMedium),
                        if (cosmic)
                          Text(ambientLabel, key: const Key('guided-no-cue'))
                        else if (widget.plan.recording != null)
                          Text(pacingCopy(context, 'Recording synchronized · verified narration cues', 'Grabación sincronizada · señales verificadas', 'Gravação sincronizada · sinais verificados', 'Enregistrement synchronisé · repères vérifiés', '录音同步 · 已验证旁白提示'))
                        else Text(pacingCopy(context, 'Block synchronized · narration phase timing unavailable', 'Sincronizado por bloque · ritmo de narración no disponible', 'Sincronizado por bloco · ritmo da narração indisponível', 'Synchronisé par bloc · repères de narration indisponibles', '区块同步 · 无旁白阶段时序')),
                        if (box && recordingPhase != null)
                          Text(switch (recordingPhase) {
                            'open' => pacingCopy(context, 'Open the box', 'Abre la caja', 'Abra a caixa', 'Ouvrez la boîte', '打开盒子'),
                            'place' => pacingCopy(context, 'Place concerns inside', 'Coloca tus preocupaciones', 'Coloque as preocupações', 'Déposez vos préoccupations', '放入烦恼'),
                            'close' => pacingCopy(context, 'Close the box', 'Cierra la caja', 'Feche a caixa', 'Fermez la boîte', '关闭盒子'),
                            _ => '',
                          }, key: const Key('guided-box-phase')),
                        if (field)
                          Text(
                            '${energyBallPhaseLabel(context, ballSample.phase, rebal: _preferRebal)} · ${(ballSample.expansion * 100).round()}%',
                            key: const Key('guided-energy-ball-phase'),
                          ),
                        if (recordingPhase?.startsWith('optional-') == true)
                          Text(pacingCopy(context, 'Optional action shown as an illustration. Your choice remains yours.', 'Acción opcional ilustrada. Tú eliges.', 'Ação opcional ilustrada. Você escolhe.', 'Action facultative illustrée. Vous choisissez.', '可选动作示意。由您决定。')),
                        if (canNative || field)
                          Wrap(
                            alignment: WrapAlignment.center,
                            spacing: 6,
                            children: [
                              if (canNative) ChoiceChip(
                                key: const Key('guided-style-3d'),
                                label: Text(pacingCopy(context, '3D foreground', 'Primer plano 3D', 'Primeiro plano 3D', 'Premier plan 3D', '3D 前景')),
                                selected: !_preferLightweight,
                                onSelected: (_) => setState(() => _preferLightweight = false),
                              ),
                              if (canNative) ChoiceChip(
                                key: const Key('guided-style-lightweight'),
                                label: Text(pacingCopy(context, 'Lightweight + Paths', 'Vista sencilla + Caminos', 'Vista simples + Caminhos', 'Vue simple + Chemins', '轻量画面 + 路径')),
                                selected: _preferLightweight,
                                onSelected: (_) => setState(() => _preferLightweight = true),
                              ),
                              if (field)
                                ChoiceChip(
                                  key: const Key('guided-style-rebal'),
                                  label: const Text('REBAL'),
                                  selected: _preferRebal,
                                  onSelected: (v) => setState(() => _preferRebal = v),
                                ),
                            ],
                          ),
                        if (nativeForeground)
                          Text(
                            pacingCopy(context, '3D foreground temporarily replaces Paths for this block.', 'El primer plano 3D sustituye temporalmente Caminos en este bloque.', 'O primeiro plano 3D substitui temporariamente Caminhos neste bloco.', 'Le premier plan 3D remplace temporairement Chemins dans ce bloc.', '此区块的 3D 前景暂时代替路径背景。'),
                            textAlign: TextAlign.center,
                          ),
                        Wrap(alignment: WrapAlignment.center, spacing: 6, children: [
                          for (final choice in GuidedSceneChoice.values)
                            ChoiceChip(key: ValueKey('guided-scene-${choice.name}'),
                              label: Text(guidedSceneLabel(context, choice)),
                              selected: _choice == choice,
                              onSelected: (_) {
                                setState(() => _choice = choice);
                                widget.onChoice?.call(choice);
                              }),
                        ]),
                        Text('${_clock(_transport.seconds)} / ${_clock(widget.plan.totalFrames / timelineRate)}'),
                        if (_transport.active && widget.onToggle != null)
                          OutlinedButton(
                            onPressed: widget.onToggle,
                            child: Text(pathsCopy(context, running ? 'pauseAudio' : 'resumeAudio')),
                          ),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
