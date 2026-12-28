// SPDX-License-Identifier: Apache-2.0
package org.ocfproject.ocf.preview

import java.io.ByteArrayInputStream
import java.io.File
import java.io.IOException

fun main(args: Array<String>) {
    val asset = File(args[0])
    val original = asset.readBytes()
    val sourceTitle = "<title>Stillwater · Light and Box</title>\n"
    val header = original.toString(Charsets.UTF_8).substringBefore(sourceTitle) + sourceTitle
    val rest = original.copyOfRange(header.toByteArray(Charsets.UTF_8).size, original.size)
    val boxes = mapOf(
        "en" to "Energy Conversion Box · 3D",
        "es" to "Caja de conversión de energía · 3D",
        "pt" to "Caixa de conversão de energia · 3D",
        "fr" to "Boîte de conversion d’énergie · 3D",
        "zh" to "能量转换盒 · 3D",
    )
    var count = 0
    for ((locale, box) in boxes) {
        for ((mode, title) in mapOf("trip" to "Focus 15 → 21", "box" to box)) {
            val expected = header
                .replace(sourceTitle, "<title>$title</title>\n")
                .replace("<html lang=\"en\">", "<html lang=\"${if (locale == "zh") "zh-Hans" else locale}\">")
                .toByteArray(Charsets.UTF_8)
            val actual = LightBoxDocumentTitle.localized(asset.inputStream(), mode, locale).use { it.readBytes() }
            check(actual.contentEquals(expected + rest)) { "$mode/$locale stream differs outside localized title or language" }
            check(LightBoxDocumentTitle.title(mode, locale) == title)
            if (args.size == 2) File(args[1], "$mode-$locale.html").writeBytes(actual)
            count++
        }
    }
    // A missing, changed or truncated header must never silently serve the old label.
    for (bad in listOf("bad", header.replace("Stillwater", "Unreviewed"))) {
        var closed = false
        val stream = object : ByteArrayInputStream(bad.toByteArray(Charsets.UTF_8)) {
            override fun close() { closed = true; super.close() }
        }
        check(runCatching { LightBoxDocumentTitle.localized(stream, "box", "en") }.exceptionOrNull() is IOException)
        check(closed)
    }
    println("LIGHT_BOX_DOCUMENT_TITLE_PASS $count scene/locale streams, exact untouched body, invalid header rejected")
}
