// Capacitor plugin: receives today's Daily Thought from the web app and stores it for the Home Screen widget.
// Only the thought text and its source are stored. Package: replace with the app's package name.
package com.elevateproject.eunoia

import android.appwidget.AppWidgetManager
import android.content.ComponentName
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.CapacitorPlugin
import org.json.JSONObject

@CapacitorPlugin(name = "EunoiaWidget")
class EunoiaWidgetPlugin : Plugin() {
    @PluginMethod
    fun setThought(call: PluginCall) {
        val text = call.getString("text")
        if (text.isNullOrBlank()) { call.reject("Missing thought text"); return }
        val json = JSONObject()
            .put("text", text)
            .put("source", call.getString("source") ?: "")
            .put("date", call.getString("date") ?: "")
            .put("lang", call.getString("lang") ?: "en")
            .put("rtl", call.getBoolean("rtl") ?: false)
            .put("caption", call.getString("caption") ?: "A thought for today")
        val ctx = context
        ctx.getSharedPreferences(ThoughtWidgetProvider.PREFS, 0).edit().putString(ThoughtWidgetProvider.KEY, json.toString()).apply()
        val mgr = AppWidgetManager.getInstance(ctx)
        val ids = mgr.getAppWidgetIds(ComponentName(ctx, ThoughtWidgetProvider::class.java))
        ThoughtWidgetProvider.render(ctx, mgr, ids)
        call.resolve()
    }
}
