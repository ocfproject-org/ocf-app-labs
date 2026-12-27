// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:ocf_preview/android_update_transport.dart';
import 'package:ocf_preview/direct_release_selection.dart';
import 'package:ocf_preview/direct_update_notes.dart';

void main() {
  test('actual .23 public inventory/receipt and skipped .22 notes remain available to .21', () async {
    final rows = <Object?>[
      jsonDecode(
        File('test/fixtures/labs23-public-release.json').readAsStringSync(),
      ),
      jsonDecode(
        File('test/fixtures/labs22-public-release.json').readAsStringSync(),
      ),
      {
        'tag_name': 'v0.1.0-labs.21',
        'draft': false,
        'prerelease': true,
        'published_at': '2026-12-27T00:00:00Z',
        'body': File('test/fixtures/labs21-public-release-notes.txt')
            .readAsStringSync(),
      },
    ];
    final requests = <Uri>[];
    final checker = AndroidPreviewUpdateChecker(
      get: (uri, maxBytes, _) async {
        requests.add(uri);
        if (uri.host == 'api.github.com') {
          expect(uri.path, '/repos/ocfproject-org/ocf-app-labs/releases');
          return (
            status: 200,
            body: utf8.encode(jsonEncode(rows)),
            location: null,
            rateLimited: false,
          );
        }
        final tag = uri.pathSegments[4];
        expect(tag, anyOf('v0.1.0-labs.22', 'v0.1.0-labs.23'));
        expect(uri.pathSegments.last, 'OCF-ANDROID-LABS-UPDATE.json');
        final number = tag.split('.').last;
        final bytes = File(
          'test/fixtures/labs$number-public-update-receipt.json',
        ).readAsBytesSync();
        expect(bytes.length, maxBytes);
        return (status: 200, body: bytes, location: null, rateLimited: false);
      },
    );
    final offer = await checker.check((
      directDistribution: true,
      includePrereleases: true,
      platform: 'android',
      architecture: 'arm64-v8a',
      identity: androidLabsIdentity,
      signerSha256: historicalAndroidDirectSigner,
      build: 5021,
      system: 36,
    ));
    expect(offer?.asset.tag, 'v0.1.0-labs.23');
    expect(
      offer?.asset.sha256,
      'a7cbf168770a27eb17dc170082acd2eaa0a5598e23ac6ff7f1543cf41105e3a3',
    );
    final history = updateHistory(
      'v0.1.0-labs.23',
      '0.1.0-labs.21',
      offer!.changelog,
    );
    expect(history.complete, isTrue);
    expect(history.changes.map((chapter) => chapter.version), [
      '0.1.0-labs.23',
      '0.1.0-labs.22',
    ]);
    expect(
      history.changes.first.notes,
      contains('Update offers now show the substantive published changes'),
    );
    expect(
      history.changes.last.notes,
      contains('Guided Energy Ball practice now automatically expands'),
    );
    expect(
      history.changes.map((chapter) => chapter.notes).join('\n'),
      isNot(contains('Now Playing offers Guided Visualization')),
    );
    expect(requests, hasLength(3));
  });
}
