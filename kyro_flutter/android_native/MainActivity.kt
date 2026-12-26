package com.kyro.kyro_mobile

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import kotlin.concurrent.thread

class MainActivity : FlutterActivity() {
    private val VOICE_CHANNEL = "com.kyro.kyro_mobile/voice_service"
    private val WAKE_CHANNEL = "com.kyro.kyro_mobile/wake_word"
    private val PHONE_CHANNEL = "com.kyro.kyro_mobile/phone_control"
    private val REQ_MIC = 4041
    private var wakeChannel: MethodChannel? = null
    private var pendingMicResult: MethodChannel.Result? = null
    private var pendingOpenVoice: Boolean = false

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQ_MIC) {
            val granted = grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED
            pendingMicResult?.success(granted)
            pendingMicResult = null
        }
    }

    private fun playWakeChime() {
        try {
            val tg = ToneGenerator(AudioManager.STREAM_MUSIC, 85)
            tg.startTone(ToneGenerator.TONE_PROP_BEEP2, 160)
            Handler(Looper.getMainLooper()).postDelayed({
                try { tg.release() } catch (_: Exception) {}
            }, 350)
        } catch (_: Exception) {}
    }

    private fun forceLoudSpeaker() {
        try {
            val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
            am.mode = AudioManager.MODE_NORMAL
            @Suppress("DEPRECATION")
            am.isSpeakerphoneOn = true
        } catch (_: Exception) {}
    }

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
                    forceLoudSpeaker()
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
                "setSpeakerLoud" -> {
                    forceLoudSpeaker()
                    result.success(true)
                }
                "playChime" -> {
                    playWakeChime()
                    result.success(true)
                }
                else -> result.notImplemented()
            }
        }

        wakeChannel = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, WAKE_CHANNEL).also { ch ->
            ch.setMethodCallHandler { call, result ->
                when (call.method) {
                    "start" -> {
                        val hasMic = Build.VERSION.SDK_INT < Build.VERSION_CODES.M ||
                            checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) ==
                            android.content.pm.PackageManager.PERMISSION_GRANTED
                        if (!hasMic) {
                            result.success(false)
                            return@setMethodCallHandler
                        }
                        val kw = call.argument<String>("keyword") ?: "Atlas"
                        val intent = Intent(this, WakeWordForegroundService::class.java).apply {
                            action = WakeWordForegroundService.ACTION_START
                            putExtra("keyword", kw)
                        }
                        try {
                            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intent)
                            else startService(intent)
                            result.success(true)
                        } catch (_: Throwable) {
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
                    "hasMicPermission" -> {
                        val hasMic = Build.VERSION.SDK_INT < Build.VERSION_CODES.M ||
                            checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                        result.success(hasMic)
                    }
                    "requestMicPermission" -> {
                        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M ||
                            checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                        ) {
                            result.success(true)
                        } else {
                            pendingMicResult = result
                            val perms = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                                arrayOf(Manifest.permission.RECORD_AUDIO, Manifest.permission.POST_NOTIFICATIONS)
                            } else {
                                arrayOf(Manifest.permission.RECORD_AUDIO)
                            }
                            requestPermissions(perms, REQ_MIC)
                        }
                    }
                    else -> result.notImplemented()
                }
            }
        }

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, PHONE_CHANNEL).setMethodCallHandler { call, result ->
            when (call.method) {
                "executeActions" -> {
                    @Suppress("UNCHECKED_CAST")
                    val actions = call.argument<List<Map<String, Any?>>>("actions") ?: emptyList()
                    val mainHandler = Handler(Looper.getMainLooper())
                    thread(name = "KyroPhoneControl") {
                        val summaries = mutableListOf<String>()
                        var allOk = true
                        var needsA11y = false
                        for (act in actions) {
                            val r = PhoneControlHelper.executeAction(applicationContext, act)
                            if (r["ok"] != true) allOk = false
                            if (r["needs_accessibility"] == true) needsA11y = true
                            val s = r["summary"]?.toString().orEmpty()
                            if (s.isNotEmpty() && !s.startsWith("Pause ")) summaries.add(s)
                        }
                        mainHandler.post {
                            result.success(
                                mapOf(
                                    "ok" to allOk,
                                    "needs_accessibility" to needsA11y,
                                    "summaries" to summaries
                                )
                            )
                        }
                    }
                }
                "isAccessibilityEnabled" -> {
                    result.success(PhoneControlHelper.isAccessibilityEnabled(applicationContext))
                }
                "openAccessibilitySettings" -> {
                    result.success(PhoneControlHelper.openAccessibilitySettings(applicationContext))
                }
                "listApps" -> {
                    result.success(PhoneControlHelper.listLaunchableApps(applicationContext))
                }
                "getScreenTree" -> {
                    val nodes = KyroAccessibilityService.instance?.dumpScreenSummary() ?: emptyList()
                    result.success(nodes)
                }
                else -> result.notImplemented()
            }
        }
    }
}
