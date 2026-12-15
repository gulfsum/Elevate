// Capacitor plugin: receives today's Daily Thought from the app and stores it for the Home Screen widget.
// Only the thought text, its source, the date and the language are stored. Never mood, journal or programme data.
package com.elevateproject.eunoia;

import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import org.json.JSONObject;

@CapacitorPlugin(name = "EunoiaWidget")
public class EunoiaWidgetPlugin extends Plugin {
    @PluginMethod
    public void setThought(PluginCall call) {
        String text = call.getString("text");
        if (text == null || text.trim().isEmpty()) { call.reject("Missing thought text"); return; }
        try {
            JSONObject json = new JSONObject()
                .put("text", text)
                .put("source", call.getString("source", ""))
                .put("date", call.getString("date", ""))
                .put("lang", call.getString("lang", "en"))
                .put("rtl", Boolean.TRUE.equals(call.getBoolean("rtl", false)))
                .put("caption", call.getString("caption", "A thought for today"));
            Context ctx = getContext();
            ctx.getSharedPreferences(ThoughtWidgetProvider.PREFS, 0).edit().putString(ThoughtWidgetProvider.KEY, json.toString()).apply();
            AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
            int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, ThoughtWidgetProvider.class));
            ThoughtWidgetProvider.render(ctx, mgr, ids);
            call.resolve();
        } catch (Exception e) {
            call.reject("Couldn't save the thought", e);
        }
    }
}
