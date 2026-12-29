// SPDX-License-Identifier: Apache-2.0
import 'package:material_ui/material_ui.dart';

import 'guided_preference_files.dart';
import 'guided_preference_transfer.dart';
import 'media.dart';
import 'visual_guided_pacing.dart';

class GuidedPreferenceTransferPage extends StatefulWidget {
  const GuidedPreferenceTransferPage({
    super.key,
    required this.library,
    this.files,
  });
  final ManagedLibrary library;
  final GuidedPreferenceFiles? files;

  @override
  State<GuidedPreferenceTransferPage> createState() =>
      _GuidedPreferenceTransferPageState();
}

class _GuidedPreferenceTransferPageState
    extends State<GuidedPreferenceTransferPage> {
  bool _busy = false;
  String? _note;
  String t(String en, String es, String pt, String fr, String zh) =>
      pacingCopy(context, en, es, pt, fr, zh);
  String get _title => t(
    'Transfer visual preferences',
    'Transferir preferencias visuales',
    'Transferir preferências visuais',
    'Transférer les préférences visuelles',
    '转移视觉偏好',
  );
  GuidedPreferenceFiles get _files =>
      widget.files ?? NativeGuidedPreferenceFiles(widget.library);
  GuidedPreferenceTransfer _store() => GuidedPreferenceTransfer(widget.library);
  Future<void> _action(Future<void> Function() action) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _note = null;
    });
    try {
      await action();
    } catch (_) {
      if (mounted)
        setState(
          () => _note = t(
            'Could not complete the transfer. Existing settings were not replaced. Review the file and try again.',
            'No se pudo completar la transferencia. No se reemplazaron los ajustes existentes. Revisa el archivo e inténtalo de nuevo.',
            'Não foi possível concluir a transferência. As configurações existentes não foram substituídas. Revise o arquivo e tente novamente.',
            'Impossible de terminer le transfert. Les réglages existants n’ont pas été remplacés. Vérifiez le fichier et réessayez.',
            '无法完成转移。未覆盖现有设置。请检查文件后重试。',
          ),
        );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _export() => _action(() async {
    final bundle = await _store().snapshot();
    if (bundle.ids.isEmpty) {
      if (mounted)
        setState(
          () => _note = t(
            'No saved visual preferences yet.',
            'Aún no hay preferencias visuales guardadas.',
            'Ainda não há preferências visuais salvas.',
            'Aucune préférence visuelle enregistrée.',
            '尚无已保存的视觉偏好。',
          ),
        );
      return;
    }
    if (!mounted) return;
    final saved = await _files.export(bundle, _title);
    if (saved && mounted)
      setState(
        () => _note = t(
          'Visual preferences exported.',
          'Preferencias visuales exportadas.',
          'Preferências visuais exportadas.',
          'Préférences visuelles exportées.',
          '视觉偏好已导出。',
        ),
      );
  });
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(_title)),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            t(
              'Export saved visual preferences to the ordinary app. Audio files and private box pictures are not included; use the separate explicit design export for the box.',
              'Exporta preferencias visuales guardadas a la aplicación normal. No se incluyen archivos de audio ni imágenes privadas de la caja; usa la exportación independiente de diseño para la caja.',
              'Exporte preferências visuais salvas para o aplicativo normal. Arquivos de áudio e imagens privadas da caixa não são incluídos; use a exportação explícita de desenho separada para a caixa.',
              'Exportez les préférences visuelles enregistrées vers l’application ordinaire. Aucun fichier audio ni image privée de la boîte n’est inclus ; utilisez l’export explicite séparé du design de la boîte.',
              '将已保存的视觉偏好导出到普通版应用。不包含音频文件或私人箱体图片；请使用独立的箱体设计导出功能。',
            ),
          ),
          const SizedBox(height: 12),
          OutlinedButton(
            onPressed: _busy ? null : _export,
            child: Text(
              t(
                'Export visual preferences',
                'Exportar preferencias visuales',
                'Exportar preferências visuais',
                'Exporter les préférences visuelles',
                '导出视觉偏好',
              ),
            ),
          ),
          if (_busy) const LinearProgressIndicator(),
          if (_note != null) Semantics(liveRegion: true, child: Text(_note!)),
        ],
      ),
    ),
  );
}
