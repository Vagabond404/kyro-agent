package com.kyro.kyro_mobile

import android.content.Context
import android.content.Intent
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.net.Uri
import android.os.Build
import android.provider.AlarmClock
import android.provider.Settings
import android.view.KeyEvent
import java.text.Normalizer

object PhoneControlHelper {

    private fun norm(s: String): String {
        val nfd = Normalizer.normalize(s.lowercase().trim(), Normalizer.Form.NFD)
        return nfd.replace(Regex("\\p{InCombiningDiacriticalMarks}+"), "")
            .replace(Regex("[^a-z0-9 ]"), " ")
            .replace(Regex("\\s+"), " ")
            .trim()
    }

    fun isAccessibilityEnabled(ctx: Context): Boolean {
        if (KyroAccessibilityService.instance != null) return true
        return try {
            val enabled = Settings.Secure.getString(
                ctx.contentResolver,
                Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
            ) ?: ""
            enabled.contains(ctx.packageName) && enabled.contains("KyroAccessibilityService")
        } catch (_: Exception) {
            false
        }
    }

    fun openAccessibilitySettings(ctx: Context): Boolean {
        return try {
            val intent = Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            ctx.startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    fun executeAction(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val type = (action["type"]?.toString() ?: "").lowercase().trim()
        return when (type) {
            "set_alarm" -> setAlarm(ctx, action)
            "set_timer" -> setTimer(ctx, action)
            "open_app" -> openApp(ctx, action)
            "open_url" -> openUrl(ctx, action)
            "dial", "call" -> dialNumber(ctx, action)
            "send_sms" -> sendSms(ctx, action)
            "set_volume" -> setVolume(ctx, action)
            "media_control" -> mediaControl(ctx, action)
            "flashlight", "torch" -> setFlashlight(ctx, action)
            "open_settings" -> openSettings(ctx, action)
            "click_text" -> runAccessibilityAction(ctx) { svc ->
                val txt = action["text"]?.toString().orEmpty()
                val ok = svc.clickText(txt)
                mapOf("ok" to ok, "summary" to if (ok) "Clic sur « $txt »" else "Élément « $txt » introuvable")
            }
            "click_point" -> runAccessibilityAction(ctx) { svc ->
                val x = (action["x"] as? Number)?.toFloat() ?: 0f
                val y = (action["y"] as? Number)?.toFloat() ?: 0f
                val ok = svc.clickPoint(x, y)
                mapOf("ok" to ok, "summary" to if (ok) "Clic ($x, $y)" else "Échec du clic")
            }
            "type_text" -> runAccessibilityAction(ctx) { svc ->
                val txt = action["text"]?.toString().orEmpty()
                val ok = svc.typeText(txt)
                mapOf("ok" to ok, "summary" to if (ok) "Texte saisi" else "Aucun champ texte trouvé")
            }
            "scroll" -> runAccessibilityAction(ctx) { svc ->
                val dir = action["direction"]?.toString() ?: "down"
                val ok = svc.scroll(dir)
                mapOf("ok" to ok, "summary" to if (ok) "Défilement ($dir)" else "Échec du défilement")
            }
            "global_action" -> runAccessibilityAction(ctx) { svc ->
                val act = action["action"]?.toString() ?: "home"
                val ok = svc.performGlobal(act)
                mapOf("ok" to ok, "summary" to if (ok) "Action $act" else "Action $act impossible")
            }
            "wait" -> {
                val ms = ((action["ms"] as? Number)?.toLong() ?: 800L).coerceIn(100L, 5000L)
                try { Thread.sleep(ms) } catch (_: Exception) {}
                mapOf("ok" to true, "summary" to "Pause ${ms}ms")
            }
            else -> mapOf("ok" to false, "summary" to "Action inconnue : $type")
        }
    }

    private fun runAccessibilityAction(
        ctx: Context,
        block: (KyroAccessibilityService) -> Map<String, Any?>
    ): Map<String, Any?> {
        val svc = KyroAccessibilityService.instance
        if (svc == null) {
            return mapOf(
                "ok" to false,
                "needs_accessibility" to true,
                "summary" to "Active le service d'accessibilité Atlas dans Paramètres"
            )
        }
        return try {
            block(svc)
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Erreur accessibilité : ${e.message}")
        }
    }

    private fun setAlarm(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val hour = ((action["hour"] as? Number)?.toInt() ?: 7).coerceIn(0, 23)
        val minute = ((action["minute"] as? Number)?.toInt() ?: 0).coerceIn(0, 59)
        val label = action["label"]?.toString()?.trim().orEmpty()
        val intent = Intent(AlarmClock.ACTION_SET_ALARM).apply {
            putExtra(AlarmClock.EXTRA_HOUR, hour)
            putExtra(AlarmClock.EXTRA_MINUTES, minute)
            if (label.isNotEmpty()) putExtra(AlarmClock.EXTRA_MESSAGE, label)
            putExtra(AlarmClock.EXTRA_SKIP_UI, true)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        return try {
            ctx.startActivity(intent)
            val hh = hour.toString().padStart(2, '0')
            val mm = minute.toString().padStart(2, '0')
            mapOf("ok" to true, "summary" to "Alarme réglée à $hh:$mm${if (label.isNotEmpty()) " ($label)" else ""}")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Impossible de créer l'alarme : ${e.message}")
        }
    }

    private fun setTimer(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val seconds = ((action["seconds"] as? Number)?.toInt() ?: 60).coerceIn(1, 86400)
        val label = action["label"]?.toString()?.trim().orEmpty()
        val intent = Intent(AlarmClock.ACTION_SET_TIMER).apply {
            putExtra(AlarmClock.EXTRA_LENGTH, seconds)
            if (label.isNotEmpty()) putExtra(AlarmClock.EXTRA_MESSAGE, label)
            putExtra(AlarmClock.EXTRA_SKIP_UI, true)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        return try {
            ctx.startActivity(intent)
            val mins = seconds / 60
            val rem = seconds % 60
            val durStr = if (mins > 0 && rem > 0) "${mins}m${rem}s" else if (mins > 0) "${mins} min" else "${seconds}s"
            mapOf("ok" to true, "summary" to "Minuteur lancé : $durStr${if (label.isNotEmpty()) " ($label)" else ""}")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Impossible de lancer le minuteur : ${e.message}")
        }
    }

    private fun openApp(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val rawQuery = (action["app_name"] ?: action["package"] ?: "").toString().trim()
        if (rawQuery.isEmpty()) return mapOf("ok" to false, "summary" to "Nom d'application manquant")

        val pm = ctx.packageManager
        // 1. Direct package name launch
        if (rawQuery.contains(".")) {
            pm.getLaunchIntentForPackage(rawQuery)?.let {
                it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                ctx.startActivity(it)
                return mapOf("ok" to true, "summary" to "Application ouverte : $rawQuery")
            }
        }

        // 2. Normalize query & map common French/English aliases
        val qNorm = norm(rawQuery)
        val aliases = mapOf(
            "parametres" to listOf("settings", "parametres"),
            "reglages" to listOf("settings", "parametres"),
            "horloge" to listOf("clock", "horloge", "alarm"),
            "appareil photo" to listOf("camera", "appareil photo"),
            "photo" to listOf("photos", "galerie", "gallery", "camera"),
            "galerie" to listOf("gallery", "photos", "galerie"),
            "calculatrice" to listOf("calculator", "calculatrice"),
            "calendrier" to listOf("calendar", "agenda", "calendrier"),
            "agenda" to listOf("calendar", "agenda", "calendrier"),
            "cartes" to listOf("maps", "google maps", "cartes"),
            "telephone" to listOf("phone", "telephone", "dialer"),
            "sms" to listOf("messages", "messaging", "sms"),
            "mail" to listOf("gmail", "mail", "outlook"),
            "musique" to listOf("spotify", "youtube music", "music", "musique")
        )
        val candidates = (listOf(qNorm) + (aliases[qNorm] ?: emptyList())).distinct()

        val mainIntent = Intent(Intent.ACTION_MAIN, null).apply {
            addCategory(Intent.CATEGORY_LAUNCHER)
        }
        val apps = pm.queryIntentActivities(mainIntent, 0)

        var bestPkg: String? = null
        var bestLabel: String? = null
        var bestScore = 0

        for (ri in apps) {
            val label = ri.loadLabel(pm)?.toString() ?: continue
            val pkg = ri.activityInfo?.packageName ?: continue
            val lNorm = norm(label)
            val pNorm = norm(pkg.substringAfterLast('.'))

            for (cand in candidates) {
                val score = when {
                    lNorm == cand -> 100
                    pNorm == cand -> 92
                    lNorm.startsWith(cand) -> 84
                    lNorm.contains(cand) -> 72
                    cand.contains(lNorm) && lNorm.length >= 3 -> 64
                    pkg.lowercase().contains(cand.replace(" ", "")) && cand.length >= 3 -> 55
                    else -> 0
                }
                if (score > bestScore) {
                    bestScore = score
                    bestPkg = pkg
                    bestLabel = label
                }
            }
        }

        if (bestPkg != null) {
            val launch = pm.getLaunchIntentForPackage(bestPkg)
            if (launch != null) {
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                ctx.startActivity(launch)
                return mapOf("ok" to true, "summary" to "Ouverture de ${bestLabel ?: rawQuery}")
            }
        }
        return mapOf("ok" to false, "summary" to "Application « $rawQuery » introuvable")
    }

    private fun openUrl(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val url = action["url"]?.toString()?.trim().orEmpty()
        if (url.isEmpty()) return mapOf("ok" to false, "summary" to "URL manquante")
        return try {
            val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            ctx.startActivity(intent)
            mapOf("ok" to true, "summary" to "Lien ouvert")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Impossible d'ouvrir le lien : ${e.message}")
        }
    }

    private fun dialNumber(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val num = action["number"]?.toString()?.trim().orEmpty()
        if (num.isEmpty()) return mapOf("ok" to false, "summary" to "Numéro manquant")
        return try {
            val intent = Intent(Intent.ACTION_DIAL, Uri.parse("tel:$num")).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            ctx.startActivity(intent)
            mapOf("ok" to true, "summary" to "Composition de $num")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Erreur appel : ${e.message}")
        }
    }

    private fun sendSms(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val num = action["number"]?.toString()?.trim().orEmpty()
        val body = action["body"]?.toString()?.trim().orEmpty()
        return try {
            val intent = Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:$num")).apply {
                putExtra("sms_body", body)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            ctx.startActivity(intent)
            mapOf("ok" to true, "summary" to "SMS préparé pour $num")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Erreur SMS : ${e.message}")
        }
    }

    private fun setVolume(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        return try {
            val am = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            val maxVol = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
            val level = action["level"]
            if (level is Number) {
                val pct = level.toInt().coerceIn(0, 100)
                val target = (maxVol * pct / 100.0).toInt().coerceIn(0, maxVol)
                am.setStreamVolume(AudioManager.STREAM_MUSIC, target, AudioManager.FLAG_SHOW_UI)
                mapOf("ok" to true, "summary" to "Volume réglé à $pct%")
            } else {
                val cmd = level?.toString()?.lowercase()?.trim().orEmpty()
                when (cmd) {
                    "up", "plus" -> am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_RAISE, AudioManager.FLAG_SHOW_UI)
                    "down", "moins" -> am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_LOWER, AudioManager.FLAG_SHOW_UI)
                    "mute", "silence" -> am.setStreamVolume(AudioManager.STREAM_MUSIC, 0, AudioManager.FLAG_SHOW_UI)
                }
                mapOf("ok" to true, "summary" to "Volume ajusté ($cmd)")
            }
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Erreur volume : ${e.message}")
        }
    }

    private fun mediaControl(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        return try {
            val am = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            val cmd = (action["command"] ?: "play_pause").toString().lowercase().trim()
            val keyCode = when (cmd) {
                "play_pause", "play", "pause", "toggle" -> KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE
                "next", "suivant" -> KeyEvent.KEYCODE_MEDIA_NEXT
                "previous", "prev", "precedent" -> KeyEvent.KEYCODE_MEDIA_PREVIOUS
                "stop" -> KeyEvent.KEYCODE_MEDIA_STOP
                else -> KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE
            }
            am.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, keyCode))
            am.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, keyCode))
            mapOf("ok" to true, "summary" to "Contrôle média : $cmd")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Erreur média : ${e.message}")
        }
    }

    private fun setFlashlight(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M) {
            return mapOf("ok" to false, "summary" to "Android trop ancien pour la lampe torche")
        }
        val on = action["on"] == true || action["on"]?.toString()?.lowercase() in listOf("true", "1", "on")
        return try {
            val cm = ctx.getSystemService(Context.CAMERA_SERVICE) as CameraManager
            val camId = cm.cameraIdList.firstOrNull { id ->
                cm.getCameraCharacteristics(id).get(CameraCharacteristics.FLASH_INFO_AVAILABLE) == true
            } ?: return mapOf("ok" to false, "summary" to "Aucun flash détecté")
            cm.setTorchMode(camId, on)
            mapOf("ok" to true, "summary" to if (on) "Lampe torche allumée" else "Lampe torche éteinte")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Erreur lampe torche : ${e.message}")
        }
    }

    private fun openSettings(ctx: Context, action: Map<String, Any?>): Map<String, Any?> {
        val panel = (action["panel"] ?: "main").toString().lowercase().trim()
        val act = when (panel) {
            "wifi" -> Settings.ACTION_WIFI_SETTINGS
            "bluetooth" -> Settings.ACTION_BLUETOOTH_SETTINGS
            "display", "ecran" -> Settings.ACTION_DISPLAY_SETTINGS
            "sound", "son" -> Settings.ACTION_SOUND_SETTINGS
            "battery", "batterie" -> Settings.ACTION_BATTERY_SAVER_SETTINGS
            "accessibility", "accessibilite" -> Settings.ACTION_ACCESSIBILITY_SETTINGS
            else -> Settings.ACTION_SETTINGS
        }
        return try {
            val intent = Intent(act).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) }
            ctx.startActivity(intent)
            mapOf("ok" to true, "summary" to "Paramètres ($panel) ouverts")
        } catch (e: Exception) {
            mapOf("ok" to false, "summary" to "Erreur paramètres : ${e.message}")
        }
    }

    fun listLaunchableApps(ctx: Context): List<String> {
        val pm = ctx.packageManager
        val mainIntent = Intent(Intent.ACTION_MAIN, null).apply {
            addCategory(Intent.CATEGORY_LAUNCHER)
        }
        return pm.queryIntentActivities(mainIntent, 0)
            .mapNotNull { it.loadLabel(pm)?.toString()?.trim() }
            .filter { it.isNotEmpty() }
            .distinct()
            .sorted()
    }
}
