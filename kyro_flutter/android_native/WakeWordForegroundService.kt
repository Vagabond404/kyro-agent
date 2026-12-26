package com.kyro.kyro_mobile

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import android.os.VibrationEffect
import android.os.Vibrator
import android.util.Log
import com.k2fsa.sherpa.onnx.FeatureConfig
import com.k2fsa.sherpa.onnx.KeywordSpotter
import com.k2fsa.sherpa.onnx.KeywordSpotterConfig
import com.k2fsa.sherpa.onnx.OnlineModelConfig
import com.k2fsa.sherpa.onnx.OnlineTransducerModelConfig
import java.io.File
import java.io.FileOutputStream
import java.util.concurrent.atomic.AtomicBoolean

class WakeWordForegroundService : Service() {
    private val running = AtomicBoolean(false)
    private var workerThread: Thread? = null
    private var wakeLock: PowerManager.WakeLock? = null
    private var spotter: KeywordSpotter? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            savePrefs(enabled = false, keyword = null)
            stopWorker()
            releaseWakeLock()
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
            return START_NOT_STICKY
        }

        // Android 14/15 hard-crashes with SecurityException / MissingForegroundServiceTypeException
        // if we start a microphone foreground service before RECORD_AUDIO is granted.
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M &&
            checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED
        ) {
            Log.w(TAG, "RECORD_AUDIO not granted yet; stopping WakeWordForegroundService cleanly.")
            stopSelf()
            return START_NOT_STICKY
        }

        val keyword = intent?.getStringExtra("keyword")?.trim()?.takeIf { it.isNotEmpty() }
            ?: loadKeyword()
        savePrefs(enabled = true, keyword = keyword)

        createChannel()
        val notif = buildNotification(keyword)
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                startForeground(NOTIF_ID, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
            } else {
                startForeground(NOTIF_ID, notif)
            }
        } catch (t: Throwable) {
            Log.e(TAG, "startForeground failed safely: ${t.message}")
            stopSelf()
            return START_NOT_STICKY
        }

        acquireWakeLock()
        stopWorker()
        startWorker(keyword)
        return START_STICKY
    }

    private fun startWorker(keyword: String) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M &&
            checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED
        ) {
            Log.w(TAG, "RECORD_AUDIO permission not granted; wake word idle.")
            return
        }

        running.set(true)
        workerThread = Thread {
            try {
                val modelDir = ensureModelExtracted()
                val kwFile = buildKeywordsFile(modelDir, keyword)
                val kws = createSpotter(modelDir, kwFile)
                spotter = kws
                val stream = kws.createStream()

                val sampleRate = 16000
                val minBuf = AudioRecord.getMinBufferSize(
                    sampleRate,
                    AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT
                ).coerceAtLeast(3200)
                val chunkSamples = 1600 // 100ms chunks
                val shortBuf = ShortArray(chunkSamples)
                val floatBuf = FloatArray(chunkSamples)

                var recorder: AudioRecord? = null
                var lastTriggerMs = 0L

                while (running.get()) {
                    // Yield mic cleanly while a live voice call is active
                    if (VoiceCallForegroundService.isCallActive) {
                        try {
                            recorder?.stop()
                            recorder?.release()
                        } catch (_: Exception) {}
                        recorder = null
                        Thread.sleep(300)
                        continue
                    }

                    if (recorder == null) {
                        recorder = try {
                            AudioRecord(
                                MediaRecorder.AudioSource.VOICE_RECOGNITION,
                                sampleRate,
                                AudioFormat.CHANNEL_IN_MONO,
                                AudioFormat.ENCODING_PCM_16BIT,
                                minBuf * 2
                            ).also { it.startRecording() }
                        } catch (e: Exception) {
                            Log.e(TAG, "AudioRecord init failed: ${e.message}")
                            Thread.sleep(1000)
                            null
                        }
                        if (recorder == null) continue
                    }

                    val read = recorder.read(shortBuf, 0, shortBuf.size)
                    if (read <= 0) {
                        Thread.sleep(20)
                        continue
                    }
                    for (i in 0 until read) {
                        floatBuf[i] = shortBuf[i] / 32768.0f
                    }
                    val slice = if (read == floatBuf.size) floatBuf else floatBuf.copyOf(read)
                    stream.acceptWaveform(slice, sampleRate)
                    while (kws.isReady(stream)) {
                        kws.decode(stream)
                    }
                    val detected = kws.getResult(stream).keyword.trim()
                    if (detected.isNotEmpty()) {
                        val now = System.currentTimeMillis()
                        kws.reset(stream)
                        if (now - lastTriggerMs > 3000L) {
                            lastTriggerMs = now
                            Log.i(TAG, "Wake word detected: $detected")
                            try {
                                recorder.stop()
                                recorder.release()
                            } catch (_: Exception) {}
                            recorder = null
                            onWakeTriggered(keyword)
                            Thread.sleep(1500)
                        }
                    }
                }

                try {
                    recorder?.stop()
                    recorder?.release()
                } catch (_: Exception) {}
                try {
                    stream.release()
                    kws.release()
                } catch (_: Exception) {}
                spotter = null
            } catch (t: Throwable) {
                Log.e(TAG, "WakeWord worker error: ${t.message}", t)
            }
        }.apply {
            name = "KyroWakeWordThread"
            priority = Thread.MIN_PRIORITY + 1
            start()
        }
    }

    private fun stopWorker() {
        running.set(false)
        try {
            workerThread?.join(600)
        } catch (_: Exception) {}
        workerThread = null
    }

    private fun ensureModelExtracted(): File {
        val dir = File(filesDir, "kws")
        if (!dir.exists()) dir.mkdirs()
        val required = listOf(
            "encoder.int8.onnx",
            "decoder.int8.onnx",
            "joiner.int8.onnx",
            "tokens.txt"
        )
        for (name in required) {
            val outFile = File(dir, name)
            if (!outFile.exists() || outFile.length() == 0L) {
                assets.open("kws/$name").use { inp ->
                    FileOutputStream(outFile).use { out ->
                        inp.copyTo(out)
                    }
                }
            }
        }
        return dir
    }

    private fun buildKeywordsFile(modelDir: File, rawKeyword: String): File {
        val tokenSet = HashSet<String>()
        File(modelDir, "tokens.txt").forEachLine { line ->
            val piece = line.trim().split(Regex("\\s+")).firstOrNull()
            if (!piece.isNullOrEmpty()) tokenSet.add(piece)
        }

        fun tokenizePhrase(phrase: String): String {
            val words = phrase.uppercase()
                .replace(Regex("[^A-Z0-9 ]"), " ")
                .trim()
                .split(Regex("\\s+"))
                .filter { it.isNotEmpty() }
            val pieces = mutableListOf<String>()
            for (w in words) {
                val target = "\u2581$w"
                var i = 0
                while (i < target.length) {
                    var matched: String? = null
                    var end = target.length
                    while (end > i) {
                        val sub = target.substring(i, end)
                        if (tokenSet.contains(sub)) {
                            matched = sub
                            break
                        }
                        end--
                    }
                    if (matched != null) {
                        pieces.add(matched)
                        i = end
                    } else {
                        i++
                    }
                }
            }
            return pieces.joinToString(" ")
        }

        val clean = rawKeyword.trim().ifEmpty { "Atlas" }
        val phrases = linkedSetOf(clean, "HEY $clean", "OK $clean", "HELLO $clean")
        val lines = mutableListOf<String>()
        for (p in phrases) {
            val tok = tokenizePhrase(p)
            // Sherpa-ONNX C++ parser splits lines on whitespace and calls exit(-1) on spaces after '@'!
            val safeLabel = p.replace(Regex("[^A-Za-z0-9]+"), "_").trim('_').ifEmpty { "Atlas" }
            if (tok.isNotBlank()) {
                lines.add("$tok :1.2 #0.20 @$safeLabel")
            }
        }
        if (lines.isEmpty()) {
            lines.add("\u2581AT LA S :1.2 #0.20 @Atlas")
        }
        val kwFile = File(modelDir, "keywords.txt")
        kwFile.writeText(lines.joinToString("\n") + "\n")
        return kwFile
    }

    private fun createSpotter(modelDir: File, kwFile: File): KeywordSpotter {
        val transducer = OnlineTransducerModelConfig(
            encoder = File(modelDir, "encoder.int8.onnx").absolutePath,
            decoder = File(modelDir, "decoder.int8.onnx").absolutePath,
            joiner = File(modelDir, "joiner.int8.onnx").absolutePath,
        )
        val modelConfig = OnlineModelConfig(
            transducer = transducer,
            tokens = File(modelDir, "tokens.txt").absolutePath,
            numThreads = 2,
            provider = "cpu",
            modelType = "zipformer",
        )
        val config = KeywordSpotterConfig(
            featConfig = FeatureConfig(sampleRate = 16000, featureDim = 80),
            modelConfig = modelConfig,
            maxActivePaths = 4,
            keywordsFile = kwFile.absolutePath,
            keywordsScore = 1.2f,
            keywordsThreshold = 0.18f,
        )
        return KeywordSpotter(assetManager = null, config = config)
    }

    private fun onWakeTriggered(keyword: String) {
        try {
            val tg = android.media.ToneGenerator(android.media.AudioManager.STREAM_MUSIC, 85)
            tg.startTone(android.media.ToneGenerator.TONE_PROP_BEEP2, 160)
            android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                try { tg.release() } catch (_: Exception) {}
            }, 350)
        } catch (_: Exception) {}

        try {
            val vib = getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                vib?.vibrate(VibrationEffect.createOneShot(90, VibrationEffect.DEFAULT_AMPLITUDE))
            } else {
                @Suppress("DEPRECATION")
                vib?.vibrate(90)
            }
        } catch (_: Exception) {}

        val launch = Intent(this, MainActivity::class.java).apply {
            action = ACTION_WAKE_TRIGGERED
            putExtra("open_voice", true)
            putExtra("keyword", keyword)
            addFlags(
                Intent.FLAG_ACTIVITY_NEW_TASK or
                    Intent.FLAG_ACTIVITY_SINGLE_TOP or
                    Intent.FLAG_ACTIVITY_CLEAR_TOP or
                    Intent.FLAG_ACTIVITY_REORDER_TO_FRONT
            )
        }
        try {
            startActivity(launch)
        } catch (e: Exception) {
            Log.w(TAG, "Could not launch activity directly: ${e.message}")
        }
    }

    private fun buildNotification(keyword: String): Notification {
        val launch = Intent(this, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }
        val piFlags = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        else PendingIntent.FLAG_UPDATE_CURRENT
        val pi = PendingIntent.getActivity(this, 3001, launch, piFlags)

        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        return builder
            .setContentTitle("Écoute « $keyword » active")
            .setContentText("Dis « $keyword » pour lancer l'appel vocal")
            .setSmallIcon(applicationInfo.icon)
            .setOngoing(true)
            .setContentIntent(pi)
            .build()
    }

    private fun createChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NotificationManager::class.java)
            if (nm.getNotificationChannel(CHANNEL_ID) == null) {
                nm.createNotificationChannel(
                    NotificationChannel(
                        CHANNEL_ID,
                        "Écoute mot-clé Atlas (Sherpa-ONNX)",
                        NotificationManager.IMPORTANCE_MIN
                    )
                )
            }
        }
    }

    private fun acquireWakeLock() {
        try {
            if (wakeLock?.isHeld == true) return
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "kyro:WakeWordLock").apply {
                setReferenceCounted(false)
                acquire()
            }
        } catch (_: Exception) {}
    }

    private fun releaseWakeLock() {
        try {
            if (wakeLock?.isHeld == true) wakeLock?.release()
        } catch (_: Exception) {}
        wakeLock = null
    }

    private fun savePrefs(enabled: Boolean, keyword: String?) {
        val sp = getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
        sp.putBoolean("enabled", enabled)
        if (keyword != null) sp.putString("keyword", keyword)
        sp.apply()
    }

    private fun loadKeyword(): String =
        getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("keyword", "Atlas") ?: "Atlas"

    override fun onDestroy() {
        stopWorker()
        releaseWakeLock()
        super.onDestroy()
    }

    companion object {
        private const val TAG = "KyroWakeWord"
        const val PREFS = "kyro_wake_word_prefs"
        const val CHANNEL_ID = "kyro_wake_word_channel"
        const val NOTIF_ID = 4714
        const val ACTION_START = "com.kyro.kyro_mobile.WAKE_START"
        const val ACTION_STOP = "com.kyro.kyro_mobile.WAKE_STOP"
        const val ACTION_WAKE_TRIGGERED = "com.kyro.kyro_mobile.WAKE_TRIGGERED"
    }
}
