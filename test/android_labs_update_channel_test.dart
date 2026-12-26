// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/direct_update_preferences.dart';
import 'package:ocf_preview/direct_update_settings.dart';
import 'package:ocf_preview/l10n/app_localizations.dart';
import 'package:ocf_preview/android_update_inventory.dart';
import 'package:ocf_preview/android_update_transport.dart';
import 'package:ocf_preview/direct_release_selection.dart';
import 'package:ocf_preview/direct_update_notes.dart';
import 'package:ocf_preview/installed_android_preview.dart';
import 'package:ocf_preview/local_preview_installer.dart';
import 'package:ocf_preview/preview_apk_preparation.dart';

const tag = 'v0.1.0-labs.14';
const file = 'ocf-labs_0.1.0-labs.14_android_arm64.apk';
const repository = 'https://github.com/ocfproject-org/ocf-app-labs/releases';
final bytes = [12, 34, 56, 78];
final hash = sha256.convert(bytes).toString();
final device = <Object?, Object?>{
  'updateChannel': 'github-labs',
  'identity': androidLabsIdentity,
  'signerSha256': historicalAndroidDirectSigner,
  'version': '0.1.0-labs.13',
  'abi': 'arm64-v8a',
  'build': 5013,
  'minimumSdk': 24,
  'systemSdk': 36,
};
final installed = parseInstalledAndroidPreview(device)!.channel;
final preview = parseInstalledAndroidPreview(
  {
    ...device,
    'identity': 'org.ocfproject.ocf.preview',
    'version': '0.1.0-alpha.288',
    'build': 288,
  }..remove('updateChannel'),
)!.channel;

Map<String, Object?> entry({Map<String, Object?> edits = const {}}) => {
  'file': file,
  'package': androidLabsIdentity,
  'abi': 'arm64-v8a',
  'build': 5014,
  'minimumSdk': 24,
  'signerSha256': historicalAndroidDirectSigner,
  'bytes': bytes.length,
  'sha256': hash,
  ...edits,
};

List<int> receipt({
  Map<String, Object?> edits = const {},
  Map<String, Object?> row = const {},
}) => utf8.encode(
  jsonEncode({
    'schema': 1,
    'channel': 'github-labs',
    'source': 'c' * 40,
    'tag': tag,
    'assets': [entry(edits: row)],
    ...edits,
  }),
);

Map<String, Object?> asset(
  String name,
  int size,
  String digest, {
  String root = repository,
}) => {
  'name': name,
  'state': 'uploaded',
  'size': size,
  'digest': 'sha256:$digest',
  'browser_download_url': '$root/download/$tag/$name',
};

Map<String, Object?> release(
  List<int> body, {
  Map<String, Object?> edit = const {},
  String root = repository,
}) => {
  'draft': false,
  'prerelease': true,
  'published_at': '2026-12-26T00:00:00Z',
  'tag_name': tag,
  'assets': [
    asset(file, bytes.length, hash, root: root),
    asset(
      androidLabsUpdateReceiptName,
      body.length,
      sha256.convert(body).toString(),
      root: root,
    ),
  ],
  ...edit,
};
List<int> inventory(List<Object?> releases) =>
    utf8.encode(jsonEncode(releases));

DirectReleaseAsset? candidate(List<int> receiptBytes) {
  final records = parseAndroidUpdateReleases(
    inventory([release(receiptBytes)]),
    installed,
  );
  return records.isEmpty
      ? null
      : verifyAndroidUpdateReceipt(records.single, receiptBytes, installed);
}

void main() {
  test('real native marker, identity, exact code and pinned signer mandatory; old .12 disabled', () {
    expect(supportsAndroidLabsUpdates(installed), isTrue);
    expect(supportsAndroidPreviewUpdates(installed), isFalse);
    expect(
      parseInstalledAndroidPreview({...device}..remove('updateChannel')),
      isNull,
    );
    for (final bad in [
      {'identity': 'org.ocfproject.ocf.preview'},
      {'identity': 'org.ocfproject.ocf'},
      {'signerSha256': 'a' * 64},
      {'version': '0.1.0-alpha.289'},
      {'build': 13},
      {'build': 5012},
      {'version': '0.1.0-labs.013'},
      {'updateChannel': 'private-labs'},
      {'abi': 'armeabi-v7a'},
    ]) {
      expect(parseInstalledAndroidPreview({...device, ...bad}), isNull);
    }
    expect(
      parseInstalledAndroidPreview(
        {...device, 'version': '0.1.0-labs.12', 'build': 5012}
          ..remove('updateChannel'),
      ),
      isNull,
    );
  });

  test('Labs only sees exact prerelease, canonical dedicated repository and signed receipt', () {
    final body = receipt();
    final valid = release(body);
    expect(parseAndroidUpdateReleases(inventory([valid]), preview), isEmpty);
    for (final bad in [
      release(body, edit: {'prerelease': false}),
      release(body, edit: {'draft': true}),
      release(body, edit: {'tag_name': 'v0.1.0-alpha.999999'}),
      release(body, root: 'https://github.com/ocfproject-org/ocf-app/releases'),
      release(body, root: 'https://github.com/evil/fake/releases'),
      release(
        body,
        edit: {
          'assets': [
            asset(file, bytes.length, hash),
            asset(
              androidUpdateReceiptName,
              body.length,
              sha256.convert(body).toString(),
            ),
          ],
        },
      ),
    ]) {
      expect(parseAndroidUpdateReleases(inventory([bad]), installed), isEmpty);
    }
    expect(
      parseAndroidUpdateReleases(inventory([valid, valid]), installed),
      isEmpty,
    );
    final result = candidate(body)!;
    expect(result.build, 5014);
    expect(directReleasePage(result).toString(), '$repository/tag/$tag');
    expect(
      androidPreviewReleaseApkUri(result, installed).toString(),
      '$repository/download/$tag/$file',
    );
    expect(androidPreviewReleaseApkUri(result, preview), isNull);
  });

  test('wrong channel, package, signer, bytes, SHA, ABI, SDK, rollback and tag/code mismatch fail closed', () {
    for (final edit in [
      {'package': 'org.ocfproject.ocf.preview'},
      {'package': 'org.ocfproject.ocf'},
      {'signerSha256': 'd' * 64},
      {'bytes': 3},
      {'sha256': 'b' * 64},
      {'abi': 'x86_64'},
      {'minimumSdk': 37},
      {'minimumSdk': 0},
      {'build': 5013},
      {'build': 5015},
      {'build': 5014.0},
      {'file': 'ocf-preview_0.1.0-alpha.289_android_arm64.apk'},
    ]) {
      expect(candidate(receipt(row: edit)), isNull, reason: edit.keys.first);
    }
    for (final edit in [
      {'channel': 'github-preview'},
      {'channel': null},
      {'schema': 2},
      {'source': 'not-a-source'},
      {'tag': 'v0.1.0-labs.15'},
    ]) {
      expect(candidate(receipt(edits: edit)), isNull, reason: edit.keys.first);
    }
    final body = receipt();
    final record = parseAndroidUpdateReleases(
      inventory([release(body)]),
      installed,
    ).single;
    expect(
      verifyAndroidUpdateReceipt(record, [...body, 32], installed),
      isNull,
    );
  });

  test('dedicated metadata endpoint ignores normal entries and exposes version-bound Labs notes', () async {
    final body = receipt();
    final requests = <Uri>[];
    final valid = release(
      body,
      edit: {
        'body':
            '# OCF Labs 0.1.0-labs.14\n\nExperimental Labs. Use regular OCF Preview for normal use.\n\n## New features\n- More visual options.\n\nSource: ${'c' * 40}\n',
      },
    );
    final checker = AndroidPreviewUpdateChecker(
      get: (uri, _, _) async {
        requests.add(uri);
        if (uri.host == 'api.github.com') {
          expect(uri.path, '/repos/ocfproject-org/ocf-app-labs/releases');
          return (
            status: 200,
            body: inventory([
              {'tag_name': 'v0.1.0-alpha.99999'},
              valid,
            ]),
            location: null,
            rateLimited: false,
          );
        }
        expect(
          uri.toString(),
          '$repository/download/$tag/$androidLabsUpdateReceiptName',
        );
        return (status: 200, body: body, location: null, rateLimited: false);
      },
    );
    final offer = await checker.check(installed);
    expect(offer?.asset.build, 5014);
    expect(
      exactDirectUpdateNotes(tag, offer!.changelog!),
      contains('More visual options.'),
    );
    expect(requests, hasLength(2));
  });

  testWidgets(
    'localized Labs warning, recommended Preview and exact Labs links at narrow width',
    (tester) async {
      tester.view.physicalSize = const Size(360, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final opened = <Uri>[];
      final offer = candidate(receipt())!;
      for (final locale in [
        const Locale('en'),
        const Locale('es'),
        const Locale('fr'),
        const Locale('pt', 'BR'),
      ]) {
        final copy = lookupAppLocalizations(locale);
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
              body: ListView(
                children: [
                  DirectUpdateSettings(
                    installed: installed,
                    preferences: _Preferences(),
                    showAutomaticControls: false,
                    check: () async => (asset: offer, changelog: null),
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
        expect(find.text(copy.labsUpdateWarning), findsOneWidget);
        await tester.tap(find.text(copy.labsUpdatePreview));
        await tester.pumpAndSettle();
        expect(
          opened.last.toString(),
          'https://github.com/ocfproject-org/ocf-app/releases',
        );
        await tester.tap(find.text(copy.directUpdateCheck));
        await tester.pumpAndSettle();
        expect(find.text(copy.labsUpdateWarning), findsWidgets);
        await tester.ensureVisible(find.text(copy.directUpdateReleaseHistory));
        await tester.tap(find.text(copy.directUpdateReleaseHistory));
        await tester.pumpAndSettle();
        expect(opened.last.toString(), repository);
        await tester.tap(
          find.text(copy.directUpdateAvailable('0.1.0-labs.14')),
        );
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text(copy.directUpdateRelease));
        await tester.tap(find.text(copy.directUpdateRelease));
        await tester.pumpAndSettle();
        expect(opened.last.toString(), '$repository/tag/$tag');
        expect(tester.takeException(), isNull);
      }
    },
  );

  test('manual Files fallback preserves explicit consent and exact Labs package gating', () async {
    final root = await Directory.systemTemp.createTemp('ocf-labs-updater-');
    addTearDown(() => root.delete(recursive: true));
    final offer = candidate(receipt())!;
    var fetches = 0, verified = 0, saved = 0;
    final preparation = PreviewApkPreparation(
      installed: installed,
      stagingRoot: () async => root,
      verifyArchive: (_, asset) async {
        expect(asset, offer);
        verified++;
        return true;
      },
      open: (url, _) async {
        expect(url.toString(), '$repository/download/$tag/$file');
        fetches++;
        return (
          status: 200,
          location: null,
          length: bytes.length,
          bytes: Stream.value(bytes),
          close: () {},
        );
      },
    );
    final flow = LocalPreviewInstaller.withOperations(
      installed,
      sourceStatus: () async => 'sourceNotAllowed',
      prepare: (_, asset, {cancel, onProgress}) =>
          preparation.prepare(asset, cancel: cancel, onProgress: onProgress),
      handoff: (_, _) async =>
          throw StateError('Denied/manual fallback cannot invoke install'),
      save: (stage, asset) async {
        expect(verified, 1);
        expect(asset, offer);
        expect(
          await File('${root.path}/$stage/payload.apk').readAsBytes(),
          bytes,
        );
        saved++;
        return 'saved';
      },
      cancelHandoff: (_) async {},
    );
    expect(
      await flow.prepareAndHandoff(offer),
      PreviewInstallOutcome.sourceNotAllowed,
    );
    expect((fetches, verified, saved), (0, 0, 0));
    expect(
      await flow.prepareAndSave(offer),
      PreviewInstallOutcome.savedForManualInstall,
    );
    expect((fetches, verified, saved), (1, 1, 1));
    expect(await root.list().toList(), isEmpty);
  });
}

class _Preferences implements DirectUpdatePreferenceStore {
  @override
  Future<DirectUpdatePreferences> load() async =>
      (automaticallyCheck: false, showNotifications: false);
  @override
  Future<void> set(DirectUpdatePreference preference, bool value) async {}
}
