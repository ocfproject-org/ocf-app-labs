// SPDX-License-Identifier: Apache-2.0
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/rendering.dart' show PlatformViewHitTestBehavior;
import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'light_box_labs.dart';
import 'paths_surface.dart';
import 'portable_store_access.dart';
import 'stillwater_labs.dart';
import 'visual_guided_pacing.dart';
import 'visual_scene_cues.dart';

enum GuidedNativeStyle { energyBall, rebal, box }

const _stillwaterType = 'org.ocfproject.ocf.labs/stillwater';

/// One stable field for the known block, not an invented narration phase.
/// Continuous renderer motion is based on the native playback elapsed clock.
VisualCueTrack guidedNativeField(StillwaterAppearance appearance, GuidedNativeStyle style) {
  if (style == GuidedNativeStyle.box) throw ArgumentError.value(style);
  return VisualCueTrack.decode(jsonEncode({
    'schema': 1,
    'scene': 'energy-practice-v1',
    'duration_ms': 86400000,
    'cues': [
      {'at_ms': 0, 'action': 'pose', 'pose': appearance.pose},
      {'at_ms': 0, 'action': 'labels', 'enabled': false},
      {'at_ms': 0, 'action': 'select', 'center': 'chakra-heart'},
      for (final center in CueCenter.values)
        {'at_ms': 0, 'action': 'deactivate', 'center': center.id},
      {'at_ms': 0, 'action': 'field', 'field': style == GuidedNativeStyle.energyBall ? 'sphere' : 'rebal'},
      {'at_ms': 0, 'action': 'rebal', 'enabled': style == GuidedNativeStyle.rebal},
      {'at_ms': 0, 'action': 'expansion', 'fraction': 1, 'duration_ms': 0},
    ],
  }));
}

/// The existing offline native viewer in presentation mode. It owns no audio,
/// no local practice timer and no second viewport. Its state comes from the
/// current typed playback block. Box is the saved private design (when
/// available), paused because no verified lid-phase timestamps are admitted.
class GuidedNativePractice extends StatefulWidget {
  const GuidedNativePractice({
    super.key, required this.root, required this.style,
    required this.elapsedSeconds, required this.playing,
    required this.reducedMotion, required this.fallback,
    this.testNativeOverride = false,
  });
  final Directory root;
  final GuidedNativeStyle style;
  final double elapsedSeconds;
  final bool playing, reducedMotion;
  final Widget fallback;
  @visibleForTesting
  final bool testNativeOverride;
  @override
  State<GuidedNativePractice> createState() => _GuidedNativePracticeState();
}

class _GuidedNativePracticeState extends State<GuidedNativePractice> with WidgetsBindingObserver {
  MethodChannel? _channel;
  VisualCueTrack? _track;
  bool _ready = false, _failed = false, _busy = false, _dirty = true, _visible = true;
  int _generation = 0;
  bool _privateReduced = false;
  bool get _box => widget.style == GuidedNativeStyle.box;
  String get _viewType => _box ? lightBoxViewType : _stillwaterType;

  @override
  void initState() {
    super.initState();
    _failed = !widget.testNativeOverride && (!Platform.isAndroid || !stillwaterLabsBuild);
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didUpdateWidget(covariant GuidedNativePractice old) {
    super.didUpdateWidget(old);
    if (old.reducedMotion != widget.reducedMotion ||
        (!_box && (old.playing != widget.playing ||
          old.elapsedSeconds != widget.elapsedSeconds))) {
      _dirty = true;
      unawaited(_sync());
    }
  }

  Future<void> _created(int id) async {
    final channel = MethodChannel('$_viewType/$id');
    _channel = channel;
    final generation = ++_generation;
    bool current() => mounted && !_failed && generation == _generation;
    channel.setMethodCallHandler((call) async {
      if (call.method == 'unavailable' && current()) _fail();
    });
    try {
      for (var i = 0; i < 70 && current(); i++) {
        if (await channel.invokeMethod<bool>('ready') == true) {
          if (!current()) return;
          if (_box) {
            // Existing native command reads only the user's bounded private
            // design, with its own validation and no external picker.
            await channel.invokeMethod<bool>('pause');
            _privateReduced = await _loadBoxMotion();
            if (!current()) return;
            await channel.invokeMethod<bool>('restoreDesign');
          } else {
            final image = await LocalStillwaterAppearance(widget.root).load();
            if (!current()) return;
            if (await channel.invokeMethod<bool>('appearance', jsonEncode(image.toJson())) != true) {
              throw const FormatException('Stillwater appearance unavailable');
            }
            _track = guidedNativeField(image, widget.style);
          }
          if (!current()) return;
          if (await channel.invokeMethod<bool>('presentationFullscreen', true) != true) {
            throw const FormatException('Native presentation unavailable');
          }
          if (!current()) return;
          setState(() => _ready = true);
          _dirty = true;
          await _sync();
          return;
        }
        await Future<void>.delayed(const Duration(milliseconds: 150));
      }
      if (current()) _fail();
    } catch (_) {
      if (current()) _fail();
    }
  }

  Future<bool> _loadBoxMotion() async {
    try {
      return await PortableStoreAccess.read(widget.root, () async {
        final file = File('${widget.root.path}/labs-light-box-box-motion-v1.json');
        if (await FileSystemEntity.type(file.path, followLinks: false) != FileSystemEntityType.file ||
            await file.length() > 64) return false;
        final x = jsonDecode(await file.readAsString());
        return x is Map && x.length == 2 && x['schema'] == 1 && x['reduce'] == true;
      });
    } catch (_) { return false; }
  }

  void _fail() {
    if (mounted && !_failed) setState(() => _failed = true);
  }

  Future<void> _sync() async {
    final ch = _channel;
    if (!_ready || _failed || _busy || !_visible || ch == null) return;
    _busy = true;
    final generation = _generation;
    try {
      while (mounted && !_failed && _dirty && _visible && generation == _generation) {
        _dirty = false;
        if (_box) {
          if (await ch.invokeMethod<bool>('motion', widget.reducedMotion || _privateReduced) != true) {
            throw const FormatException('Box motion setting unavailable');
          }
        } else {
          final elapsed = widget.elapsedSeconds.isFinite
              ? (widget.elapsedSeconds * 1000).clamp(0.0, 86400000.0).toDouble()
              : 0.0;
          final frame = _track!.frameAt(elapsed.round());
          final payload = stillwaterFrame(
            frame,
            reducedMotion: widget.reducedMotion,
            motionMs: elapsed,
            playing: widget.playing,
          );
          if (await ch.invokeMethod<bool>('frame', jsonEncode(payload)) != true) {
            throw const FormatException('Stillwater frame unavailable');
          }
        }
      }
    } catch (_) {
      if (mounted && generation == _generation) _fail();
    } finally {
      _busy = false;
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed && !pathsGenuineBackground(state)) return;
    _visible = state == AppLifecycleState.resumed;
    _dirty = true;
    final ch = _channel;
    if (ch != null) {
      unawaited(() async {
        try {
          await ch.invokeMethod<bool>(_visible ? 'resume' : 'suspend');
          if (_visible) await _sync();
        } catch (_) { if (mounted) _fail(); }
      }());
    }
  }

  @override
  void dispose() {
    _generation++;
    WidgetsBinding.instance.removeObserver(this);
    _channel?.setMethodCallHandler(null);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_failed) return Stack(
      fit: StackFit.expand,
      children: [
        widget.fallback,
        Align(
          alignment: Alignment.bottomCenter,
          child: Material(
            color: Colors.black.withValues(alpha: .75),
            child: Padding(
              padding: const EdgeInsets.all(8),
              child: Text(
                pacingCopy(context, '3D unavailable · lightweight view', '3D no disponible · vista sencilla', '3D indisponível · vista simples', '3D indisponible · vue simple', '3D 不可用 · 轻量画面'),
                key: const Key('guided-native-fallback'),
                style: const TextStyle(color: Colors.white),
              ),
            ),
          ),
        ),
      ],
    );
    return Stack(
      fit: StackFit.expand,
      children: [
        PlatformViewLink(
          key: const Key('guided-native-platform-view'),
          viewType: _viewType,
          surfaceFactory: (context, controller) => AndroidViewSurface(
            controller: controller as AndroidViewController,
            gestureRecognizers: {
              Factory<OneSequenceGestureRecognizer>(() => EagerGestureRecognizer()),
            },
            hitTestBehavior: PlatformViewHitTestBehavior.opaque,
          ),
          onCreatePlatformView: (p) => PlatformViewsService.initSurfaceAndroidView(
            id: p.id,
            viewType: _viewType,
            layoutDirection: TextDirection.ltr,
            creationParams: {
              if (_box) 'mode': 'box',
              'locale': Localizations.localeOf(context).languageCode,
            },
            creationParamsCodec: const StandardMessageCodec(),
          )..addOnPlatformViewCreatedListener(p.onPlatformViewCreated)
           ..addOnPlatformViewCreatedListener(_created)
           ..create(),
        ),
        if (!_ready) const Center(child: CircularProgressIndicator()),
      ],
    );
  }
}
