// SPDX-License-Identifier: Apache-2.0
import 'dart:io';

import 'package:file_selector_platform_interface/file_selector_platform_interface.dart';

import 'apple_recipe_files.dart';
import 'desktop_file_selector.dart';
import 'export_location.dart';
import 'guided_preference_transfer.dart';
import 'media.dart';

abstract interface class GuidedPreferenceFiles {
  Future<bool> export(GuidedPreferenceBundle bundle, String fileType);
}

class NativeGuidedPreferenceFiles implements GuidedPreferenceFiles {
  const NativeGuidedPreferenceFiles(this.library);
  final ManagedLibrary library;
  static const filename = 'OCF-guided-preferences.json';
  static bool get available =>
      Platform.isAndroid ||
      Platform.isLinux ||
      Platform.isWindows ||
      AppleRecipeFiles.available;

  @override
  Future<bool> export(GuidedPreferenceBundle bundle, String fileType) async {
    final raw = GuidedPreferenceBundle.decode(bundle.encode()).encode();
    if (AppleRecipeFiles.available)
      return const AppleRecipeFiles().export(
        filename,
        raw,
        limit: guidedPreferenceMaxBytes,
      );
    if (Platform.isAndroid) {
      final parent = await Directory('${library.root.path}/pack-exports')
          .create(recursive: true);
      if (await FileSystemEntity.type(parent.path, followLinks: false) !=
          FileSystemEntityType.directory)
        throw const FormatException('Invalid guide export folder');
      final stage = await parent.createTemp('guided-preferences-');
      try {
        final output = await File('${stage.path}/$filename')
            .writeAsString(raw, flush: true);
        return await ManagedLibrary.channel.invokeMethod<bool>('saveSession', {
              'path': output.path,
            }) ==
            true;
      } finally {
        await stage.delete(recursive: true);
      }
    }
    final initial = await ExportLocation(library.root)
        .desktopInitial(createDefault: true);
    final chosen = await desktopFileSelector().getSaveLocation(
      acceptedTypeGroups: [
        XTypeGroup(label: fileType, extensions: ['json']),
      ],
      options: SaveDialogOptions(
        suggestedName: filename,
        initialDirectory: initial,
      ),
    );
    if (chosen == null) return false;
    await File(chosen.path).writeAsString(raw, flush: true);
    return true;
  }
}
