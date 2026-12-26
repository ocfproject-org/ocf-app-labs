// SPDX-License-Identifier: Apache-2.0
package org.ocfproject.ocf.preview

import android.content.Context
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Build
import android.os.Process
import java.io.File
import java.security.MessageDigest

internal const val directPreviewPackage = "org.ocfproject.ocf.preview"
internal const val directLabsPackage = "org.ocfproject.ocf.labs"
internal const val directPreviewSigner = "768a3401447d67b780010c0b2cd14b12cd294fd5f4fe9a3c3935b6894672e88c"

// Build flags are compile-time and never supplied by remote metadata.
internal fun directUpdatePackage(context: Context): String? {
    val expected = when {
        BuildConfig.OCF_DIRECT_GITHUB_PREVIEW && !BuildConfig.OCF_DIRECT_GITHUB_LABS ->
            directPreviewPackage
        BuildConfig.OCF_DIRECT_GITHUB_LABS && !BuildConfig.OCF_DIRECT_GITHUB_PREVIEW &&
            BuildConfig.OCF_PRIVATE_LABS -> directLabsPackage
        else -> return null
    }
    return expected.takeIf { context.packageName == it && BuildConfig.APPLICATION_ID == it }
}

internal fun labsBuildForTag(tag: String): Long? =
    Regex("v0[.]1[.]0-labs[.]([1-9][0-9]{0,8})").matchEntire(tag)?.groupValues?.get(1)
        ?.toLong()?.plus(5000L)

/** Read the current process's installed package, not an APK or remote input. */
@Suppress("DEPRECATION")
internal fun installedDirectPreview(context: Context): Map<String, Any>? {
    val expected = directUpdatePackage(context) ?: return null
    if (!Process.is64Bit()) return null
    return try {
        val flags = if (Build.VERSION.SDK_INT >= 28) {
            PackageManager.GET_SIGNING_CERTIFICATES
        } else {
            PackageManager.GET_SIGNATURES
        }
        val info = context.packageManager.getPackageInfo(context.packageName, flags)
        if (info.packageName != expected) return null
        val app = info.applicationInfo ?: return null
        val version = info.versionName ?: return null
        val build = androidPackageBuild(info)
        if (build !in 1L..2100000000L || app.minSdkVersion !in 1..Build.VERSION.SDK_INT) return null
        if (expected == directLabsPackage && labsBuildForTag("v$version") != build) return null
        val abi = when (File(app.nativeLibraryDir ?: return null).name) {
            "arm64", "arm64-v8a" -> "arm64-v8a"
            "x86_64" -> "x86_64"
            else -> return null
        }
        if (abi !in Build.SUPPORTED_ABIS) return null
        val cert = androidSigner(info) ?: return null
        if (cert != directPreviewSigner) return null
        buildMap {
            putAll(mapOf(
            "identity" to info.packageName,
            "version" to version,
            "build" to build,
            "abi" to abi,
            "minimumSdk" to app.minSdkVersion,
            "systemSdk" to Build.VERSION.SDK_INT,
            "signerSha256" to cert,
            ))
            if (expected == directLabsPackage) put("updateChannel", "github-labs")
        }
    } catch (_: PackageManager.NameNotFoundException) {
        null
    } catch (_: SecurityException) {
        null
    }
}

@Suppress("DEPRECATION")
internal fun androidPackageBuild(info: PackageInfo): Long =
    if (Build.VERSION.SDK_INT >= 28) info.longVersionCode else info.versionCode.toLong()

@Suppress("DEPRECATION")
internal fun androidSigner(info: PackageInfo): String? {
    val signatures = if (Build.VERSION.SDK_INT >= 28) {
        info.signingInfo?.apkContentsSigners
    } else {
        info.signatures
    }
    val signature = signatures?.singleOrNull() ?: return null
    return lowercaseSha(MessageDigest.getInstance("SHA-256").digest(signature.toByteArray()))
}

internal fun lowercaseSha(bytes: ByteArray): String =
    bytes.joinToString("") { "%02x".format(it.toInt() and 255) }
