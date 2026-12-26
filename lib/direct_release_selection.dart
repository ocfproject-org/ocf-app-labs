// SPDX-License-Identifier: Apache-2.0

/// Pure selection for a verified direct-release inventory. The caller must
/// identify the installed distribution at build time, not from server data.
/// This never downloads files or starts an installer.
typedef DirectReleaseAsset = ({
  String tag,
  String file,
  String platform,
  String architecture,
  String identity,
  String signerSha256,
  String sha256,
  int bytes,
  int build,
  int minimumSystem,
  bool prerelease,
});

typedef InstalledDirectChannel = ({
  bool directDistribution,
  bool includePrereleases,
  String platform,
  String architecture,
  String identity,
  String signerSha256,
  int build,
  int system,
});

final _fingerprint = RegExp(r'^[0-9a-f]{64}$');
final _tag = RegExp(
  r'^v[0-9]+\.[0-9]+\.[0-9]+(?:-(?:alpha|beta|rc)\.[0-9]+)?$',
);
const androidLabsIdentity = 'org.ocfproject.ocf.labs';
const labsReleaseRepository = 'ocfproject-org/ocf-app-labs';
const historicalAndroidDirectSigner =
    '768a3401447d67b780010c0b2cd14b12cd294fd5f4fe9a3c3935b6894672e88c';
final _labsTag = RegExp(r'^v0\.1\.0-labs\.([1-9][0-9]{0,8})$');

/// Labs uses a distinct package, release repository and monotonic code space.
int? labsBuildForTag(String tag) {
  final match = _labsTag.firstMatch(tag);
  return match == null || match.end != tag.length
      ? null : 5000 + int.parse(match.group(1)!);
}

bool _validTag(DirectReleaseAsset asset) =>
    asset.identity == androidLabsIdentity
    ? asset.platform == 'android' &&
          asset.prerelease &&
          asset.signerSha256 == historicalAndroidDirectSigner &&
          labsBuildForTag(asset.tag) == asset.build
    : _tag.hasMatch(asset.tag);

final _assetName = RegExp(r'^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$');

DirectReleaseAsset? newerDirectRelease(
  InstalledDirectChannel installed,
  Iterable<DirectReleaseAsset> assets,
) {
  if (!installed.directDistribution ||
      !_fingerprint.hasMatch(installed.signerSha256)) {
    return null;
  }
  final candidates = <int, DirectReleaseAsset>{};
  final ambiguous = <int>{};
  for (final asset in assets) {
    if (asset.build <= installed.build ||
        asset.prerelease != asset.tag.contains('-') ||
        (asset.prerelease && !installed.includePrereleases) ||
        asset.platform != installed.platform ||
        asset.architecture != installed.architecture ||
        asset.identity != installed.identity ||
        asset.signerSha256 != installed.signerSha256 ||
        asset.minimumSystem <= 0 ||
        asset.minimumSystem > installed.system ||
        asset.bytes <= 0 ||
        !_fingerprint.hasMatch(asset.sha256) ||
        !_validTag(asset) ||
        !_assetName.hasMatch(asset.file) ||
        !_isInstaller(asset)) {
      continue;
    }
    final existing = candidates[asset.build];
    if (existing != null && existing != asset) ambiguous.add(asset.build);
    candidates[asset.build] = asset;
  }
  final builds =
      candidates.keys.where((build) => !ambiguous.contains(build)).toList()
        ..sort();
  return builds.isEmpty ? null : candidates[builds.last];
}

bool _isInstaller(DirectReleaseAsset asset) => switch (asset.platform) {
  'android' => asset.file.endsWith('.apk'),
  'linux' => asset.file.endsWith('.deb') || asset.file.endsWith('.AppImage'),
  'windows' => asset.file.endsWith('.msi') || asset.file.endsWith('.exe'),
  'macos' => asset.file.endsWith('.dmg') || asset.file.endsWith('.pkg'),
  _ => false, // iOS self-signing is not an automatic update channel.
};

/// Use the fixed OCF repository, rather than any URL supplied by a manifest.
Uri directReleasePage(DirectReleaseAsset asset) {
  if (!_validTag(asset)) throw const FormatException('Invalid OCF tag');
  return Uri.https(
    'github.com',
    '/${asset.identity == androidLabsIdentity ? labsReleaseRepository : 'ocfproject-org/ocf-app'}/releases/tag/${asset.tag}',
  );
}
