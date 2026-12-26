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

    fun launchPendingIntent(context: Context, reqCode: Int): PendingIntent {
        val intent = context.packageManager.getLaunchIntentForPackage(context.packageName)
            ?: Intent(context, MainActivity::class.java)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        val flags = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        else PendingIntent.FLAG_UPDATE_CURRENT
        return PendingIntent.getActivity(context, reqCode, intent, flags)
    }
}

class AtlasCompactWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val name = KyroWidgetHelper.getStr(context, "agent_name", "Atlas")
        val status = KyroWidgetHelper.getStr(context, "server_status", "Prêt")
        val pi = KyroWidgetHelper.launchPendingIntent(context, 2001)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_compact)
            rv.setTextViewText(R.id.widget_title, name)
            rv.setTextViewText(R.id.widget_status, status)
            rv.setTextViewText(R.id.widget_btn_speak, "Parler")
            rv.setOnClickPendingIntent(R.id.widget_root, pi)
            rv.setOnClickPendingIntent(R.id.widget_btn_speak, pi)
            mgr.updateAppWidget(id, rv)
        }
    }
}

class AtlasBarWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val name = KyroWidgetHelper.getStr(context, "agent_name", "Atlas")
        val pi = KyroWidgetHelper.launchPendingIntent(context, 2002)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_bar)
            rv.setTextViewText(R.id.widget_prompt, "Demander à $name...")
            rv.setTextViewText(R.id.widget_btn_speak, "Parler")
            rv.setOnClickPendingIntent(R.id.widget_root, pi)
            rv.setOnClickPendingIntent(R.id.widget_btn_speak, pi)
            mgr.updateAppWidget(id, rv)
        }
    }
}

class AtlasActionsWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val name = KyroWidgetHelper.getStr(context, "agent_name", "Atlas")
        val status = KyroWidgetHelper.getStr(context, "server_status", "Prêt")
        val sub = KyroWidgetHelper.getStr(context, "server_sub", "Serveur en ligne")
        val pi = KyroWidgetHelper.launchPendingIntent(context, 2003)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_actions)
            rv.setTextViewText(R.id.widget_title, name)
            rv.setTextViewText(R.id.widget_status, status)
            rv.setTextViewText(R.id.widget_sub, sub)
            rv.setTextViewText(R.id.widget_btn_speak, "Parler")
            rv.setOnClickPendingIntent(R.id.widget_root, pi)
            rv.setOnClickPendingIntent(R.id.widget_btn_speak, pi)
            mgr.updateAppWidget(id, rv)
        }
    }
}

class AtlasStatusWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) {
        val cpu = KyroWidgetHelper.getStr(context, "cpu", "CPU —")
        val ram = KyroWidgetHelper.getStr(context, "ram", "RAM —")
        val tasks = KyroWidgetHelper.getStr(context, "tasks_count", "0 tâches")
        val pi = KyroWidgetHelper.launchPendingIntent(context, 2004)
        for (id in ids) {
            val rv = RemoteViews(context.packageName, R.layout.kyro_widget_status)
            rv.setTextViewText(R.id.widget_cpu, cpu)
            rv.setTextViewText(R.id.widget_ram, ram)
            rv.setTextViewText(R.id.widget_tasks, tasks)
            rv.setOnClickPendingIntent(R.id.widget_root, pi)
            mgr.updateAppWidget(id, rv)
        }
    }
}
