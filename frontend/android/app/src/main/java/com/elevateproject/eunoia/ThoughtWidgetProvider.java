// Home Screen widget: "A thought for today". Right to left when the thought is Arabic. Shows a gentle line instead of a
// stale thought if the app hasn't been opened today. Only the thought text and its source are ever stored.
package com.elevateproject.eunoia;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.view.View;
import android.widget.RemoteViews;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import org.json.JSONObject;

public class ThoughtWidgetProvider extends AppWidgetProvider {
    public static final String PREFS = "eunoia_widget";
    public static final String KEY = "eunoia.thought";

    @Override
    public void onUpdate(Context context, AppWidgetManager mgr, int[] ids) {
        render(context, mgr, ids);
    }

    public static void render(Context context, AppWidgetManager mgr, int[] ids) {
        String raw = context.getSharedPreferences(PREFS, 0).getString(KEY, null);
        JSONObject o = null;
        try { if (raw != null) o = new JSONObject(raw); } catch (Exception ignored) { }
        String today = new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
        boolean rtl = o != null && o.optBoolean("rtl");
        boolean fresh = o != null && today.equals(o.optString("date"));
        String text = fresh ? o.optString("text")
            : rtl ? "افتح EUNOIA لترى فكرة اليوم."
            : o != null ? "Open EUNOIA for today's thought." : "Rest is not something you have to earn.";
        Intent launch = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
        PendingIntent open = PendingIntent.getActivity(context, 0, launch != null ? launch : new Intent(),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        for (int id : ids) {
            RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_thought);
            v.setTextViewText(R.id.caption, o != null ? o.optString("caption", "A thought for today") : "A thought for today");
            v.setTextViewText(R.id.thought, rtl ? "«" + text + "»" : "“" + text + "”");
            v.setTextViewText(R.id.source, fresh ? o.optString("source") : "EUNOIA");
            v.setInt(R.id.root, "setLayoutDirection", rtl ? View.LAYOUT_DIRECTION_RTL : View.LAYOUT_DIRECTION_LTR);
            v.setOnClickPendingIntent(R.id.root, open);
            mgr.updateAppWidget(id, v);
        }
    }
}
