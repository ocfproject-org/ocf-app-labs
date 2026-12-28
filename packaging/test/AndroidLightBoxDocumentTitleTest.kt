// SPDX-License-Identifier: Apache-2.0
package org.ocfproject.ocf.preview

import java.io.ByteArrayInputStream
import java.io.File
import java.io.IOException
import java.io.InputStream

fun main(args: Array<String>) {
    val locales = listOf("en", "es", "pt", "fr", "zh")
    val titles = mapOf(
        "box" to listOf("Energy Conversion Box · 3D", "Caja de conversión de energía · 3D",
            "Caixa de conversão de energia · 3D", "Boîte de conversion d’énergie · 3D", "能量转换盒 · 3D"),
        "trip" to List(5) { "Focus 15 → 21" },
        "model" to listOf("Detailed 3D", "3D detallado", "3D detalhado", "3D détaillée", "精细 3D"),
        "bar" to listOf("Learn Energy Bar Tool", "Aprende la barra de energía",
            "Aprenda a barra de energia", "Apprendre la barre d’énergie", "学习能量棒工具"),
    )
    var count = 0
    for ((modes, sourceTitle, asset) in listOf(
        Triple(listOf("box", "trip"), "<title>Stillwater · Light and Box</title>\n", File(args[0])),
        Triple(listOf("model", "bar"), "<title>Stillwater · OCF model viewer</title>\n", File(args[1])),
    )) {
        val original = asset.readBytes()
        val header = original.toString(Charsets.UTF_8).substringBefore(sourceTitle) + sourceTitle
        val rest = original.copyOfRange(header.toByteArray(Charsets.UTF_8).size, original.size)
        for (mode in modes) {
            fun localized(source: InputStream, locale: String) = if (mode in listOf("model", "bar"))
                LightBoxDocumentTitle.localizedModel(source, mode == "bar", locale)
                else LightBoxDocumentTitle.localized(source, mode, locale)
            for ((index, locale) in locales.withIndex()) {
                val title = titles.getValue(mode)[index]
                val expected = header
                    .replace(sourceTitle, "<title>$title</title>\n")
                    .replace("<html lang=\"en\">", "<html lang=\"${if (locale == "zh") "zh-Hans" else locale}\">")
                    .toByteArray(Charsets.UTF_8)
                val actual = localized(asset.inputStream(), locale).use { it.readBytes() }
                check(actual.contentEquals(expected + rest)) { "$mode/$locale stream differs outside localized title or language" }
                val postTitle = if (mode in listOf("model", "bar"))
                    LightBoxDocumentTitle.modelTitle(mode == "bar", locale) else LightBoxDocumentTitle.title(mode, locale)
                check(postTitle == title)
                if (args.size == 3) File(args[2], "$mode-$locale.html").writeBytes(actual)
                count++
            }
            // A missing, changed or truncated header must never silently serve the old label.
            for (bad in listOf("bad", header.replace("Stillwater", "Unreviewed"))) {
                var closed = false
                val stream = object : ByteArrayInputStream(bad.toByteArray(Charsets.UTF_8)) {
                    override fun close() { closed = true; super.close() }
                }
                check(runCatching { localized(stream, "en") }.exceptionOrNull() is IOException)
                check(closed)
            }
        }
    }
    println("VISUAL_DOCUMENT_TITLE_PASS $count scene/locale streams, exact untouched bodies, invalid headers rejected")
}
