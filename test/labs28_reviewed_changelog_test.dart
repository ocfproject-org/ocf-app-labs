// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/app_changelog_page.dart';
import 'package:ocf_preview/l10n/app_localizations.dart';

void main() {
  const version = '0.1.0-labs.28';
  final source = File('CHANGELOG.md').readAsStringSync();
  final note = parseReleaseNotes(source)
      .singleWhere((entry) => entry.version == version);
  final reviewed = jsonDecode(
    File('release-notes/labs-28-fullscreen-public-notes-reviewed-draft.json')
        .readAsStringSync(),
  ) as Map<String, dynamic>;
  test('Combined fullscreen and public notes candidate reviewed notes are exactly the actual source chapter and digest-bound app translations', () {
    expect(note.title, reviewed['title']);
    expect(note.blocks, reviewed['blocks']);
    for (final locale in ['es', 'pt-BR', 'fr', 'zh-Hans']) {
      final pack = jsonDecode(
        File('assets/help/release-notes-$locale.json').readAsStringSync(),
      );
      final translated = note.translated(pack['notes'][version]);
      expect(translated.hasTranslation, isTrue, reason: locale);
      expect(translated.blocks, reviewed['locales'][locale]['blocks']);
    }
  });
  testWidgets(
    'Simplified Chinese reviewed note resolves as a bundled asset without admitting an incomplete app locale',
    (tester) async {
      final notes = await localizedReleaseNotes([note], 'zh-Hans');
      expect(notes.single.hasTranslation, isTrue);
      expect(notes.single.blocks, reviewed['locales']['zh-Hans']['blocks']);
    },
  );
  testWidgets(
    'actual reviewed .28 changelog is visible in the native app for the four admitted locales',
    (tester) async {
      final messenger =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      messenger.setMockMessageHandler('flutter/assets', (message) async {
        final path = const StringCodec().decodeMessage(message);
        if (path == 'CHANGELOG.md' ||
            (path?.startsWith('assets/help/release-notes-') ?? false)) {
          final file = File(path!);
          if (file.existsSync())
            return ByteData.sublistView(
              Uint8List.fromList(file.readAsBytesSync()),
            );
        }
        return null;
      });
      addTearDown(
        () => messenger.setMockMessageHandler('flutter/assets', null),
      );
      for (final locale in [
        const Locale('en'),
        const Locale('es'),
        const Locale('pt', 'BR'),
        const Locale('fr'),
      ]) {
        final expected = locale.languageCode == 'en'
            ? note.blocks[2]
            : reviewed['locales'][locale.toLanguageTag()]['blocks'][2]
                  as String;
        await tester.pumpWidget(
          MaterialApp(
            key: UniqueKey(),
            locale: locale,
            localizationsDelegates: const [
              AppLocalizations.delegate,
              ...GlobalMaterialLocalizations.delegates,
            ],
            supportedLocales: AppLocalizations.supportedLocales,
            home: const AppChangelogPage(installedVersion: version),
          ),
        );
        await tester.runAsync(() async {
          for (
            var i = 0;
            i < 160 &&
                find
                    .text(lookupAppLocalizations(locale).clLatest)
                    .evaluate()
                    .isEmpty;
            i++
          ) {
            await Future<void>.delayed(const Duration(milliseconds: 15));
            await tester.pump(const Duration(milliseconds: 25));
          }
        });
        await tester.pumpAndSettle();
        if (find.textContaining(expected).evaluate().isEmpty) {
          await tester.scrollUntilVisible(
            find.textContaining(expected),
            300,
            scrollable: find.byType(Scrollable).first,
          );
        }
        expect(
          find.textContaining(expected),
          findsOneWidget,
          reason: '$locale',
        );
        expect(tester.takeException(), isNull);
      }
    },
  );
}
