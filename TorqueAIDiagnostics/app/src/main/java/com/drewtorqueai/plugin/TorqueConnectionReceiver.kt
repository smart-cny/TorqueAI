package com.drewtorqueai.plugin
import android.content.*
import android.util.Log
class TorqueConnectionReceiver: BroadcastReceiver(){
 override fun onReceive(context:Context,intent:Intent){
  when(intent.action){
   "org.prowl.torque.OBD_CONNECTED","org.prowl.torque.APP_LAUNCHED" -> StreamingService.rebind(context)
   "org.prowl.torque.OBD_DISCONNECTED" -> Log.i("TorqueAI","OBD disconnected; service will ignore stale values")
   "org.prowl.torque.APP_QUITTING" -> StreamingService.stop(context)
  }
 }
}
