// SPDX-License-Identifier: Apache-2.0
import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:ocf_preview/android_update_transport.dart';
import 'package:ocf_preview/direct_release_selection.dart';
import 'package:ocf_preview/direct_update_notes.dart';
import 'package:ocf_preview/direct_update_preferences.dart';
import 'package:ocf_preview/direct_update_settings.dart';
import 'package:ocf_preview/l10n/app_localizations.dart';

const target='v0.1.0-labs.27';
const previous='v0.1.0-labs.26';
Map<String,dynamic> row(String file) =>
    (jsonDecode(File('test/fixtures/$file').readAsStringSync()) as Map).cast<String,dynamic>();
Map<String,Map<String,dynamic>> inventory(bool corrected) => {
  target: row(corrected?'labs27-public-release-live-repaired.json':'labs27-public-release-original.json'),
  previous: row('labs26-public-release.json'),
};
final installed=(
  directDistribution:true, includePrereleases:true, platform:'android', architecture:'arm64-v8a',
  identity:androidLabsIdentity, signerSha256:historicalAndroidDirectSigner, build:5026, system:36,
);
class _Prefs implements DirectUpdatePreferenceStore {
  @override
  Future<DirectUpdatePreferences> load() async => (automaticallyCheck:false,showNotifications:false);
  @override
  Future<void> set(DirectUpdatePreference preference,bool value) async {}
}
AndroidPreviewUpdateChecker checker(bool corrected) => AndroidPreviewUpdateChecker(
  get:(uri,maxBytes,_) async {
    if(uri.host=='api.github.com') {
      expect(uri.path,'/repos/ocfproject-org/ocf-app-labs/releases');
      return (status:200,body:utf8.encode(jsonEncode(inventory(corrected).values.toList())),location:null,rateLimited:false);
    }
    final tag=uri.pathSegments[4];
    expect(tag,anyOf(previous,target));
    expect(uri.pathSegments.last,'OCF-ANDROID-LABS-UPDATE.json');
    final bytes=File('test/fixtures/labs${tag.split('.').last}-public-update-receipt.json').readAsBytesSync();
    expect(bytes.length,maxBytes);
    return (status:200,body:bytes,location:null,rateLimited:false);
  },
);
final claims=[
  'Opal 3D figures and lightweight illustrations',
  'Four distinct playback-driven preparation animations',
  'Energy Conversion Box shows localized names',
  'Compact live audio mixer',
];
void main(){
  test('actual malformed public .27 fails closed, corrected body restores all .27 claims, no predecessor/footer',() {
    expect(publishedLabsReleaseHistory(target,inventory(false),{}),isNull);
    final history=publishedLabsReleaseHistory(target,inventory(true),{});
    expect(history,isNotNull);
    final selection=updateHistory(target,'0.1.0-labs.26',history);
    expect(selection.complete,isTrue);
    expect(selection.changes.map((c)=>c.version),['0.1.0-labs.27']);
    final text=selection.changes.single.notes;
    for(final claim in claims) { expect(text,contains(claim)); }
    expect(text,isNot(contains('Visual practice audio settings now offer a separate optional background ambience layer')));
    expect(text,isNot(contains('Verified exact local static/native gates')));
    expect(text,isNot(contains('Source:')));
  });
  test('actual .26→.27 full public checker retains exact verified APK and fixes missing notes only',() async {
    final bad=await checker(false).check(installed);
    final fixed=await checker(true).check(installed);
    expect(bad,isNotNull);
    expect(fixed,isNotNull);
    expect(bad!.asset,fixed!.asset);
    expect(fixed.asset.tag,target);
    expect(fixed.asset.build,5027);
    expect(fixed.asset.sha256,'a963e48a12186aa5c84dd6c466d43b17767b98810bd88649aae2f01ede2d5367');
    expect(updateHistory(target,'0.1.0-labs.26',bad.changelog).complete,isFalse);
    final result=updateHistory(target,'0.1.0-labs.26',fixed.changelog);
    expect(result.complete,isTrue);
    for(final claim in claims) { expect(result.changes.single.notes,contains(claim)); }
  });
  testWidgets('actual installed .26 Settings dialog reproduces missing notes and corrected .27 displays concrete claims', (tester) async {
    tester.view.physicalSize=const Size(360,800);tester.view.devicePixelRatio=1;
    addTearDown(tester.view.resetPhysicalSize);addTearDown(tester.view.resetDevicePixelRatio);
    final copy=lookupAppLocalizations(const Locale('en'));
    for(final corrected in [false,true]){
      await tester.pumpWidget(MaterialApp(
        key:UniqueKey(),locale:const Locale('en'),
        localizationsDelegates:const [AppLocalizations.delegate,...GlobalMaterialLocalizations.delegates],
        supportedLocales:AppLocalizations.supportedLocales,
        home:Scaffold(body:ListView(children:[DirectUpdateSettings(
          installed:installed,installedVersion:'0.1.0-labs.26',preferences:_Prefs(),
          check:()=>checker(corrected).check(installed),openLink:(_) async=>true,showAutomaticControls:false,
        )])),
      ));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Check now'));
      await tester.pumpAndSettle();
      final dialog=find.byType(AlertDialog);
      expect(dialog,findsOneWidget);
      Finder inDialog(Finder matching)=>find.descendant(of:dialog,matching:matching);
      expect(inDialog(find.text('Update 0.1.0-labs.27 is available')),findsOneWidget);
      if(corrected){
        expect(inDialog(find.text(copy.directUpdateChangesSince('0.1.0-labs.26'))),findsOneWidget);
        expect(inDialog(find.text(copy.directUpdateNotesMissing)),findsNothing);
        expect(inDialog(find.text(copy.directUpdateHistoryIncomplete)),findsNothing);
        for(final claim in claims){ expect(inDialog(find.textContaining(claim)),findsOneWidget); }
      }else{
        expect(inDialog(find.text(copy.directUpdateNotesMissing)),findsOneWidget);
        expect(inDialog(find.text(copy.directUpdateHistoryIncomplete)),findsOneWidget);
        for(final claim in claims){ expect(inDialog(find.textContaining(claim)),findsNothing); }
      }
      expect(tester.takeException(),isNull);
    }
  });
}
