// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/android_update_transport.dart';
import 'package:ocf_preview/direct_release_selection.dart';
import 'package:ocf_preview/direct_update_notes.dart';
import 'package:ocf_preview/direct_update_preferences.dart';
import 'package:ocf_preview/direct_update_settings.dart';
import 'package:ocf_preview/l10n/app_localizations.dart';

const target = 'v0.1.0-labs.28';
const intermediate = 'v0.1.0-labs.27';
const installedVersion = '0.1.0-labs.26';
const candidateBodyPath = String.fromEnvironment('OCF_LABS28_TEST_BODY');

Map<String, dynamic> fixture(String file) =>
    (jsonDecode(File('test/fixtures/$file').readAsStringSync()) as Map)
        .cast<String, dynamic>();

// The target is a source-only .28 candidate, not a published or signed APK.
// In a historical-client rehearsal the exact local guarded candidate body
// can be provided explicitly. CI uses the same reviewed chapter assembled
// using the strict installed parser's exact supported grammar.
String candidateBody() {
  if (candidateBodyPath.isNotEmpty) {
    return File(candidateBodyPath).readAsStringSync();
  }
  final review = jsonDecode(File(
    'release-notes/labs-28-fullscreen-public-notes-reviewed-draft.json',
  ).readAsStringSync());
  final blocks = (review['blocks'] as List).cast<String>();
  final lines = ['# OCF Labs 0.1.0-labs.28', '', blocks.first];
  for (final block in blocks.skip(1)) {
    if (block.startsWith('• ')) {
      lines.add('- ${block.substring(2)}');
    } else {
      lines.addAll(['', '## $block']);
    }
  }
  lines.addAll(['', 'Source: ${'a' * 40}', '']);
  return lines.join('\n');
}

Map<String, Map<String, dynamic>> inventory(bool repaired) => {
  target: {
    'tag_name': target,
    'draft': false,
    'prerelease': true,
    'published_at': '2026-12-28T00:00:00Z',
    'body': candidateBody(),
  },
  intermediate: fixture(repaired
      ? 'labs27-public-release-live-repaired.json'
      : 'labs27-public-release-original.json'),
  'v0.1.0-labs.26': fixture('labs26-public-release.json'),
};

final installed = (
  directDistribution: true,
  includePrereleases: true,
  platform: 'android',
  architecture: 'arm64-v8a',
  identity: androidLabsIdentity,
  signerSha256: historicalAndroidDirectSigner,
  build: 5026,
  system: 36,
);
final sourceOnlyAsset = (
  tag: target,
  file: 'ocf-labs_0.1.0-labs.28_android_arm64.apk',
  platform: 'android',
  architecture: 'arm64-v8a',
  identity: androidLabsIdentity,
  signerSha256: historicalAndroidDirectSigner,
  sha256: 'a' * 64,
  bytes: 1000,
  build: 5028,
  minimumSystem: 24,
  prerelease: true,
);
class _Prefs implements DirectUpdatePreferenceStore {
  @override
  Future<DirectUpdatePreferences> load() async =>
      (automaticallyCheck: false, showNotifications: false);
  @override
  Future<void> set(DirectUpdatePreference preference, bool value) async {}
}
final claims28 = [
  'Fullscreen visual practice controls fade',
  'accessible viewer titles use localized practice names',
  'Future Labs update offers require exact reviewed public notes',
  'Offline 3D features still include the model data they need',
];
final claims27 = [
  'Opal 3D figures and lightweight illustrations',
  'Four distinct playback-driven preparation animations',
  'Energy Conversion Box shows localized names',
  'Compact live audio mixer',
];

void main() {
  test('installed .26 to source-only .28 retains actual live .27 intermediate claims', () {
    final positive = publishedLabsReleaseHistory(target, inventory(true), {});
    expect(positive, isNotNull);
    final full = updateHistory(target, installedVersion, positive);
    expect(full.complete, isTrue);
    expect(full.changes.map((c) => c.version), ['0.1.0-labs.28', '0.1.0-labs.27']);
    for (final claim in claims28) {
      expect(full.changes.first.notes, contains(claim));
    }
    for (final claim in claims27) {
      expect(full.changes.last.notes, contains(claim));
    }
    expect(full.changes.map((c) => c.notes).join('\n'), isNot(contains(
      'Visual practice audio settings now offer a separate optional background ambience layer')));

    final negative = publishedLabsReleaseHistory(target, inventory(false), {});
    // Invalid intermediate chapter must not suppress the valid target.
    expect(negative, isNotNull);
    final incomplete = updateHistory(target, installedVersion, negative);
    expect(incomplete.complete, isFalse);
    expect(incomplete.changes.map((c) => c.version), ['0.1.0-labs.28']);
    for (final claim in claims28) {
      expect(incomplete.changes.single.notes, contains(claim));
    }
  });

  testWidgets('actual narrow updater dialog shows both chapters or honest incomplete warning', (tester) async {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final copy = lookupAppLocalizations(const Locale('en'));
    for (final repaired in [true, false]) {
      final history = publishedLabsReleaseHistory(target, inventory(repaired), {});
      await tester.pumpWidget(MaterialApp(
        key: UniqueKey(),
        locale: const Locale('en'),
        localizationsDelegates: const [
          AppLocalizations.delegate, ...GlobalMaterialLocalizations.delegates,
        ],
        supportedLocales: AppLocalizations.supportedLocales,
        home: Scaffold(body: ListView(children: [
          DirectUpdateSettings(
            installed: installed, installedVersion: installedVersion,
            preferences: _Prefs(),
            check: () async => (asset: sourceOnlyAsset, changelog: history),
            openLink: (_) async => true, showAutomaticControls: false,
          ),
        ])),
      ));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Check now'));
      await tester.pumpAndSettle();
      final dialog = find.byType(AlertDialog);
      expect(dialog, findsOneWidget);
      Finder inDialog(Finder matching) => find.descendant(of: dialog, matching: matching);
      for (final claim in claims28) {
        expect(inDialog(find.textContaining(claim)), findsOneWidget);
      }
      if (repaired) {
        expect(inDialog(find.text(copy.directUpdateChangesSince(installedVersion))), findsOneWidget);
        expect(inDialog(find.text(copy.directUpdateHistoryIncomplete)), findsNothing);
        for (final claim in claims27) {
          expect(inDialog(find.textContaining(claim)), findsOneWidget);
        }
      } else {
        expect(inDialog(find.text(copy.directUpdateHistoryIncomplete)), findsOneWidget);
        expect(inDialog(find.text(copy.directUpdateNotesMissing)), findsNothing);
        for (final claim in claims27) {
          expect(inDialog(find.textContaining(claim)), findsNothing);
        }
      }
      expect(tester.takeException(), isNull);
    }
  });
}
