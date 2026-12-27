// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:material_ui/material_ui.dart';

import 'visual_energy_scene_settings.dart';
import 'visual_energy_model.dart';
import 'mpfb_humanoid_model.dart';
export 'visual_energy_model.dart';
import 'visual_humanoid_mesh_data.dart';

const _tau = math.pi * 2;

const _originalAnchors = [
  EnergyPoint(0, .045, -.545),
  EnergyPoint(0, .135, -.34),
  EnergyPoint(0, .15, -.075),
  EnergyPoint(0, .153, .22),
  EnergyPoint(0, .095, .48),
  EnergyPoint(0, .137, .825),
  EnergyPoint(0, .012, .96),
];
const originalEnergyHumanoid = EnergyHumanoidModel(
  id: 'original-humanoid-v1',
  standingMesh: standingHumanoidMesh,
  seatedMesh: seatedHumanoidMesh,
  standingAnchors: _originalAnchors,
  seatedAnchors: _originalAnchors,
  standingFeet: EnergyPoint(0, .05, -1.10),
  seatedFeet: EnergyPoint(0, .36, -.77),
);

/// Stable rendering center index: root, sacral, solar plexus, heart, throat,
/// third eye, crown. Coordinates are artistic landmarks, not anatomy claims.
EnergyPoint chakraAnchor(
  int index, {
  HumanoidPose pose = HumanoidPose.seated,
  EnergyHumanoidModel model = originalEnergyHumanoid,
}) => model.anchor(index, pose);

const chakraSpectrum = <Color>[
  Color(0xffff3858),
  Color(0xffff8a24),
  Color(0xffffe64a),
  Color(0xff42ed88),
  Color(0xff40caff),
  Color(0xff7668ff),
  Color(0xffd485ff),
];

class EnergyVortex {
  const EnergyVortex({
    required this.index,
    required this.color,
    required this.label,
    this.active = false,
    this.strength = 1,
    this.softness = .5,
    this.twist = 1.0,
    this.phaseOverride,
  });
  final int index;
  final Color color;
  final String label;
  final bool active;
  final double strength, softness, twist;
  final double? phaseOverride;
}

/// A smooth closed 3D circulation path. Crown out, exterior descending,
/// return at feet, and up the central axis. The lateral choice changes the
/// winding sign only; it never reverses the direction of the circulation.
EnergyPoint toroidalPoint(
  double progress,
  double strand,
  HumanoidPose pose,
  double extent,
  bool clockwise, {
  EnergyHumanoidModel model = originalEnergyHumanoid,
}) {
  final p = progress % 1;
  final feet = model.feet(pose), crown = model.anchor(6, pose);
  final bottom = feet.z, top = crown.z;

  final rise = .27 + .08 * (extent - 1);
  final radius = 1.02 + .27 * (extent - 1);
  final sign = clockwise ? 1.0 : -1.0;
  if (p >= .86) return model.innerReturn(pose, (p - .86) / .14);

  final t = p / .86;
  final sine = math.sin(math.pi * t);
  final r = radius * math.pow(math.max(0, sine), .72);
  final z =
      (top + bottom) / 2 +
      (top - bottom) / 2 * math.cos(math.pi * t) +
      rise * math.sin(_tau * t);
  final theta = strand + sign * _tau * (.24 + .06 * math.cos(strand * 3)) * t;
  return EnergyPoint(
    crown.x + (feet.x - crown.x) * t * t + r * math.sin(theta),
    crown.y + (feet.y - crown.y) * t * t + r * math.cos(theta),
    z,
  );
}

/// Spiral opens outward from the chosen center. Crown and root are axial;
/// the five intervening conceptual vortices open forward from the body.
EnergyPoint vortexPoint(
  int index,
  double progress,
  double strand,
  double twist, {
  HumanoidPose pose = HumanoidPose.seated,
  EnergyHumanoidModel model = originalEnergyHumanoid,
}) {
  final a = chakraAnchor(index, pose: pose, model: model);
  final t = progress.clamp(0.0, 1.0);
  final rad = .018 + .145 * math.pow(t, 1.35);
  final angle = strand + _tau * (1.25 + t * 1.65 * twist);
  final spread = rad * t;
  if (index == 0 || index == 6) {
    final direction = index == 0 ? -1 : 1;
    return a +
        EnergyPoint(
          spread * math.cos(angle),
          spread * math.sin(angle),
          direction * .28 * t,
        );
  }
  return a +
      EnergyPoint(spread * math.cos(angle), .30 * t, spread * math.sin(angle));
}

class _Projection {
  _Projection(this.pose, this.size, this.extent, this.field, this.model) {
    yaw = pose == HumanoidPose.supine ? .55 : .32;
    pitch = pose == HumanoidPose.supine ? .92 : .22;
    // Fit the posed model and the largest visible field. Do not crop front
    // vortex mouths or crowns when the user changes posture or aspect.
    final points = <EnergyPoint>[
      for (final x in [model.minBound(pose).x, model.maxBound(pose).x])
        for (final y in [model.minBound(pose).y, model.maxBound(pose).y])
          for (final z in [model.minBound(pose).z, model.maxBound(pose).z])
            EnergyPoint(x, y, z),
      for (var i = 0; i < 7; i++)
        for (var j = 0; j < 8; j++)
          vortexPoint(i, 1, _tau * j / 8, 1, pose: pose, model: model),
      if (field)
        for (var i = 0; i < 16; i++)
          for (var j = 0; j < 12; j++)
            toroidalPoint(
              i / 16,
              _tau * j / 12,
              pose,
              extent,
              false,
              model: model,
            ),
    ];
    final projected = points.map(projectRaw).toList();
    final minX = projected.map((v) => v.$1).reduce(math.min);
    final maxX = projected.map((v) => v.$1).reduce(math.max);
    final minY = projected.map((v) => v.$2).reduce(math.min);
    final maxY = projected.map((v) => v.$2).reduce(math.max);
    scale = math.min(
      size.width * .86 / (maxX - minX),
      size.height * .83 / (maxY - minY),
    );
    origin =
        size.center(Offset.zero) -
        Offset((minX + maxX) * scale / 2, (minY + maxY) * scale / 2);
  }
  final HumanoidPose pose;
  final Size size;
  final double extent;
  final bool field;
  final EnergyHumanoidModel model;
  late final double yaw, pitch, scale;
  late final Offset origin;
  (double, double, double) view(EnergyPoint point) {
    final p = point.transform(pose);
    final x = p.x * math.cos(yaw) - p.y * math.sin(yaw);
    final toward = p.x * math.sin(yaw) + p.y * math.cos(yaw);
    final y = p.z * math.cos(pitch) - toward * math.sin(pitch);
    final depth = toward * math.cos(pitch) + p.z * math.sin(pitch);
    return (x, y, depth);
  }

  (double, double, double) projectRaw(EnergyPoint p) {
    final v = view(p), f = 4.5 / (4.5 - v.$3);
    return (v.$1 * f, -v.$2 * f, v.$3);
  }

  (Offset, double) project(EnergyPoint p) {
    final v = projectRaw(p);
    return (origin + Offset(v.$1 * scale, v.$2 * scale), v.$3);
  }
}

class _Mesh {
  _Mesh(this.vertices, this.normals, this.faces);
  final List<EnergyPoint> vertices, normals;
  final Uint16List faces;
  static final _cache = <(EnergyHumanoidModel, HumanoidPose), _Mesh>{};
  static _Mesh read(EnergyHumanoidModel model, HumanoidPose pose) =>
      _cache.putIfAbsent((model, pose), () {
        final data = Uint8List.fromList(
          zlib.decode(base64Decode(model.mesh(pose))),
        );
        final b = ByteData.sublistView(data);
        final n = b.getUint32(0, Endian.little),
            f = b.getUint32(4, Endian.little);
        if (n < 100 ||
            n > 20000 ||
            f < 100 ||
            f > 50000 ||
            data.length != 8 + n * 9 + f * 6) {
          throw const FormatException('Invalid bundled mesh');
        }
        final vertices = <EnergyPoint>[], normals = <EnergyPoint>[];
        for (var i = 0; i < n; i++) {
          final k = 8 + i * 6;
          vertices.add(
            model.storedToBodyLocal(
              EnergyPoint(
                b.getInt16(k, Endian.little) / 16000,
                b.getInt16(k + 2, Endian.little) / 16000,
                b.getInt16(k + 4, Endian.little) / 16000,
              ),
              pose,
            ),
          );
          final no = 8 + n * 6 + i * 3;
          normals.add(
            model.storedToBodyLocal(
              EnergyPoint(
                b.getInt8(no) / 127,
                b.getInt8(no + 1) / 127,
                b.getInt8(no + 2) / 127,
              ),
              pose,
            ),
          );
        }
        final faces = Uint16List(f * 3);
        for (var i = 0; i < faces.length; i++) {
          faces[i] = b.getUint16(8 + n * 9 + i * 2, Endian.little);
          if (faces[i] >= n)
            throw const FormatException('Invalid bundled mesh index');
        }
        return _Mesh(vertices, normals, faces);
      });
}

/// Original projected mesh, smooth per-vertex light, static body cached at
/// each pose/view size. Flutter Canvas composites the vertices on the selected
/// native rendering backend; this is a CPU projection, not a native 3D API.
class EnergySceneRenderer {
  EnergySceneRenderer({this.model = mpfbEnergyHumanoid});
  final EnergyHumanoidModel model;
  Size? _size;
  HumanoidPose? _pose;
  bool? _field;
  double? _extent;
  _Projection? _projector;
  ui.Vertices? _body;
  final _strandPaths = <(bool, FieldStyle, bool), List<Path>>{};
  _Projection _get(Size size, HumanoidPose pose, bool field, double extent) {
    if (_projector != null &&
        size == _size &&
        pose == _pose &&
        field == _field &&
        extent == _extent) {
      return _projector!;
    }
    _size = size;
    _pose = pose;
    _field = field;
    _extent = extent;
    _body?.dispose();
    _body = null;
    _strandPaths.clear();
    return _projector = _Projection(pose, size, extent, field, model);
  }

  ui.Vertices _bodyVertices(_Projection p) {
    if (_body != null) return _body!;
    final mesh = _Mesh.read(model, p.pose);
    final points = mesh.vertices.map(p.project).toList();
    final colors = <Color>[];
    const dark = Color(0xff20334a),
        lit = Color(0xffb2d7e8),
        rim = Color(0xffd3f1ff);
    final l = const EnergyPoint(-.42, .63, .66).normalized;
    for (var i = 0; i < mesh.normals.length; i++) {
      final n = p.view(mesh.normals[i]);
      final v = EnergyPoint(n.$1, n.$3, n.$2).normalized;
      final illumination = math.max(0.0, v.dot(l));
      final edge = math.pow((1 - v.y.abs()).clamp(0.0, 1.0), 2.4).toDouble();
      final shade = Color.lerp(dark, lit, .18 + illumination * .72)!;
      colors.add(Color.lerp(shade, rim, edge * .37)!);
    }
    final visible = <(int, double)>[];
    final f = mesh.faces;
    for (var i = 0; i < f.length; i += 3) {
      final a = points[f[i]], b = points[f[i + 1]], c = points[f[i + 2]];
      final ab = b.$1 - a.$1, ac = c.$1 - a.$1;
      // Projection flips the screen vertical. Outward front faces have a
      // positive screen cross product for our right/front/up convention.
      if (ab.dx * ac.dy - ab.dy * ac.dx <= 0) continue;
      visible.add((i, (a.$2 + b.$2 + c.$2) / 3));
    }
    visible.sort((a, b) => a.$2.compareTo(b.$2));
    final indices = <int>[
      for (final f0 in visible) ...[f[f0.$1], f[f0.$1 + 1], f[f0.$1 + 2]],
    ];
    if (indices.isEmpty) throw const FormatException('No visible mesh');
    return _body = ui.Vertices(
      ui.VertexMode.triangles,
      points.map((x) => x.$1).toList(),
      colors: colors,
      indices: indices,
    );
  }

  void paint(
    Canvas canvas,
    Size size, {
    required EnergySceneSettings settings,
    required double phase,
    required bool field,
    required Color fieldColor,
    required bool clockwise,
    required double extent,
    required List<EnergyVortex> vortices,
    double ballExpansion = 0,
    Color? ballColor,
    bool showBody = true,
    bool transparentBackground = false,
  }) {
    if (size.isEmpty) return;
    final p = _get(size, settings.pose, field, extent);
    final rect = Offset.zero & size;
    canvas.save();
    try {
      canvas.clipRRect(
        RRect.fromRectAndRadius(rect, const Radius.circular(18)),
      );
      if (!transparentBackground) {
      canvas.drawRect(
        rect,
        Paint()
          ..shader = const RadialGradient(
            center: Alignment(0, -.12),
            radius: .95,
            colors: [Color(0xff192e47), Color(0xff091424), Color(0xff050a14)],
            stops: [0, .65, 1],
          ).createShader(rect),
      );
      // Small deterministic atmospheric motes, fixed and never flashing.
      final star = Paint()
        ..color = const Color(0xffa0c1de).withValues(alpha: .19);
      for (var i = 0; i < 47; i++) {
        canvas.drawCircle(
          Offset(
            size.width * ((i * 83 + 17) % 101) / 101,
            size.height * ((i * 47 + 11) % 103) / 103,
          ),
          i % 5 == 0 ? .9 : .48,
          star,
        );
      }
      }
      final unit = p.scale;
      if (field)
        _fieldLines(
          canvas,
          p,
          fieldColor,
          clockwise,
          extent,
          settings,
          phase,
          false,
        );
      if (ballExpansion > 0 && ballColor != null) {
        final center = p.project(const EnergyPoint(0, 0, -.03)).$1;
        final radius = unit * (.06 + ballExpansion * .94);
        canvas.drawCircle(
          center,
          radius,
          Paint()
            ..shader = RadialGradient(
              colors: [
                ballColor.withValues(alpha: .05),
                ballColor.withValues(alpha: .10),
                ballColor.withValues(alpha: .42),
                ballColor.withValues(alpha: 0),
              ],
              stops: const [0, .69, .9, 1],
            ).createShader(Rect.fromCircle(center: center, radius: radius)),
        );
      }
      if (showBody) {
        // Grounded soft shadow, then a real full-body shaded 3D surface.
        final feet = p.project(model.feet(settings.pose)).$1;
        final shadow = Rect.fromCenter(
          center: feet,
          width: unit * .85,
          height: unit * .15,
        );
        canvas.drawOval(
          shadow,
          Paint()
            ..shader = RadialGradient(
              colors: [
                const Color(0xff9bdaf4).withValues(alpha: .14),
                Colors.transparent,
              ],
            ).createShader(shadow),
        );
        canvas.drawVertices(_bodyVertices(p), BlendMode.src, Paint());
      }
      if (field)
        _fieldLines(
          canvas,
          p,
          fieldColor,
          clockwise,
          extent,
          settings,
          phase,
          true,
        );
      if (field) {
        final crown = p.project(model.anchor(6, p.pose)).$1;
        final feet = p.project(model.feet(p.pose)).$1;
        _glow(canvas, crown, unit * .054, fieldColor, .50);
        _glow(canvas, feet, unit * .054, fieldColor, .48);
        for (var i = 0; i < 3; i++) {
          final t = .86 + .14 * ((phase + i / 3) % 1);
          final q = p
              .project(
                toroidalPoint(t, 0, p.pose, extent, clockwise, model: model),
              )
              .$1;
          _glow(canvas, q, unit * .019, fieldColor, .50);
        }
      }
      for (final v in vortices.where((v) => !v.active)) {
        _vortex(canvas, p, v, phase, settings);
      }
      for (final v in vortices.where((v) => v.active)) {
        _vortex(canvas, p, v, phase, settings);
        _label(canvas, size, v, p);
      }
      if (ballColor != null) {
        final pos = p.project(chakraAnchor(3, pose: p.pose, model: model)).$1;
        _glow(canvas, pos, unit * .058, ballColor, .95);
      }
    } finally {
      canvas.restore();
    }
  }

  /// Bounded low-power renderer: same conceptual geometry and pose but no
  /// mesh decode, triangle raster, particle trails or expensive glow layers.
  void paintSimple(
    Canvas canvas,
    Size size, {
    required EnergySceneSettings settings,
    required double phase,
    required bool field,
    required Color fieldColor,
    required bool clockwise,
    required double extent,
    required List<EnergyVortex> vortices,
    bool transparentBackground = false,
  }) {
    if (size.isEmpty) return;
    final p = _get(size, settings.pose, field, extent);
    final rect = Offset.zero & size;
    canvas.save();
    try {
      canvas.clipRRect(
        RRect.fromRectAndRadius(rect, const Radius.circular(18)),
      );
      if (!transparentBackground) canvas.drawRect(rect, Paint()..color = const Color(0xff101c2b));
      if (field) {
        for (var i = 0; i < 5; i++) {
          final path = Path();
          for (var j = 0; j <= 44; j++) {
            final q = p
                .project(
                  toroidalPoint(
                    j / 44,
                    _tau * i / 5,
                    settings.pose,
                    extent,
                    clockwise,
                    model: model,
                  ),
                )
                .$1;
            if (j == 0) {
              path.moveTo(q.dx, q.dy);
            } else {
              path.lineTo(q.dx, q.dy);
            }
          }
          canvas.drawPath(
            path,
            Paint()
              ..style = PaintingStyle.stroke
              ..strokeWidth = 1.3
              ..color = fieldColor.withValues(alpha: .48),
          );
          final bead = p
              .project(
                toroidalPoint(
                  (phase + i * .2) % 1,
                  _tau * i / 5,
                  settings.pose,
                  extent,
                  clockwise,
                  model: model,
                ),
              )
              .$1;
          canvas.drawCircle(
            bead,
            math.max(1.3, p.scale * .018),
            Paint()..color = fieldColor,
          );
        }
      }
      final seated = settings.pose == HumanoidPose.seated;
      final person = Paint()
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round
        ..strokeWidth = math.max(2, p.scale * .047)
        ..color = const Color(0xff9db8cb);
      void line(EnergyPoint a, EnergyPoint b) =>
          canvas.drawLine(p.project(a).$1, p.project(b).$1, person);
      final joint = model.bodyMap(settings.pose);
      if (joint.keys.toSet().containsAll([
        'head',
        'neck_01',
        'spine_03',
        'spine_02',
        'spine_01',
        'pelvis',
        for (final side in ['l', 'r']) ...[
          'clavicle_$side',
          'upperarm_$side',
          'lowerarm_$side',
          'hand_$side',
          'thigh_$side',
          'calf_$side',
          'foot_$side',
        ],
      ])) {
        final head = p.project(joint['head']!).$1;
        canvas.drawCircle(head, p.scale * .095, person);
        void link(String a, String b) => line(joint[a]!, joint[b]!);
        link('head', 'neck_01');
        link('neck_01', 'spine_03');
        link('spine_03', 'spine_02');
        link('spine_02', 'spine_01');
        link('spine_01', 'pelvis');
        for (final side in ['l', 'r']) {
          link('neck_01', 'clavicle_$side');
          link('clavicle_$side', 'upperarm_$side');
          link('upperarm_$side', 'lowerarm_$side');
          link('lowerarm_$side', 'hand_$side');
          link('pelvis', 'thigh_$side');
          link('thigh_$side', 'calf_$side');
          link('calf_$side', 'foot_$side');
        }
      } else {
        final head = p.project(const EnergyPoint(0, .015, .809)).$1;
        canvas.drawCircle(head, p.scale * .13, person);
        line(
          const EnergyPoint(0, 0, .65),
          EnergyPoint(0, 0, seated ? -.42 : -.34),
        );
        for (final side in [-1.0, 1.0]) {
          final shoulder = EnergyPoint(side * .23, 0, .32);
          final elbow = seated
              ? EnergyPoint(side * .38, .01, -.03)
              : EnergyPoint(side * .327, .009, -.025);
          final hand = seated
              ? EnergyPoint(side * .55, .19, -.44)
              : EnergyPoint(side * .37, .04, -.41);
          line(const EnergyPoint(0, 0, .39), shoulder);
          line(shoulder, elbow);
          line(elbow, hand);
          final hip = EnergyPoint(side * .12, 0, seated ? -.45 : -.37);
          final knee = seated
              ? EnergyPoint(side * .492, .298, -.586)
              : EnergyPoint(side * .131, .027, -.731);
          final ankle = seated
              ? EnergyPoint(side * .026, .471, -.727)
              : EnergyPoint(side * .141, .068, -1.082);
          line(EnergyPoint(0, 0, seated ? -.42 : -.34), hip);
          line(hip, knee);
          line(knee, ankle);
        }
      }
      for (final v in vortices) {
        if (v.strength <= 0) continue;
        final q = p
            .project(chakraAnchor(v.index, pose: p.pose, model: model))
            .$1;
        final r = p.scale * (v.active ? .055 : .025);
        canvas.drawCircle(
          q,
          math.max(2, r),
          Paint()..color = v.color.withValues(alpha: v.active ? .95 : .7),
        );
        if (v.active) {
          final path = Path();
          for (var j = 0; j <= 24; j++) {
            final q = p
                .project(
                  vortexPoint(
                    v.index,
                    j / 24,
                    (v.phaseOverride ?? phase) * _tau,
                    v.twist,
                    pose: p.pose,
                    model: model,
                  ),
                )
                .$1;
            if (j == 0) {
              path.moveTo(q.dx, q.dy);
            } else {
              path.lineTo(q.dx, q.dy);
            }
          }
          canvas.drawPath(
            path,
            Paint()
              ..style = PaintingStyle.stroke
              ..strokeWidth = math.max(1, p.scale * .01)
              ..color = v.color,
          );
          _label(canvas, size, v, p);
        }
      }
    } finally {
      canvas.restore();
    }
  }

  void _fieldLines(
    Canvas c,
    _Projection p,
    Color color,
    bool clockwise,
    double extent,
    EnergySceneSettings settings,
    double phase,
    bool front,
  ) {
    final ribbons = settings.style == FieldStyle.ribbons;
    final n = ribbons ? 18 : 28;
    final scale = p.scale;
    const steps = 80;
    // Cache projected continuous paths; the moving trail dots are sampled
    // in 3D independently on every frame. A tiny front/back boundary overlap
    // avoids broken seams when a strand transitions across the depth plane.
    final paths = _strandPaths.putIfAbsent(
      (clockwise, settings.style, front),
      () => [
        for (var i = 0; i < n; i++)
          _makeStrand(
            p,
            settings,
            extent,
            clockwise,
            _tau * i / n,
            i,
            front,
            steps,
          ),
      ],
    );
    for (var i = 0; i < n; i++) {
      final strand = _tau * i / n;
      final path = paths[i];
      final tint = Color.lerp(color, const Color(0xffa1a9ff), (i % 5) * .075)!;
      c.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeCap = StrokeCap.round
          ..strokeJoin = StrokeJoin.round
          ..strokeWidth = math.max(.8, scale * (ribbons ? .048 : .019))
          ..color = tint.withValues(alpha: front ? .11 : .17),
      );
      c.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeCap = StrokeCap.round
          ..strokeJoin = StrokeJoin.round
          ..strokeWidth = math.max(.55, scale * (ribbons ? .014 : .006))
          ..color = tint.withValues(alpha: front ? .40 : .48),
      );
      c.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = math.max(.45, scale * (ribbons ? .0038 : .0025))
          ..strokeCap = StrokeCap.round
          ..color = Color.lerp(
            tint,
            Colors.white,
            .25,
          )!.withValues(alpha: front ? .52 : .48),
      );
      // Continuously moving beads and short tapered trails, no opacity pulses.
      for (var b = 0; b < 2; b++) {
        final t = (phase + i / n * .13 + b * .5) % 1;
        if (t >= .86 && i != 0) continue;
        final q = p.project(
          toroidalPoint(
            t,
            strand,
            settings.pose,
            extent,
            clockwise,
            model: model,
          ),
        );
        if ((q.$2 >= -.025 || t >= .86) != front) continue;
        final r = math.max(1.0, scale * (front ? .019 : .011));
        _glow(c, q.$1, r, tint, front ? .85 : .30);
        final trail = Path()..moveTo(q.$1.dx, q.$1.dy);
        var tail = q.$1;
        for (var k = 1; k <= 12; k++) {
          final prev = (t - k * .006 + 1) % 1;
          final w = p.project(
            toroidalPoint(
              prev,
              strand,
              settings.pose,
              extent,
              clockwise,
              model: model,
            ),
          );
          if ((w.$2 >= -.025 || prev >= .86) != front) break;
          trail.lineTo(w.$1.dx, w.$1.dy);
          tail = w.$1;
        }
        if (tail != q.$1)
          c.drawPath(
            trail,
            Paint()
              ..style = PaintingStyle.stroke
              ..strokeWidth = math.max(.7, r * .8)
              ..strokeCap = StrokeCap.round
              ..shader = ui.Gradient.linear(q.$1, tail, [
                Color.lerp(
                  tint,
                  Colors.white,
                  .4,
                )!.withValues(alpha: front ? .76 : .42),
                tint.withValues(alpha: 0),
              ]),
          );
      }
    }
  }

  Path _makeStrand(
    _Projection p,
    EnergySceneSettings settings,
    double extent,
    bool clockwise,
    double strand,
    int index,
    bool front,
    int steps,
  ) {
    final path = Path();
    bool connected = false;
    for (var k = 0; k <= steps; k++) {
      final t = k / steps;
      final q = p.project(
        toroidalPoint(
          t,
          strand,
          settings.pose,
          extent,
          clockwise,
          model: model,
        ),
      );
      final central = t >= .86;
      if (central && index != 0) {
        connected = false;
        continue;
      }
      final visible =
          (q.$2 >= -.025 || central) == front || (!central && q.$2.abs() < .10);
      if (!visible) {
        connected = false;
        continue;
      }
      if (connected) {
        path.lineTo(q.$1.dx, q.$1.dy);
      } else {
        path.moveTo(q.$1.dx, q.$1.dy);
        connected = true;
      }
    }
    return path;
  }

  void _vortex(
    Canvas c,
    _Projection p,
    EnergyVortex v,
    double phase,
    EnergySceneSettings settings,
  ) {
    if (v.strength <= 0) return;
    phase = v.phaseOverride ?? phase;
    final scale = p.scale, color = v.color;
    final alpha = v.strength * (v.active ? 1 : .72);
    final anchor = p
        .project(chakraAnchor(v.index, pose: p.pose, model: model))
        .$1;
    _glow(c, anchor, scale * (v.active ? .052 : .035), color, alpha);
    final count = v.active ? 6 : 3;
    for (var i = 0; i < count; i++) {
      final path = Path();
      for (var k = 0; k <= 36; k++) {
        final t = k / 36;
        final point = vortexPoint(
          v.index,
          t,
          _tau * i / count + phase * _tau * settings.speed,
          v.twist,
          pose: p.pose,
          model: model,
        );
        // Non-active centers remain clearly visible without obscuring the body.
        final q = p.project(point).$1;
        if (k == 0) {
          path.moveTo(q.dx, q.dy);
        } else {
          path.lineTo(q.dx, q.dy);
        }
      }
      c.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = math.max(.8, scale * (.017 + .012 * v.softness))
          ..strokeCap = StrokeCap.round
          ..color = color.withValues(alpha: .15 * alpha),
      );
      c.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = math.max(.6, scale * .006)
          ..strokeCap = StrokeCap.round
          ..color = color.withValues(alpha: .7 * alpha),
      );
      if (v.active) {
        final t = (phase + i / count) % 1;
        final q = p
            .project(
              vortexPoint(
                v.index,
                t,
                _tau * i / count + phase * _tau * settings.speed,
                v.twist,
                pose: p.pose,
                model: model,
              ),
            )
            .$1;
        _glow(c, q, scale * .019, color, .66 * alpha);
      }
    }
  }

  void _glow(Canvas c, Offset center, double r, Color color, double opacity) {
    final rr = r * 2.9;
    c.drawCircle(
      center,
      rr,
      Paint()
        ..shader = RadialGradient(
          colors: [
            color.withValues(alpha: (opacity * .67).clamp(0.0, 1.0)),
            color.withValues(alpha: (opacity * .28).clamp(0.0, 1.0)),
            color.withValues(alpha: 0),
          ],
          stops: const [0, .29, 1],
        ).createShader(Rect.fromCircle(center: center, radius: rr)),
    );
    c.drawCircle(
      center,
      r * .44,
      Paint()
        ..color = Color.lerp(
          color,
          Colors.white,
          .42,
        )!.withValues(alpha: opacity.clamp(0.0, 1.0)),
    );
  }

  void _label(Canvas c, Size size, EnergyVortex v, _Projection p) {
    final font = (size.shortestSide * .042).clamp(11.0, 24.0);
    final tp = TextPainter(
      text: TextSpan(
        text: v.label,
        style: TextStyle(
          color: Color.lerp(v.color, Colors.white, .35),
          fontFamily: 'Roboto',
          fontWeight: FontWeight.w600,
          fontSize: font,
          letterSpacing: .6,
        ),
      ),
      textDirection: TextDirection.ltr,
      maxLines: 1,
      ellipsis: '…',
    )..layout(maxWidth: size.width - 28);
    final position = Offset(
      (size.width - tp.width) / 2,
      size.height - tp.height - 8,
    );
    final bg = RRect.fromRectAndRadius(
      Rect.fromLTWH(
        position.dx - 8,
        position.dy - 3,
        tp.width + 16,
        tp.height + 6,
      ),
      const Radius.circular(9),
    );
    c.drawRRect(
      bg,
      Paint()..color = const Color(0xff070f1c).withValues(alpha: .85),
    );
    tp.paint(c, position);
    tp.dispose();
  }

  void dispose() {
    _body?.dispose();
    _body = null;
    _strandPaths.clear();
  }
}

/// A renderer used by live and deterministic offline frame capture. The caller
/// supplies a playback phase; no audio bed identity or device clock is read.
class EnergyScenePainter extends CustomPainter {
  EnergyScenePainter({
    required this.renderer,
    required this.settings,
    required this.phase,
    required this.field,
    required this.fieldColor,
    required this.clockwise,
    required this.extent,
    required this.vortices,
    this.showBody = true,
  }) : super(repaint: phase);
  final EnergySceneRenderer renderer;
  final EnergySceneSettings settings;
  final Animation<double> phase;
  final bool field, clockwise, showBody;
  final double extent;
  final Color fieldColor;
  final List<EnergyVortex> vortices;
  @override
  void paint(Canvas canvas, Size size) => renderer.paint(
    canvas,
    size,
    settings: settings,
    phase: phase.value,
    field: field,
    fieldColor: fieldColor,
    clockwise: clockwise,
    extent: extent,
    vortices: vortices,
    showBody: showBody,
  );
  @override
  bool shouldRepaint(covariant EnergyScenePainter old) => true;
}
