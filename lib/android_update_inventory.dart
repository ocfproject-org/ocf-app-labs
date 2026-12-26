// SPDX-License-Identifier: Apache-2.0

import 'dart:convert';

import 'package:crypto/crypto.dart';

import 'direct_release_selection.dart';

const _identity = 'org.ocfproject.ocf.preview';
const _root = 'https://github.com/ocfproject-org/ocf-app/releases';
const _labsRoot = 'https://github.com/$labsReleaseRepository/releases';
const androidLabsUpdateReceiptName = 'OCF-ANDROID-LABS-UPDATE.json';
const androidLabsReleaseInventoryUrl =
    'https://api.github.com/repos/$labsReleaseRepository/releases?per_page=20';
const androidUpdateReceiptName = 'OCF-ANDROID-PREVIEW-UPDATE.json';
const androidReleaseInventoryUrl =
    'https://api.github.com/repos/ocfproject-org/ocf-app/releases?per_page=20';
const androidInventoryMaxBytes = 512 * 1024;
const androidReceiptMaxBytes = 16 * 1024;
const _apkMaxBytes = 512 * 1024 * 1024;
const _architectures = {'arm64-v8a': 'arm64', 'x86_64': 'x64'};
final _tag = RegExp(r'^v\d{1,8}\.\d{1,8}\.\d{1,8}-alpha\.\d{1,8}$');
final _hash = RegExp(r'^[a-f0-9]{64}$');

typedef AndroidUpdateAsset = ({Uri uri, int bytes, String sha256});
typedef AndroidUpdateRelease = ({
  String tag,
  AndroidUpdateAsset apk,
  AndroidUpdateAsset receipt,
});

bool supportsAndroidPreviewUpdates(InstalledDirectChannel installed) =>
    installed.directDistribution &&
    installed.includePrereleases &&
    installed.platform == 'android' &&
    installed.identity == _identity &&
    _architectures.containsKey(installed.architecture) &&
    _hash.hasMatch(installed.signerSha256);

bool isAndroidLabs(InstalledDirectChannel installed) =>
    installed.identity == androidLabsIdentity;

// Labs is intentionally opted in only by a real native package assertion.
// The historical signer is shared with Preview; package+build+channel isolate it.
bool supportsAndroidLabsUpdates(InstalledDirectChannel installed) =>
    installed.directDistribution &&
    installed.includePrereleases &&
    installed.platform == 'android' &&
    isAndroidLabs(installed) &&
    installed.signerSha256 == historicalAndroidDirectSigner &&
    installed.build > 5000 &&
    installed.build <= 1000004999 &&
    _architectures.containsKey(installed.architecture);

bool supportsAndroidDirectUpdates(InstalledDirectChannel installed) =>
    supportsAndroidPreviewUpdates(installed) || supportsAndroidLabsUpdates(installed);

String androidInventoryUrl(InstalledDirectChannel installed) =>
    isAndroidLabs(installed) ? androidLabsReleaseInventoryUrl : androidReleaseInventoryUrl;

bool _channelTag(String tag, InstalledDirectChannel installed) =>
    isAndroidLabs(installed) ? labsBuildForTag(tag) != null : _tag.hasMatch(tag);

String _receiptName(InstalledDirectChannel installed) =>
    isAndroidLabs(installed) ? androidLabsUpdateReceiptName : androidUpdateReceiptName;

Object? _decode(List<int> bytes) {
  try {
    return jsonDecode(utf8.decode(bytes));
  } on FormatException {
    return null;
  }
}

String _name(String tag, InstalledDirectChannel installed) =>
    'ocf-${isAndroidLabs(installed) ? 'labs' : 'preview'}_${tag.substring(1)}_android_${_architectures[installed.architecture]}.apk';

Uri _url(String tag, String file, InstalledDirectChannel installed) =>
    Uri.parse('${isAndroidLabs(installed) ? _labsRoot : _root}/download/$tag/$file');

/// Exact immutable APK locator for an already verified eligible offer.
Uri? androidPreviewReleaseApkUri(
  DirectReleaseAsset selected,
  InstalledDirectChannel installed,
) {
  if (!supportsAndroidDirectUpdates(installed) ||
      !_channelTag(selected.tag, installed) ||
      selected.file != _name(selected.tag, installed) ||
      selected.bytes > _apkMaxBytes ||
      selected.build > 2100000000 ||
      selected.minimumSystem > 1000 ||
      newerDirectRelease(installed, [selected]) == null) {
    return null;
  }
  return _url(selected.tag, selected.file, installed);
}

AndroidUpdateAsset? _asset(
  List<Object?> entries,
  String tag,
  String file,
  int maxBytes,
  InstalledDirectChannel installed,
) {
  final url = _url(tag, file, installed);
  final matches = entries.whereType<Map<String, dynamic>>().where(
    (entry) => entry['name'] == file,
  );
  if (matches.length != 1) return null;
  final entry = matches.single;
  final digest = entry['digest'];
  final bytes = entry['size'];
  if (entry['browser_download_url'] != url.toString() ||
      entry['state'] != 'uploaded' ||
      digest is! String ||
      !digest.startsWith('sha256:') ||
      !_hash.hasMatch(digest.substring(7)) ||
      bytes is! int ||
      bytes <= 0 ||
      bytes > maxBytes) {
    return null;
  }
  return (uri: url, bytes: bytes, sha256: digest.substring(7));
}

/// Parse a bounded public response. No APK/receipt pair means no candidate.
List<AndroidUpdateRelease> parseAndroidUpdateReleases(
  List<int> response,
  InstalledDirectChannel installed,
) {
  if (!supportsAndroidDirectUpdates(installed) ||
      response.length > androidInventoryMaxBytes) {
    return const [];
  }
  final list = _decode(response);
  if (list is! List<Object?> || list.length > 20) return const [];
  final matches = <AndroidUpdateRelease>[];
  final seen = <String>{};
  final duplicates = <String>{};
  for (final release in list.whereType<Map<String, dynamic>>()) {
    final tag = release['tag_name'];
    if (tag is! String || !_channelTag(tag, installed)) continue;
    if (!seen.add(tag)) duplicates.add(tag);
    final assets = release['assets'];
    final published = release['published_at'];
    if (release['draft'] != false ||
        release['prerelease'] is! bool ||
        (isAndroidLabs(installed) && release['prerelease'] != true) ||
        published is! String ||
        DateTime.tryParse(published) == null ||
        assets is! List<Object?> ||
        assets.length > 64) {
      continue;
    }
    final apk = _asset(
      assets,
      tag,
      _name(tag, installed),
      _apkMaxBytes,
      installed,
    );
    final receipt = _asset(
      assets,
      tag,
      _receiptName(installed),
      androidReceiptMaxBytes,
      installed,
    );
    if (apk != null && receipt != null) {
      matches.add((tag: tag, apk: apk, receipt: receipt));
    }
  }
  return List.unmodifiable(
    matches.where((release) => !duplicates.contains(release.tag)),
  );
}

/// An inventory receipt is not an APK signature. Combine validated candidates
/// with [newerDirectRelease], and independently verify any downloaded APK
/// before a future installer handoff.
DirectReleaseAsset? verifyAndroidUpdateReceipt(
  AndroidUpdateRelease release,
  List<int> response,
  InstalledDirectChannel installed,
) {
  if (!supportsAndroidDirectUpdates(installed) ||
      !_channelTag(release.tag, installed) ||
      response.length > androidReceiptMaxBytes ||
      response.length != release.receipt.bytes ||
      sha256.convert(response).toString() != release.receipt.sha256 ||
      release.receipt.uri != _url(release.tag, _receiptName(installed), installed)) {
    return null;
  }
  final root = _decode(response);
  if (root is! Map<String, dynamic> ||
      root['schema'] is! int ||
      root['schema'] != 1 ||
      root['tag'] != release.tag ||
      (isAndroidLabs(installed) &&
          (root['channel'] != 'github-labs' || root['source'] is! String ||
              !RegExp(r'^[a-f0-9]{40}$').hasMatch(root['source'] as String))) ||
      (!isAndroidLabs(installed) && root['channel'] == 'github-labs')) {
    return null;
  }
  final entries = root['assets'];
  if (entries is! List<Object?> ||
      entries.isEmpty ||
      entries.length > _architectures.length) {
    return null;
  }
  final byAbi = <String, Map<String, dynamic>>{};
  for (final entry in entries) {
    if (entry is! Map<String, dynamic>) return null;
    final abi = entry['abi'];
    if (abi is! String ||
        !_architectures.containsKey(abi) ||
        byAbi.containsKey(abi)) {
      return null;
    }
    if (isAndroidLabs(installed)) {
      if (entry['file'] != 'ocf-labs_${release.tag.substring(1)}_android_${_architectures[abi]}.apk' ||
          entry['package'] != androidLabsIdentity ||
          entry['signerSha256'] != historicalAndroidDirectSigner ||
          entry['build'] is! int ||
          entry['build'] != labsBuildForTag(release.tag) ||
          entry['bytes'] is! int || (entry['bytes'] as int) <= 0 ||
          (entry['bytes'] as int) > _apkMaxBytes ||
          entry['minimumSdk'] is! int || (entry['minimumSdk'] as int) <= 0 ||
          (entry['minimumSdk'] as int) > 1000 ||
          entry['sha256'] is! String || !_hash.hasMatch(entry['sha256'] as String)) {
        return null;
      }
    }
    byAbi[abi] = entry;
  }
  final entry = byAbi[installed.architecture];
  if (entry == null) return null;
  final file = _name(release.tag, installed);
  final build = entry['build'];
  final minimum = entry['minimumSdk'];
  if (release.apk.uri != _url(release.tag, file, installed) ||
      release.apk.bytes > _apkMaxBytes ||
      entry['file'] != file ||
      entry['package'] != installed.identity ||
      entry['signerSha256'] != installed.signerSha256 ||
      entry['bytes'] is! int ||
      entry['bytes'] != release.apk.bytes ||
      entry['sha256'] != release.apk.sha256 ||
      build is! int ||
      build > 2100000000 ||
      (isAndroidLabs(installed) && labsBuildForTag(release.tag) != build) ||
      minimum is! int ||
      minimum > 1000) {
    return null;
  }
  return newerDirectRelease(installed, [
    (
      tag: release.tag,
      file: file,
      platform: 'android',
      architecture: installed.architecture,
      identity: installed.identity,
      signerSha256: installed.signerSha256,
      sha256: release.apk.sha256,
      bytes: release.apk.bytes,
      build: build,
      minimumSystem: minimum,
      // Alpha is opt-in even when posted as a regular GitHub Release.
      prerelease: true,
    ),
  ]);
}
