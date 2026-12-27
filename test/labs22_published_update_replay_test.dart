// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/android_update_transport.dart';
import 'package:ocf_preview/direct_update_notes.dart';
import 'package:ocf_preview/direct_update_preferences.dart';
import 'package:ocf_preview/direct_update_settings.dart';
import 'package:ocf_preview/direct_release_selection.dart';

const installed = (
  directDistribution: true,
  includePrereleases: true,
  platform: 'android',
  architecture: 'arm64-v8a',
  identity: androidLabsIdentity,
  signerSha256: historicalAndroidDirectSigner,
  build: 5020,
  system: 36,
);
const repository = 'https://github.com/ocfproject-org/ocf-app-labs/releases';
const target = 'v0.1.0-labs.22';

Map<String, dynamic> published22() => jsonDecode(
  File('test/fixtures/labs22-public-release.json').readAsStringSync(),
) as Map<String, dynamic>;
Map<String, dynamic> historic(int number) => {
  'tag_name': 'v0.1.0-labs.$number',
  'draft': false,
  'prerelease': true,
  'published_at': '2026-12-27T00:00:00Z',
  'body': File('test/fixtures/labs${number}-public-release-notes.txt')
      .readAsStringSync(),
};
final receipt = File('test/fixtures/labs22-public-update-receipt.json')
    .readAsBytesSync();

AndroidPreviewUpdateChecker checker(List<Uri> requests) =>
    AndroidPreviewUpdateChecker(
      get: (uri, maxBytes, _) async {
        requests.add(uri);
        if (uri.host == 'api.github.com') {
          expect(uri.path, '/repos/ocfproject-org/ocf-app-labs/releases');
          final rows = [
            published22(),
            historic(21),
            historic(20),
            {
              'tag_name': 'v0.1.0-labs.23',
              'draft': true,
              'prerelease': true,
              'published_at': '2026-12-27T20:00:00Z',
              'body': 'Future draft, not part of .22.',
            },
          ];
          return (
            status: 200,
            body: utf8.encode(jsonEncode(rows)),
            location: null,
            rateLimited: false,
          );
        }
        expect(
          uri.toString(),
          '$repository/download/$target/OCF-ANDROID-LABS-UPDATE.json',
        );
        expect(maxBytes, receipt.length);
        return (status: 200, body: receipt, location: null, rateLimited: false);
      },
    );

class _Prefs implements DirectUpdatePreferenceStore {
  @override
  Future<DirectUpdatePreferences> load() async =>
      (automaticallyCheck: false, showNotifications: false);
  @override
  Future<void> set(DirectUpdatePreference preference, bool enabled) async {}
}

void main() {
  test('actual published .22 inventory and receipt admit exact artifact and cumulative .21/.22 history', () async {
    final requests = <Uri>[];
    final offer = await checker(requests).check(installed);
    expect(offer, isNotNull);
    expect(offer!.asset.tag, target);
    expect(offer.asset.build, 5022);
    expect(
      offer.asset.sha256,
      '762780d2fb39b40f348dddd12419382dd8fdfa4660c844a3eece7f65093e96d2',
    );
    expect(offer.asset.bytes, 64322161);
    final history = updateHistory(target, '0.1.0-labs.20', offer.changelog);
    expect(history.complete, isTrue);
    expect(history.changes.map((chapter) => chapter.version), [
      '0.1.0-labs.22',
      '0.1.0-labs.21',
    ]);
    expect(
      history.changes.first.notes,
      contains('Guided Energy Ball practice now automatically expands'),
    );
    expect(
      history.changes.last.notes,
      contains('Now Playing offers Guided Visualization'),
    );
    expect(
      offer.changelog,
      isNot(contains('Install or update the signed ARM64')),
    );
    expect(offer.changelog, isNot(contains('Future draft')));
    expect(requests, hasLength(2));
  });

  testWidgets(
    'actual .22 release offer appears through installed .20 Labs Settings with useful skipped notes and exact links',
    (tester) async {
      tester.view.physicalSize = const Size(360, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final opened = <Uri>[];
      final requests = <Uri>[];
      final updateChecker = checker(requests);
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ListView(
              children: [
                DirectUpdateSettings(
                  installed: installed,
                  installedVersion: '0.1.0-labs.20',
                  preferences: _Prefs(),
                  showAutomaticControls: false,
                  check: () => updateChecker.check(installed),
                  openLink: (uri) async {
                    opened.add(uri);
                    return true;
                  },
                ),
              ],
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Check now'));
      await tester.pumpAndSettle();
      expect(find.text('Changes since 0.1.0-labs.20'), findsOneWidget);
      expect(
        find.textContaining(
          'Guided Energy Ball practice now automatically expands',
        ),
        findsOneWidget,
      );
      expect(
        find.textContaining('Now Playing offers Guided Visualization'),
        findsOneWidget,
      );
      expect(
        find.textContaining('Hinged 3D Energy Conversion Box'),
        findsNothing,
      );
      expect(find.textContaining('Future draft'), findsNothing);
      await tester.ensureVisible(find.text('Release history on GitHub'));
      await tester.tap(find.text('Release history on GitHub'));
      await tester.pumpAndSettle();
      expect(opened.single.toString(), repository);
      await tester.tap(find.text('Update 0.1.0-labs.22 is available'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Open GitHub release'));
      await tester.tap(find.text('Open GitHub release'));
      await tester.pumpAndSettle();
      expect(opened.last.toString(), '$repository/tag/$target');
      expect(tester.takeException(), isNull);
    },
  );
}
