package com.drewtorqueai.plugin

import android.content.Context

object PluginConfig {
    private const val PREFS = "torque_ai"
    private const val URL = "ingest_url"
    private const val TOKEN = "device_token"
    private const val ENABLED = "stream_enabled"

    fun ingestUrl(context: Context) = context.getSharedPreferences(PREFS, 0).getString(URL, "")!!.trim()
    fun token(context: Context) = context.getSharedPreferences(PREFS, 0).getString(TOKEN, "")!!.trim()
    fun enabled(context: Context) = context.getSharedPreferences(PREFS, 0).getBoolean(ENABLED, false)
    fun save(context: Context, url: String, token: String, enabled: Boolean) {
        context.getSharedPreferences(PREFS, 0).edit().putString(URL, url.trim()).putString(TOKEN, token.trim()).putBoolean(ENABLED, enabled).apply()
    }
}
