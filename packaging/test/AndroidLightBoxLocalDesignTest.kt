// SPDX-License-Identifier: Apache-2.0
package org.ocfproject.ocf.preview

// Compile alongside the production LightBoxLocalDesign.kt using the Android SDK.
// Run with a real org.json implementation (Android, or org.json before android.jar
// on a JVM classpath). These fixtures deliberately avoid native bitmap decoding.
private val originalIds = listOf(
    "thought", "concern", "distraction", "pain", "physical", "money",
    "work", "stress", "fear", "time", "relationship", "memory",
)
private val currentIds = originalIds + "expectations"

private fun design(
    version: Int,
    ids: List<String> = if (version == 1) originalIds else currentIds,
    personal: Int = 0,
    chosen: List<Int> = emptyList(),
): String {
    val builtIns = ids.map { id ->
        """{"id":"$id","label":"My $id","color":"#6633bb","customLabel":true}"""
    }
    val medallions = List(personal) { index ->
        """{"id":"personal","label":"Coin $index","glyph":"CK","color":null}"""
    }
    return """
        {"version":$version,
         "paint":{"shell":"#001122","metal":"#aa5577","inside":"#224466",
                  "grain":"lapis","title":"My design","image":""},
         "catalog":[${(builtIns + medallions).joinToString(",")}],
         "chosen":[${chosen.joinToString(",")}]}
    """.trimIndent()
}

fun main() {
    fun valid(raw: String) = LightBoxLocalDesign.validDesign(raw)
    fun withPersonalFields(fields: String, version: Int = 2) =
        design(version, personal = 1).replace("\"glyph\":\"CK\"", "\"glyph\":\"CK\",$fields")
    for (version in 1..2) {
        val count = if (version == 1) 12 else 13
        check(valid(design(version)))
        check(valid(design(version, chosen = (0 until count).toList())))
        check(valid(design(version, personal = 12, chosen = listOf(count + 11, 0, count))))
        check(!valid(design(version, personal = 13)))
        check(!valid(design(version, personal = 1, chosen = (0..count).toList())))
        check(!valid(design(version, chosen = listOf(-1))))
        check(!valid(design(version, chosen = listOf(count))))
        check(!valid(design(version, chosen = listOf(1, 1))))
        check(!valid(design(version).replace("true", "\"true\"")))
        check(!valid(design(version).replace("\"id\":\"memory\"", "\"id\":\"memory\",\"glyph\":\"!\"")))
        for (field in listOf("\"shape\":\"heart\"", "\"inscription\":\"Tomorrow\"")) {
            check(!valid(design(version).replace("\"id\":\"memory\"", "\"id\":\"memory\",$field")))
            check(!valid(withPersonalFields(field, version = 1)))
        }
    }
    // V1 can use index 12 only as a personal medallion. V2 reserves it for
    // Expectations, and the first personal medallion moves to index 13.
    check(valid(design(1, personal = 1, chosen = listOf(12, 6))))
    check(valid(design(2, personal = 1, chosen = listOf(13, 6, 12))))
    check(!valid(design(1, ids = currentIds)))
    check(!valid(design(2, ids = originalIds, personal = 1)))
    check(!valid(design(2, ids = currentIds.reversed())))
    check(!valid(design(2).replace("\"id\":\"expectations\"", "\"id\":\"expectations\",\"image\":\"\"")))
    check(!valid(design(3)))
    check(!valid(design(2).replace("\"version\":2", "\"version\":\"2\"")))

    // Optional text-object fields can appear independently on v2 personal
    // items, including unknown but well-formed future shape identifiers.
    check(valid(withPersonalFields("\"shape\":\"future_shape-2\",\"inscription\":\"Todo mañana\"")))
    check(valid(withPersonalFields("\"shape\":\"x\"")))
    check(valid(withPersonalFields("\"inscription\":\"\"")))
    for (rawValue in listOf("null", "12", "false", "[]", "{}")) {
        check(!valid(withPersonalFields("\"shape\":$rawValue")))
        check(!valid(withPersonalFields("\"inscription\":$rawValue")))
    }
    for (shape in listOf("", "_coin", "3d", "A", "light ball", "a/b", "a.b", "a\\n")) {
        check(!valid(withPersonalFields("\"shape\":\"$shape\"")))
    }
    val maxShape = "a".repeat(32)
    check(valid(withPersonalFields("\"shape\":\"$maxShape\"")))
    check(!valid(withPersonalFields("\"shape\":\"$maxShape-\"")))
    // Each supplementary character takes two UTF-16 code units.
    val maxText = "🌊".repeat(16)
    check(valid(withPersonalFields("\"inscription\":\"$maxText\"")))
    check(!valid(withPersonalFields("\"inscription\":\"$maxText!\"")))
    for (control in 0..31) {
        val escaped = "\\u" + control.toString(16).padStart(4, '0')
        check(!valid(withPersonalFields("\"inscription\":\"a$escaped!\"")))
    }
    val withText = withPersonalFields("\"shape\":\"note\",\"inscription\":\"Tomorrow\"")
    check(valid(withText.replace("\"glyph\":\"CK\"", "\"glyph\":\"\"")))
    check(valid(withText.replace("\"glyph\":\"CK\"", "\"glyph\":\"ABCD\"")))
    check(!valid(withText.replace("\"glyph\":\"CK\"", "\"glyph\":\"ABCDE\"")))
    check(!valid(withText.replace("\"glyph\":\"CK\",", "")))
    check(!valid(withPersonalFields("\"extra\":\"ignored\"")))
    println("PASS native light-box validation for v1 and v2 designs")
}
