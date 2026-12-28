// SPDX-License-Identifier: Apache-2.0
import 'dart:async';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

/// Keeps presentation chrome independent of the visual surface and playback.
/// Entering fullscreen starts a fresh three-second inactivity window; only
/// chrome visibility changes, never the mounted canvas or media transport.
class PracticeFullscreenChrome extends StatefulWidget {
  const PracticeFullscreenChrome({
    super.key,
    required this.fullscreen,
    required this.builder,
  });

  final bool fullscreen;
  final Widget Function(BuildContext context, bool controlsVisible) builder;

  @override
  State<PracticeFullscreenChrome> createState() => _PracticeFullscreenChromeState();
}

class _PracticeFullscreenChromeState extends State<PracticeFullscreenChrome> {
  final _focus = FocusNode(debugLabel: 'Guided visual practice');
  final _pointers = <int>{};
  Timer? _timer;
  bool _visible = true, _accessible = false, _current = true;
  bool _revealOnRelease = false;

  bool get _keyboardFocus => _focus.hasFocus && !_focus.hasPrimaryFocus &&
      FocusManager.instance.highlightMode == FocusHighlightMode.traditional;

  @override
  void initState() {
    super.initState();
    FocusManager.instance.addListener(_focusChanged);
    FocusManager.instance.addHighlightModeListener(_highlightChanged);
  }

  void _focusChanged() {
    if (_keyboardFocus) {
      _show();
    } else {
      _arm();
    }
  }

  void _highlightChanged(FocusHighlightMode _) => _focusChanged();

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _accessible = MediaQuery.accessibleNavigationOf(context);
    _current = ModalRoute.isCurrentOf(context) ?? true;
    if (_accessible || !_current) _visible = true;
    _arm();
  }

  @override
  void didUpdateWidget(covariant PracticeFullscreenChrome oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.fullscreen != oldWidget.fullscreen) {
      _visible = true;
      _pointers.clear();
      _revealOnRelease = false;
      _arm();
    }
  }

  void _arm() {
    _timer?.cancel();
    if (!widget.fullscreen || !_visible || _accessible || !_current ||
        _keyboardFocus || _pointers.isNotEmpty) return;
    _timer = Timer(const Duration(seconds: 3), () {
      if (mounted) setState(() => _visible = false);
    });
  }

  void _show() {
    if (!_visible && _revealOnRelease && _pointers.isNotEmpty) return;
    if (!_visible && mounted) setState(() => _visible = true);
    _arm();
  }

  void _pointerEnd(PointerEvent event) {
    _pointers.remove(event.pointer);
    if (_pointers.isEmpty && _revealOnRelease) {
      _revealOnRelease = false;
      // Android hybrid platform views can change the Flutter hit target
      // within a pointer sequence when chrome is rebuilt on pointer down.
      // Keep hidden controls excluded until the entire reveal gesture ends.
      // Native canvas orbit/pinch still receives all of its original events.
      scheduleMicrotask(() {
        if (mounted && _pointers.isEmpty) _show();
      });
    } else {
      _arm();
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    FocusManager.instance.removeListener(_focusChanged);
    FocusManager.instance.removeHighlightModeListener(_highlightChanged);
    _focus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Focus(
    focusNode: _focus,
    autofocus: true,
    onKeyEvent: (_, event) {
      if (!widget.fullscreen || _visible || event is! KeyDownEvent) {
        return KeyEventResult.ignored;
      }
      if (event.logicalKey == LogicalKeyboardKey.tab ||
          event.logicalKey == LogicalKeyboardKey.enter ||
          event.logicalKey == LogicalKeyboardKey.space) {
        _show();
        return KeyEventResult.handled;
      }
      return KeyEventResult.ignored;
    },
    child: Listener(
      behavior: HitTestBehavior.translucent,
      onPointerDown: (event) {
        _pointers.add(event.pointer);
        if (widget.fullscreen && !_visible) {
          _revealOnRelease = true;
          _timer?.cancel();
        } else {
          _show();
        }
      },
      onPointerUp: _pointerEnd,
      onPointerCancel: _pointerEnd,
      onPointerHover: (_) => _show(),
      onPointerSignal: (_) => _show(),
      child: widget.builder(context, !widget.fullscreen || _visible),
    ),
  );
}

/// Excludes hidden controls from hit testing, focus, and accessibility without
/// unmounting them. This is important for in-session sliders and native views.
class PracticeChromeVisibility extends StatelessWidget {
  const PracticeChromeVisibility({
    super.key,
    required this.visible,
    required this.child,
  });
  final bool visible;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.disableAnimationsOf(context) ||
        MediaQuery.reduceMotionOf(context);
    return IgnorePointer(
      ignoring: !visible,
      child: ExcludeFocus(
        excluding: !visible,
        child: ExcludeSemantics(
          excluding: !visible,
          child: AnimatedOpacity(
            duration: reduced ? Duration.zero : const Duration(milliseconds: 180),
            opacity: visible ? 1 : 0,
            child: child,
          ),
        ),
      ),
    );
  }
}

/// In compact or enlarged-text practice windows, keep every transport control
/// reachable without letting a populated footer occupy the entire viewport.
class PracticeCompactBottomBar extends StatelessWidget {
  const PracticeCompactBottomBar({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final media = MediaQuery.of(context);
    if (media.size.height >= 540 && media.textScaler.scale(16) < 24) {
      return child;
    }
    final available = (media.size.height - media.padding.vertical -
        media.viewInsets.bottom).clamp(0.0, media.size.height).toDouble();
    return SafeArea(
      top: false,
      child: ConstrainedBox(
        constraints: BoxConstraints(maxHeight: available * .45),
        child: SingleChildScrollView(child: child),
      ),
    );
  }
}

/// Shared lightweight practice scaffold. The regular layout is unchanged;
/// fullscreen controls overlay the whole body and never resize it when hidden.
class PracticeFullscreenScaffold extends StatelessWidget {
  const PracticeFullscreenScaffold({
    super.key,
    required this.fullscreen,
    required this.onExitFullscreen,
    required this.appBar,
    required this.body,
    this.bottomNavigationBar,
  });

  final bool fullscreen;
  final VoidCallback onExitFullscreen;
  final PreferredSizeWidget appBar;
  final Widget body;
  final Widget? bottomNavigationBar;

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: !fullscreen,
    onPopInvokedWithResult: (popped, _) {
      if (!popped && fullscreen) onExitFullscreen();
    },
    child: PracticeFullscreenChrome(
      fullscreen: fullscreen,
      builder: (context, visible) => Scaffold(
        extendBody: fullscreen,
        extendBodyBehindAppBar: fullscreen,
        appBar: PreferredSize(
          preferredSize: appBar.preferredSize,
          child: PracticeChromeVisibility(visible: visible, child: appBar),
        ),
        body: body,
        bottomNavigationBar: bottomNavigationBar == null ? null :
            PracticeChromeVisibility(visible: visible,
              child: PracticeCompactBottomBar(child: bottomNavigationBar!)),
      ),
    ),
  );
}
