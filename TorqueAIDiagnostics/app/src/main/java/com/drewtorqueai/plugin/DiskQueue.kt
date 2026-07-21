package com.drewtorqueai.plugin

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

class DiskQueue(context: Context) {
    private val file = File(context.filesDir, "pending_batches.jsonl")
    @Synchronized fun append(samples: List<JSONObject>) { file.appendText(JSONObject().put("samples", JSONArray(samples)).toString()+"\n") }
    @Synchronized fun peek(): String? = if (!file.exists()) null else file.useLines { it.firstOrNull() }
    @Synchronized fun removeFirst() {
        if (!file.exists()) return
        val lines=file.readLines(); if (lines.size<=1) file.delete() else file.writeText(lines.drop(1).joinToString("\n", postfix="\n"))
    }
    @Synchronized fun size(): Int = if (!file.exists()) 0 else file.useLines { it.count() }
}
