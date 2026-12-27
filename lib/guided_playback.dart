// SPDX-License-Identifier: Apache-2.0
import 'dart:async';
import 'dart:io';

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

class GuidedBlockCue {
  const GuidedBlockCue(this.slot, this.startFrame, this.endFrame);
  final String slot;
  final int startFrame, endFrame;
}

/// Derived only from the exact resolved native timeline plan. Unmarked blocks
/// are actual gaps, not inferred from title, audio or neighboring cues.
class GuidedPlaybackPlan {
  const GuidedPlaybackPlan._(this.cues, this.totalFrames);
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

String guidedPlaybackTitle(BuildContext context) => pacingCopy(
  context, 'Guided Visualization', 'Visualización guiada',
  'Visualização guiada', 'Visualisation guidée', '引导可视化',
);

String guidedPlaybackUnavailable(BuildContext context) => pacingCopy(
  context,
  'No verified cue map is available for this playback. A Focus Journey or timeline with typed preparation or Focus blocks can show automatic block-synchronized visuals. Standalone guided practice is also available in Labs.',
  'No hay un mapa de señales verificado para esta reproducción. Un recorrido Focus o línea de tiempo con bloques de preparación o Focus identificados puede mostrar visuales sincronizados por bloque. También hay práctica guiada independiente en Labs.',
  'Não há um mapa de sinais verificado para esta reprodução. Uma jornada Focus ou linha do tempo com blocos identificados de preparação ou Focus pode mostrar visuais sincronizados por bloco. A prática guiada independente também está disponível no Labs.',
  'Aucun repère vérifié n’est disponible pour cette lecture. Un parcours Focus ou une chronologie avec des blocs de préparation ou Focus identifiés peut afficher des visuels synchronisés par bloc. Une pratique guidée indépendante est aussi disponible dans Labs.',
  '此播放没有已验证的提示时间表。包含已标识准备或 Focus 区块的旅程或时间线可以自动显示区块同步画面。Labs 中也提供独立引导练习。',
);

/// Read-only visual presentation of the current native transport. This route
/// never opens an audio file, spawns an engine, seeks, or changes a bed.
class GuidedPlaybackPage extends StatefulWidget {
  const GuidedPlaybackPage({
    super.key, required this.root, required this.plan,
    required this.readTransport, this.onToggle, this.forceLightweight = false,
    this.testNativeOverride = false,
  });
  final Directory root;
  final GuidedPlaybackPlan plan;
  final GuidedTransport Function() readTransport;
  final VoidCallback? onToggle;
  final bool forceLightweight;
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
    final cue = _transport.active ? widget.plan.at(_transport.seconds) : null;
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
    final ballSample = EnergyBallCycle.atPosition(
      EnergyBallCycle.positionMs(phase, duration),
      reducedMotion: ballReduced,
    );
    Widget lightweight(bool transparent) => box
        ? GuidedBlockBox(preferences: _box, transparentBackground: transparent)
        : Stack(
          fit: StackFit.expand,
          children: [
            GuidedBlockEnergyBall(
              preferences: _ball, elapsedSeconds: phase, durationSeconds: duration,
              playing: running, reducedMotion: ballReduced,
              transparentBackground: transparent,
            ),
            if (_preferRebal && ballSample.rebalOverlay)
              GuidedBlockRebal(
                preferences: _rebal, elapsedSeconds: phase, playing: running,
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
                        elapsedSeconds: phase,
                        durationSeconds: duration,
                        playing: running,
                        reducedMotion: reduced ||
                            (field && ballReduced) ||
                            (box && !_box.motion),
                        fallback: lightweight(false),
                      ),
                    if ((field || box) && !nativeForeground)
                      lightweight(background),
                    if (cue == null || (map != null && !background && slot != 'part.energy-ball' && slot != 'part.preparation'))
                      Center(child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Text(
                          cue != null
                            ? pacingCopy(context, 'Background is Off for this block. Audio continues.', 'El fondo está desactivado para este bloque. El audio continúa.', 'O fundo está desativado para este bloco. O áudio continua.', 'L’arrière-plan est désactivé pour ce bloc. Le son continue.', '此区块的背景已关闭。音频继续播放。')
                            : _transport.active
                            ? pacingCopy(context, 'No visual cue for this block. Audio continues.', 'No hay señal visual para este bloque. El audio continúa.', 'Não há sinal visual para este bloco. O áudio continua.', 'Aucun repère visuel pour ce bloc. Le son continue.', '此区块没有视觉提示。音频继续播放。')
                            : pacingCopy(context, 'Playback ended or changed.', 'La reproducción terminó o cambió.', 'A reprodução terminou ou mudou.', 'La lecture a pris fin ou a changé.', '播放已结束或更改。'),
                          key: const Key('guided-no-cue'),
                          textAlign: TextAlign.center,
                        ),
                      )),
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
                        Text(pacingCopy(context, 'Block synchronized · narration phase timing unavailable', 'Sincronizado por bloque · ritmo de narración no disponible', 'Sincronizado por bloco · ritmo da narração indisponível', 'Synchronisé par bloc · repères de narration indisponibles', '区块同步 · 无旁白阶段时序')),
                        if (field)
                          Text(
                            '${energyBallPhaseLabel(context, ballSample.phase, rebal: _preferRebal)} · ${(ballSample.expansion * 100).round()}%',
                            key: const Key('guided-energy-ball-phase'),
                          ),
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
