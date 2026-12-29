// SPDX-License-Identifier: Apache-2.0
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/visual_practice_modules.dart';

void main() {
  testWidgets('actual Labs Visual practice only offers export transfer route', (
    tester,
  ) async {
    final root = Directory.systemTemp.createTempSync(
      'ocf-labs-producer-route-',
    );
    addTearDown(() => root.deleteSync(recursive: true));
    await tester.pumpWidget(
      MaterialApp(home: VisualPracticeModulesHome(root: root)),
    );
    final entry = find.widgetWithText(
      OutlinedButton,
      'Export visual preferences',
    );
    await tester.ensureVisible(entry);
    expect(entry, findsOneWidget);
    await tester.tap(entry);
    await tester.pumpAndSettle();
    expect(find.text('Transfer visual preferences'), findsOneWidget);
    expect(find.text('Export visual preferences'), findsOneWidget);
    expect(find.text('Review a transfer file'), findsNothing);
    expect(find.text('Add selected new preferences'), findsNothing);
  });
}
