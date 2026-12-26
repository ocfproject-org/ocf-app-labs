// SPDX-License-Identifier: Apache-2.0
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/l10n/app_localizations.dart';
import 'package:ocf_preview/visual_practice_help.dart';

void main() {
  for (final item in [
    ('en', 'Visual practice help', 'Optional audio', 'Close'),
    ('es', 'Ayuda de práctica visual', 'Audio opcional', 'Cerrar'),
    ('pt', 'Ajuda da prática visual', 'Áudio opcional', 'Fechar'),
    ('fr', 'Aide à la pratique visuelle', 'Son facultatif', 'Fermer'),
  ]) {
    testWidgets('Offline visual help ${item.$1} at 200% text', (tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        MaterialApp(
          locale: Locale(item.$1),
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            ...GlobalMaterialLocalizations.delegates,
          ],
          builder: (context, child) => MediaQuery(
            data: MediaQuery.of(context)
                .copyWith(textScaler: const TextScaler.linear(2)),
            child: child!,
          ),
          home: const Scaffold(body: VisualPracticeGuideButton()),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('visual-practice-guide')));
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsOneWidget);
      expect(find.text('Stillwater 3D'), findsOneWidget);
      final audio = find.text(item.$3);
      await tester.ensureVisible(audio);
      await tester.pumpAndSettle();
      expect(audio, findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.tap(find.widgetWithText(TextButton, item.$4));
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsNothing);
      expect(find.text(item.$2), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}
