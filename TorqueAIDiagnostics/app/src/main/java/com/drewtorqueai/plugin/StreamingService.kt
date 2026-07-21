package com.drewtorqueai.plugin

import android.app.*
import android.content.*
import android.os.IBinder
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import org.json.JSONObject
import org.prowl.torque.remote.ITorqueService
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.*

class StreamingService : Service() {
    private val scheduler = Executors.newSingleThreadScheduledExecutor()
    private val uploader = Executors.newSingleThreadExecutor()
    private val batch = mutableListOf<JSONObject>()
    private lateinit var queue: DiskQueue
    private var torque: ITorqueService? = null
    private var bound = false
    private var enhanced: Map<String,String> = emptyMap()
    private var poll: ScheduledFuture<*>? = null
    private var uploadTask: ScheduledFuture<*>? = null
    private val client = OkHttpClient.Builder().connectTimeout(10,TimeUnit.SECONDS).readTimeout(15,TimeUnit.SECONDS).build()

    private val conn = object: ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, binder: IBinder?) {
            torque=ITorqueService.Stub.asInterface(binder); bound=true
            enhanced=resolveEnhanced(torque!!); startPolling()
            Log.i(TAG,"Torque API v${torque?.version} connected")
        }
        override fun onServiceDisconnected(name: ComponentName?) { torque=null; bound=false; stopPolling() }
    }

    override fun onCreate() { super.onCreate(); queue=DiskQueue(this); createChannel(); startForeground(7, notification("Waiting for Torque")); bindTorque() }
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when(intent?.action) { ACTION_STOP -> { stopSelf(); return START_NOT_STICKY }; ACTION_REBIND -> if(!bound) bindTorque() }
        return START_STICKY
    }
    override fun onDestroy() { stopPolling(); uploadTask?.cancel(false); uploadTask=null; flush(); if(bound) runCatching{unbindService(conn)}; scheduler.shutdownNow(); uploader.shutdown(); super.onDestroy() }
    override fun onBind(intent: Intent?): IBinder? = null

    private fun bindTorque() {
        val i=Intent().setClassName("org.prowl.torque","org.prowl.torque.remote.TorqueService")
        bound=bindService(i,conn,BIND_AUTO_CREATE)
        if(!bound) updateNotification("Torque not installed/running")
    }
    private fun startPolling() {
        if(poll!=null) return
        poll=scheduler.scheduleAtFixedRate({ runCatching{pollOnce()}.onFailure{Log.w(TAG,"Poll error",it)} },0,2,TimeUnit.SECONDS)
        if (uploadTask == null) uploadTask=scheduler.scheduleWithFixedDelay({ uploadPending() },2,10,TimeUnit.SECONDS)
        updateNotification("Connected; streaming")
    }
    private fun stopPolling(){ poll?.cancel(false); poll=null; updateNotification("Paused") }
    private fun pollOnce() {
        val s=torque?:return
        if(!s.isConnectedToECU) return
        val ids=PidCatalog.STANDARD.values + enhanced.values
        val labels=PidCatalog.STANDARD.keys + enhanced.keys
        val values=s.getPIDValuesAsDouble(ids.toTypedArray())
        val times=s.getPIDUpdateTime(ids.toTypedArray())
        val now=System.currentTimeMillis(); val sample=JSONObject().put("timestamp_ms",now).put("torque_api",s.version).put("data_error_count",s.dataErrorCount)
        labels.forEachIndexed { idx,label -> if(idx<values.size && idx<times.size && now-times[idx] <= 10000) sample.put(label,values[idx]) }
        synchronized(batch){ batch.add(sample); if(batch.size>=15) flush() }
    }
    private fun flush(){ val copy=synchronized(batch){ if(batch.isEmpty()) return; batch.toList().also{batch.clear()} }; queue.append(copy); uploader.execute{uploadPending()} }
    private fun uploadPending(){
        val url=PluginConfig.ingestUrl(this); if(url.isBlank()) return
        while(true){ val body=queue.peek()?:return
            val req=Request.Builder().url(url).post(body.toRequestBody("application/json".toMediaType())).apply {
                val token=PluginConfig.token(this@StreamingService); if(token.isNotBlank()) header("Authorization","Bearer $token")
                header("X-Device-ID",android.provider.Settings.Secure.getString(contentResolver,android.provider.Settings.Secure.ANDROID_ID)?:"unknown")
            }.build()
            try { client.newCall(req).execute().use { if(!it.isSuccessful){Log.w(TAG,"HTTP ${it.code}"); return} }; queue.removeFirst() }
            catch(e:Exception){Log.w(TAG,"Upload deferred; ${queue.size()} batch(es) queued",e); return}
        }
    }
    private fun resolveEnhanced(s: ITorqueService):Map<String,String>{
        val ids=s.listActivePIDs()?:return emptyMap(); val info=s.getPIDInformation(ids)?:return emptyMap(); val out=linkedMapOf<String,String>()
        ids.indices.forEach { i -> val name=info.getOrNull(i)?.substringBefore(',')?.trim().orEmpty(); if(PidCatalog.ENHANCED_NAME_HINTS.any{name.contains(it,true)}) out[name]=ids[i] }
        return out
    }
    private fun createChannel(){ if(android.os.Build.VERSION.SDK_INT>=26) getSystemService(NotificationManager::class.java).createNotificationChannel(NotificationChannel(CHANNEL,"Torque diagnostics",NotificationManager.IMPORTANCE_LOW)) }
    private fun notification(text:String)=NotificationCompat.Builder(this,CHANNEL).setSmallIcon(com.drewtorqueai.plugin.R.drawable.ic_launcher_foreground).setContentTitle("Torque AI Diagnostics").setContentText(text).setOngoing(true).build()
    private fun updateNotification(text:String)=getSystemService(NotificationManager::class.java).notify(7,notification(text))

    companion object {
        private const val TAG="TorqueAI"; private const val CHANNEL="torque_ai_stream"; const val ACTION_STOP="stop"; const val ACTION_REBIND="rebind"
        fun start(c:Context){ ContextCompat.startForegroundService(c,Intent(c,StreamingService::class.java)) }
        fun stop(c:Context){ c.stopService(Intent(c,StreamingService::class.java)) }
        fun rebind(c:Context){ if(PluginConfig.enabled(c)) ContextCompat.startForegroundService(c,Intent(c,StreamingService::class.java).setAction(ACTION_REBIND)) }
    }
}
