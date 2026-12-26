package com.kyro.kyro_mobile

import android.content.Intent
import android.os.Build
import android.os.Bundle
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val VOICE_CHANNEL = "com.kyro.kyro_mobile/voice_service"
    private val WAKE_CHANNEL = "com.kyro.kyro_mobile/wake_word"
    private var wakeChannel: MethodChannel? = null
    private var pendingOpenVoice: Boolean = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (intent?.getBooleanExtra("open_voice", false) == true) {
            pendingOpenVoice = true
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (intent.getBooleanExtra("open_voice", false)) {
            wakeChannel?.invokeMethod("onWakeWordDetected", null)
        }
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, VOICE_CHANNEL).setMethodCallHandler { call, result ->
            when (call.method) {
                "start" -> {
                    val agentName = call.argument<String>("agent_name") ?: "Atlas"
                    val intent = Intent(this, VoiceCallForegroundService::class.java).apply {
                        action = VoiceCallForegroundService.ACTION_START
                        putExtra("agent_name", agentName)
                    }
                    try {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intent)
                        else startService(intent)
                        result.success(true)
                    } catch (_: Exception) {
                        result.success(false)
                    }
                }
                "stop" -> {
                    val intent = Intent(this, VoiceCallForegroundService::class.java).apply {
                        action = VoiceCallForegroundService.ACTION_STOP
                    }
                    try {
                        startService(intent)
                        result.success(true)
                    } catch (_: Exception) {
                        result.success(false)
                    }
                }
                else -> result.notImplemented()
            }
        }

        wakeChannel = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, WAKE_CHANNEL).also { ch ->
            ch.setMethodCallHandler { call, result ->
                when (call.method) {
                    "start" -> {
                        val kw = call.argument<String>("keyword") ?: "Atlas"
                        val intent = Intent(this, WakeWordForegroundService::class.java).apply {
                            action = WakeWordForegroundService.ACTION_START
                            putExtra("keyword", kw)
                        }
                        try {
                            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intent)
                            else startService(intent)
                            result.success(true)
                        } catch (_: Exception) {
                            result.success(false)
                        }
                    }
                    "stop" -> {
                        val intent = Intent(this, WakeWordForegroundService::class.java).apply {
                            action = WakeWordForegroundService.ACTION_STOP
                        }
                        try {
                            startService(intent)
                            result.success(true)
                        } catch (_: Exception) {
                            result.success(false)
                        }
                    }
                    "consumePendingWake" -> {
                        val was = pendingOpenVoice
                        pendingOpenVoice = false
                        result.success(was)
                    }
                    else -> result.notImplemented()
                }
            }
        }
    }
}
