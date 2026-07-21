package com.drewtorqueai.plugin

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.*
import androidx.core.content.ContextCompat

class PluginActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 100)
        }
        val url = EditText(this).apply { hint = "https://server.example/api/ingest"; setText(PluginConfig.ingestUrl(this@PluginActivity)) }
        val token = EditText(this).apply { hint = "Device token"; setText(PluginConfig.token(this@PluginActivity)) }
        val enabled = CheckBox(this).apply { text = "Stream while Torque is connected"; isChecked = PluginConfig.enabled(this@PluginActivity) }
        val status = TextView(this).apply { text = "Configure the backend, then start streaming." }
        val save = Button(this).apply {
            text = "Save and start"
            setOnClickListener {
                val cleanUrl = url.text.toString().trim()
                if (!cleanUrl.startsWith("https://") && !cleanUrl.startsWith("http://10.") && !cleanUrl.startsWith("http://192.168.")) {
                    status.text = "Use HTTPS, or a private-LAN HTTP address for testing."
                    return@setOnClickListener
                }
                PluginConfig.save(this@PluginActivity, cleanUrl, token.text.toString(), enabled.isChecked)
                if (enabled.isChecked) StreamingService.start(this@PluginActivity) else StreamingService.stop(this@PluginActivity)
                status.text = if (enabled.isChecked) "Streaming service started; waiting for Torque/ECU." else "Streaming disabled."
            }
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(32,32,32,32)
            addView(TextView(context).apply { text="Torque AI Diagnostics"; textSize=24f })
            addView(url); addView(token); addView(enabled); addView(save); addView(status)
        })
    }
}
