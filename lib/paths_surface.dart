// SPDX-License-Identifier: Apache-2.0
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/rendering.dart' show PlatformViewHitTestBehavior;
import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'paths_copy.dart';
import 'paths_model.dart';

const pathsViewType = 'org.ocfproject.ocf.labs/paths';

/// Transient Android inactive focus changes (IME, rotation) are not a true
/// background transition. Preserve the host clock and native view identity.
bool pathsGenuineBackground(AppLifecycleState state) =>
    state == AppLifecycleState.hidden ||
    state == AppLifecycleState.paused ||
    state == AppLifecycleState.detached;

/// The native renderer is data-only. The host supplies an absolute, cumulative
/// visual session clock (or an exact recording clock when verified markers
/// exist); it never starts, stops or seeks audio.
class PathsSurface extends StatefulWidget {
  const PathsSurface({
    super.key,
    required this.map,
    required this.slot,
    required this.seconds,
    required this.running,
    this.forceLightweight = false,
    this.controller,
  });
  final PathsMap map;
  final String slot;
  final double seconds;
  final bool running, forceLightweight;
  final PathsSurfaceController? controller;
  @override
  State<PathsSurface> createState() => _PathsSurfaceState();
}

class PathsSurfaceController {
  Future<void> Function()? _reset;
  Future<void> recenter() async => _reset?.call();
}

class _PathsSurfaceState extends State<PathsSurface>
    with WidgetsBindingObserver {
  MethodChannel? _channel;
  Timer? _poll;
  bool _ready = false,
      _failed = false,
      _sending = false,
      _dirty = true,
      _visible = true,
      _routeVisible = true;
  int _generation = 0, _attempts = 0;
  String? _installedMap, _encodedMap;
  PathsMap? _encodedSource;
  bool? _encodedReduced;
  bool get _fallback =>
      widget.forceLightweight || !Platform.isAndroid || _failed;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    widget.controller?._reset = _recenter;
    _poll = Timer.periodic(const Duration(milliseconds: 250), (_) => _tick());
  }

  @override
  void didUpdateWidget(covariant PathsSurface old) {
    super.didUpdateWidget(old);
    if (old.controller != widget.controller) {
      old.controller?._reset = null;
      widget.controller?._reset = _recenter;
    }
    if (old.map != widget.map ||
        old.slot != widget.slot ||
        old.seconds != widget.seconds ||
        old.running != widget.running) {
      _dirty = true;
      _tick();
    }
  }

  void _created(int id) {
    final ch = MethodChannel('$pathsViewType/$id');
    _channel = ch;
    _generation++;
    _ready = false;
    _installedMap = null;
    _attempts = 0;
    _dirty = true;
    ch.setMethodCallHandler((call) async {
      if (call.method == 'unavailable') _fail();
    });
    _tick();
  }

  void _fail() {
    if (mounted && !_failed) setState(() => _failed = true);
  }

  Future<void> _recenter() async {
    try {
      await _channel?.invokeMethod<bool>('resetCamera');
    } catch (_) {}
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed && !pathsGenuineBackground(state))
      return;
    _visible = state == AppLifecycleState.resumed;
    _dirty = true;
    final ch = _channel;
    if (ch != null) {
      unawaited(
        ch
            .invokeMethod<bool>(_visible ? 'resume' : 'suspend')
            .catchError((_) => false),
      );
    }
    if (_visible) _tick();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _dirty = true;
  }

  Future<void> _tick() async {
    if (!mounted || _sending || _fallback) return;
    final ch = _channel;
    if (ch == null) return;
    final route = ModalRoute.of(context)?.isCurrent ?? true;
    _sending = true;
    final generation = _generation;
    try {
      if (route != _routeVisible) {
        _routeVisible = route;
        _dirty = true;
        await ch.invokeMethod<bool>(route ? 'resume' : 'suspend');
      }
      if (!_visible || !route) return;
      if (!_ready) {
        final ready = await ch.invokeMethod<bool>('ready') == true;
        if (!mounted || generation != _generation) return;
        if (!ready) {
          if (++_attempts >= 60) _fail();
          return;
        }
        setState(() => _ready = true);
        _dirty = true;
      }
      // Polling discovers readiness, route changes and pending updates. An
      // unchanged host clock is not another animation frame: the native
      // renderer advances on its own RAF clock between changed snapshots.
      if (!_dirty) return;
      _dirty = false;
      final reduced =
          MediaQuery.disableAnimationsOf(context) || widget.map.reduced;
      if (!identical(_encodedSource, widget.map) ||
          _encodedReduced != reduced ||
          _encodedMap == null) {
        final map = reduced == widget.map.reduced
            ? widget.map
            : widget.map.changed(reduced: reduced);
        _encodedMap = jsonEncode(map.kitJson());
        _encodedSource = widget.map;
        _encodedReduced = reduced;
      }
      final encoded = _encodedMap!;
      if (encoded != _installedMap) {
        if (await ch.invokeMethod<bool>('setMap', encoded) != true)
          throw StateError('Map rejected');
        _installedMap = encoded;
      }
      if (!mounted || generation != _generation) return;
      final running = widget.running && !reduced && _visible && route;
      if (await ch.invokeMethod<bool>('sync', {
            'slot': widget.slot,
            'seconds': widget.seconds.clamp(0.0, 1e7),
            'running': running,
          }) !=
          true)
        throw StateError('Frame rejected');
    } catch (_) {
      _fail();
    } finally {
      _sending = false;
    }
  }

  @override
  void dispose() {
    _generation++;
    _poll?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    widget.controller?._reset = null;
    _channel?.setMethodCallHandler(null);
    final ch = _channel;
    if (ch != null)
      unawaited(ch.invokeMethod<bool>('pause').catchError((_) => false));
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_fallback)
      return _StaticPathsFallback(recipe: widget.map.view(widget.slot));
    return Stack(
      fit: StackFit.expand,
      children: [
        PlatformViewLink(
          key: const Key('paths-live-renderer'),
          viewType: pathsViewType,
          surfaceFactory: (context, controller) => AndroidViewSurface(
            controller: controller as AndroidViewController,
            gestureRecognizers: {
              Factory<OneSequenceGestureRecognizer>(
                () => EagerGestureRecognizer(),
              ),
            },
            hitTestBehavior: PlatformViewHitTestBehavior.opaque,
          ),
          onCreatePlatformView: (params) =>
              PlatformViewsService.initSurfaceAndroidView(
                  id: params.id,
                  viewType: pathsViewType,
                  layoutDirection: TextDirection.ltr,
                  creationParams: <String, Object>{
                    'map': jsonEncode(
                      widget.map
                          .changed(
                            reduced:
                                widget.map.reduced ||
                                MediaQuery.disableAnimationsOf(context),
                          )
                          .kitJson(),
                    ),
                    'slot': widget.slot,
                    'seconds': widget.seconds.clamp(0.0, 1e7),
                  },
                  creationParamsCodec: const StandardMessageCodec(),
                )
                ..addOnPlatformViewCreatedListener(params.onPlatformViewCreated)
                ..addOnPlatformViewCreatedListener(_created)
                ..create(),
        ),
        if (!_ready)
          IgnorePointer(
            child: Center(
              child: Text(
                pathsCopy(context, 'loading'),
                style: const TextStyle(color: Colors.white),
              ),
            ),
          ),
      ],
    );
  }
}

class _StaticPathsFallback extends StatelessWidget {
  const _StaticPathsFallback({required this.recipe});
  final PathsRecipe recipe;
  @override
  Widget build(BuildContext context) => Stack(
    fit: StackFit.expand,
    children: [
      CustomPaint(painter: _PathsLandscapeFallbackPainter(recipe)),
      Align(
        alignment: Alignment.bottomCenter,
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: DecoratedBox(
            decoration: BoxDecoration(
              color: Colors.black.withValues(alpha: .68),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Padding(
              padding: const EdgeInsets.all(8),
              child: Text(
                pathsCopy(context, 'fallback'),
                key: const Key('paths-lightweight'),
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white),
              ),
            ),
          ),
        ),
      ),
    ],
  );
}

class _PathsLandscapeFallbackPainter extends CustomPainter {
  const _PathsLandscapeFallbackPainter(this.recipe);
  final PathsRecipe recipe;
  @override
  void paint(Canvas canvas, Size size) {
    final sky = switch (recipe.scene) {
      PathsScene.forest => const Color(0xff274838),
      PathsScene.meadow => const Color(0xff7396b3),
      PathsScene.cave ||
      PathsScene.passage ||
      PathsScene.falls => const Color(0xff152533),
      PathsScene.aurora => const Color(0xff1a315b),
      _ => const Color(0xff4588a9),
    };
    final y = size.height * .52, rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [sky, const Color(0xff101b2b)],
        ).createShader(rect),
    );
    final sea =
        recipe.scene == PathsScene.surf ||
        recipe.scene == PathsScene.beach ||
        recipe.scene == PathsScene.aurora;
    if (sea) {
      canvas.drawRect(
        Rect.fromLTWH(0, y, size.width, size.height - y),
        Paint()..color = const Color(0xff2e657d),
      );
      for (var i = 0; i < 7; i++) {
        final yy = y + i * i * size.height * .008;
        canvas.drawLine(
          Offset(0, yy),
          Offset(size.width, yy),
          Paint()
            ..strokeWidth = 2
            ..color = const Color(0xff8cbfc7).withValues(alpha: .45),
        );
      }
    } else {
      final ground = Path()
        ..moveTo(0, y)
        ..lineTo(size.width * .38, y - size.height * .1)
        ..lineTo(size.width * .62, y)
        ..lineTo(size.width, y - size.height * .05)
        ..lineTo(size.width, size.height)
        ..lineTo(0, size.height)
        ..close();
      canvas.drawPath(ground, Paint()..color = const Color(0xff203b34));
      if (recipe.scene == PathsScene.forest ||
          recipe.scene == PathsScene.meadow)
        for (var i = 0; i < 8; i++) {
          final x = size.width * (i + .5) / 8;
          canvas.drawLine(
            Offset(x, y + size.height * .2),
            Offset(x, y - size.height * .22),
            Paint()
              ..strokeWidth = 8
              ..color = const Color(0xff152c29),
          );
        }
      if (recipe.scene.rainbow)
        for (var i = 0; i < 7; i++) {
          final x = size.width * (.3 + i * .06);
          canvas.drawLine(
            Offset(x, y - size.height * .25),
            Offset(x, y + size.height * .3),
            Paint()
              ..strokeWidth = 5
              ..color =
                  (recipe.light == 'rainbow'
                          ? Colors.primaries[i * 2]
                          : const Color(0xff78cdda))
                      .withValues(alpha: .6),
          );
        }
    }
  }

  @override
  bool shouldRepaint(covariant _PathsLandscapeFallbackPainter old) =>
      old.recipe != recipe;
}
