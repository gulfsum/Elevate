// Home Screen widget: "A thought for today". Right to left when the thought is Arabic. Shows a gentle line instead of a
// stale thought if the app hasn't been opened today.
package com.elevateproject.eunoia

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.content.Intent
import android.view.View
import android.widget.RemoteViews
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class ThoughtWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, mgr: AppWidgetManager, ids: IntArray) = render(context, mgr, ids)

    companion object {
        const val PREFS = "eunoia_widget"
        const val KEY = "eunoia.thought"

        fun render(context: Context, mgr: AppWidgetManager, ids: IntArray) {
            val raw = context.getSharedPreferences(PREFS, 0).getString(KEY, null)
            val o = raw?.let { runCatching { JSONObject(it) }.getOrNull() }
            val today = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())
            val rtl = o?.optBoolean("rtl") ?: false
            val fresh = o != null && o.optString("date") == today
            val text = when {
                fresh -> o!!.optString("text")
                rtl -> "افتح EUNOIA لترى فكرة اليوم."
                o != null -> "Open EUNOIA for today's thought."
                else -> "Rest is not something you have to earn."
            }
            val open = PendingIntent.getActivity(context, 0,
                context.packageManager.getLaunchIntentForPackage(context.packageName) ?: Intent(),
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
            for (id in ids) {
                val v = RemoteViews(context.packageName, R.layout.widget_thought)
                v.setTextViewText(R.id.caption, o?.optString("caption") ?: "A thought for today")
                v.setTextViewText(R.id.thought, if (rtl) "«$text»" else "“$text”")
                v.setTextViewText(R.id.source, if (fresh) o!!.optString("source") else "EUNOIA")
                v.setInt(R.id.root, "setLayoutDirection", if (rtl) View.LAYOUT_DIRECTION_RTL else View.LAYOUT_DIRECTION_LTR)
                v.setOnClickPendingIntent(R.id.root, open)
                mgr.updateAppWidget(id, v)
            }
        }
    }
}
