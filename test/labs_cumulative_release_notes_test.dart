// SPDX-License-Identifier: Apache-2.0
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/android_update_transport.dart';
import 'package:ocf_preview/direct_update_notes.dart';
import 'package:ocf_preview/direct_update_settings.dart';
import 'package:ocf_preview/direct_update_preferences.dart';
import 'package:ocf_preview/direct_release_selection.dart';

import 'package:ocf_preview/update_notes_view.dart';
import 'package:ocf_preview/l10n/app_localizations.dart';

Map<String, dynamic> row(String body) => {
  'draft': false,
  'prerelease': true,
  'published_at': '2026-12-27T00:00:00Z',
  'body': body,
};
Map<String, Map<String, dynamic>> inventory() => {
  'v0.1.0-labs.21': row(
    File('test/fixtures/labs21-public-release-notes.txt').readAsStringSync(),
  ),
  'v0.1.0-labs.20': row(
    File('test/fixtures/labs20-public-release-notes.txt').readAsStringSync(),
  ),
  'v0.1.0-labs.16': row(
    '# OCF Labs 0.1.0-labs.16\n\nExperimental Labs. Use regular OCF Preview for normal use.\n\n## Fixes\n- Already installed.\n\nSource: ${'a' * 40}\n',
  ),
  'v0.1.0-labs.22': row(
    '# OCF Labs 0.1.0-labs.22\n\nExperimental Labs. Use regular OCF Preview for normal use.\n\n## Fixes\n- Future notes.\n\nSource: ${'a' * 40}\n',
  ),
  'v0.1.0-alpha.338': row('Ordinary Alpha notes'),
};

class _Prefs implements DirectUpdatePreferenceStore {
  @override
  Future<DirectUpdatePreferences> load() async =>
      (automaticallyCheck: false, showNotifications: false);
  @override
  Future<void> set(DirectUpdatePreference preference, bool value) async {}
}

void main() {
  test(
    'actual .21 and .20 release notes survive long bullets and body variants',
    () {
      final history = publishedLabsReleaseHistory(
        'v0.1.0-labs.21',
        inventory(),
        {},
      );
      expect(history, isNotNull);
      final selected = updateHistory(
        'v0.1.0-labs.21',
        '0.1.0-labs.16',
        history,
      );
      expect(selected.complete, isTrue);
      expect(selected.changes.map((entry) => entry.version), [
        '0.1.0-labs.21',
        '0.1.0-labs.20',
      ]);
      expect(history, contains('Now Playing offers Guided Visualization'));
      expect(history, contains('Hinged 3D Energy Conversion Box'));
      expect(history, isNot(contains('Future notes')));
      expect(history, isNot(contains('Ordinary Alpha notes')));
      expect(history, isNot(contains('Install or update the signed ARM64')));
    },
  );
  test(
    'invalid or duplicate prior chapters mark incomplete; invalid target fails',
    () {
      final data = inventory();
      data['v0.1.0-labs.20'] = row('Invalid unrelated notes');
      final history = publishedLabsReleaseHistory('v0.1.0-labs.21', data, {});
      expect(
        updateHistory('v0.1.0-labs.21', '0.1.0-labs.16', history).complete,
        isFalse,
      );
      expect(
        publishedLabsReleaseHistory('v0.1.0-labs.21', data, {'v0.1.0-labs.21'}),
        isNull,
      );
    },
  );
  testWidgets(
    'real Labs Settings manual update shows complete skipped public chapters',
    (tester) async {
      tester.view.physicalSize = const Size(360, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final history = publishedLabsReleaseHistory(
        'v0.1.0-labs.21',
        inventory(),
        {},
      );
      final installed = (
        directDistribution: true,
        includePrereleases: true,
        platform: 'android',
        architecture: 'arm64-v8a',
        identity: androidLabsIdentity,
        signerSha256: historicalAndroidDirectSigner,
        build: 5016,
        system: 36,
      );
      final asset = (
        tag: 'v0.1.0-labs.21',
        file: 'ocf-labs_0.1.0-labs.21_android_arm64.apk',
        platform: 'android',
        architecture: 'arm64-v8a',
        identity: androidLabsIdentity,
        signerSha256: historicalAndroidDirectSigner,
        sha256: 'a' * 64,
        bytes: 1000,
        build: 5021,
        minimumSystem: 24,
        prerelease: true,
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ListView(
              children: [
                DirectUpdateSettings(
                  installed: installed,
                  installedVersion: '0.1.0-labs.16',
                  preferences: _Prefs(),
                  check: () async => (asset: asset, changelog: history),
                  openLink: (_) async => true,
                  showAutomaticControls: false,
                ),
              ],
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Check now'));
      await tester.pumpAndSettle();
      expect(find.text('Changes since 0.1.0-labs.16'), findsOneWidget);
      expect(
        find.textContaining('Now Playing offers Guided Visualization'),
        findsOneWidget,
      );
      expect(
        find.textContaining('Hinged 3D Energy Conversion Box'),
        findsOneWidget,
      );
      expect(find.textContaining('Already installed.'), findsNothing);
      expect(find.text('Release history on GitHub'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'render real skipped Labs notes and localized headings at narrow width',
    (tester) async {
      tester.view.physicalSize = const Size(360, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final history = publishedLabsReleaseHistory(
        'v0.1.0-labs.21',
        inventory(),
        {},
      );
      for (final locale in [
        const Locale('en'),
        const Locale('es'),
        const Locale('fr'),
        const Locale('pt', 'BR'),
      ]) {
        await tester.pumpWidget(
          MaterialApp(
            key: UniqueKey(),
            locale: locale,
            localizationsDelegates: const [
              AppLocalizations.delegate,
              ...GlobalMaterialLocalizations.delegates,
            ],
            supportedLocales: AppLocalizations.supportedLocales,
            home: Scaffold(
              body: SingleChildScrollView(
                child: UpdateNotesView(
                  targetTag: 'v0.1.0-labs.21',
                  installedVersion: '0.1.0-labs.16',
                  changelog: history,
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        final copy = lookupAppLocalizations(locale);
        expect(
          find.text(copy.directUpdateChangesSince('0.1.0-labs.16')),
          findsOneWidget,
        );
        expect(
          find.textContaining('Now Playing offers Guided Visualization'),
          findsOneWidget,
        );
        expect(
          find.textContaining('Hinged 3D Energy Conversion Box'),
          findsOneWidget,
        );
        expect(find.textContaining('Already installed.'), findsNothing);
        expect(tester.takeException(), isNull);
      }
    },
  );
}
