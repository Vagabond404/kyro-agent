package com.kyro.kyro_mobile

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.content.Intent
import android.os.Build
import android.widget.RemoteViews

internal object KyroWidgetHelper {
    private const val PREFS_NAME = "HomeWidgetPreferences"

    private fun prefs(context: Context) =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    fun getStr(context: Context, key: String, fallback: String): String =
        prefs(context).getString(key, null)?.takeIf { it.isNotBlank() } ?: fallback

    private fun flags(): Int =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        else PendingIntent.FLAG_UPDATE_CURRENT

    fun openAppIntent(context: Context, reqCode: Int): PendingIntent {
        val intent = Intent(context, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }
        return PendingIntent.getActivity(context, reqCode, intent, flags())
    }

    fun openVoiceIntent(context: Context, reqCode: Int): PendingIntent {
        val intent = Intent(context, MainActivity::class.java).apply {
            putExtra("open_voice", true)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }
        return PendingIntent.getActivity(context, reqCode, intent, flags())
    }

    fun stripLabel(raw: String, prefix: String): String =
        raw.replace(Regex("^$prefix\\s*", RegexOption.IGNORE_CASE), "").trim().ifEmpty { "—" }
}

class AtlasCompactWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val name = KyroWidgetHelper.getStr(context, "agent_name", "Atlas")
        val status = KyroWidgetHelper.getStr(context, "server_status", "Prêt")
        val appPi = KyroWidgetHelper.openAppIntent(context, 2001)
        val voicePi = KyroWidgetHelper.openVoiceIntent(context, 2101)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_compact)
            rv.setTextViewText(R.id.widget_title, name)
            rv.setTextViewText(R.id.widget_status, status)
            rv.setOnClickPendingIntent(R.id.widget_root, appPi)
            rv.setOnClickPendingIntent(R.id.widget_btn_speak, voicePi)
            mgr.updateAppWidget(id, rv)
        }
    }
}

class AtlasBarWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val name = KyroWidgetHelper.getStr(context, "agent_name", "Atlas")
        val appPi = KyroWidgetHelper.openAppIntent(context, 2002)
        val voicePi = KyroWidgetHelper.openVoiceIntent(context, 2102)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_bar)
            rv.setTextViewText(R.id.widget_prompt, "Demander à $name...")
            rv.setOnClickPendingIntent(R.id.widget_root, appPi)
            rv.setOnClickPendingIntent(R.id.widget_btn_chat, appPi)
            rv.setOnClickPendingIntent(R.id.widget_btn_speak, voicePi)
            mgr.updateAppWidget(id, rv)
        }
    }
}

class AtlasActionsWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val name = KyroWidgetHelper.getStr(context, "agent_name", "Atlas")
        val status = KyroWidgetHelper.getStr(context, "server_status", "Prêt")
        val sub = KyroWidgetHelper.getStr(context, "server_sub", "Serveur connecté")
        val appPi = KyroWidgetHelper.openAppIntent(context, 2003)
        val voicePi = KyroWidgetHelper.openVoiceIntent(context, 2103)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_actions)
            rv.setTextViewText(R.id.widget_title, name)
            rv.setTextViewText(R.id.widget_status, status)
            rv.setTextViewText(R.id.widget_sub, sub)
            rv.setOnClickPendingIntent(R.id.widget_root, appPi)
            rv.setOnClickPendingIntent(R.id.widget_btn_chat, appPi)
            rv.setOnClickPendingIntent(R.id.widget_btn_tasks, appPi)
            rv.setOnClickPendingIntent(R.id.widget_btn_speak, voicePi)
            mgr.updateAppWidget(id, rv)
        }
    }
}

class AtlasStatusWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val name = KyroWidgetHelper.getStr(context, "agent_name", "Atlas")
        val cpuRaw = KyroWidgetHelper.getStr(context, "cpu", "CPU —")
        val ramRaw = KyroWidgetHelper.getStr(context, "ram", "RAM —")
        val tasksRaw = KyroWidgetHelper.getStr(context, "tasks_count", "0")
        val cpu = KyroWidgetHelper.stripLabel(cpuRaw, "CPU")
        val ram = KyroWidgetHelper.stripLabel(ramRaw, "RAM")
        val tasks = tasksRaw.replace(Regex("[^0-9]"), "").ifEmpty { "0" }
        val appPi = KyroWidgetHelper.openAppIntent(context, 2004)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_status)
            rv.setTextViewText(R.id.widget_title, "$name Serveur")
            rv.setTextViewText(R.id.widget_cpu, cpu)
            rv.setTextViewText(R.id.widget_ram, ram)
            rv.setTextViewText(R.id.widget_tasks, tasks)
            rv.setOnClickPendingIntent(R.id.widget_root, appPi)
            mgr.updateAppWidget(id, rv)
        }
    }
}
