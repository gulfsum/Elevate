/**
 * Home Screen widget: shows today's Daily Thought.
 *
 * The widget itself is native (WidgetKit on iPhone, an App Widget on Android; see mobile/README.md). It can't call the
 * API, so the app hands it today's thought through a small Capacitor plugin ("EunoiaWidget") that writes to storage
 * shared with the widget (an App Group on iOS, SharedPreferences on Android) and asks the system to redraw it.
 * Only the thought text is shared: nothing about mood, journal or programme ever reaches the widget.
 */
import { registerPlugin } from "@capacitor/core";
import { isNativeApp } from "./reminders";
import { getLocale, isRtl, t as tr } from "./i18n";

export interface WidgetThought {
  text: string;
  source: string;
  date: string;    // YYYY-MM-DD, so the widget can fall back to a gentle line if it goes stale
  lang: "en" | "ar";
  rtl: boolean;
  caption: string; // "A thought for today", in the same language
}

interface EunoiaWidgetPlugin {
  setThought(t: WidgetThought): Promise<void>;
}
const EunoiaWidget = registerPlugin<EunoiaWidgetPlugin>("EunoiaWidget");

export function widgetPayload(thought: { text: string; author?: string | null; source?: string | null }, day = new Date()): WidgetThought {
  const l = getLocale();
  return {
    text: thought.text,
    source: thought.author ?? tr(thought.source ?? "An original EUNOIA reflection"),
    // The phone's own calendar day (not UTC), the same day the widget compares against.
    date: `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, "0")}-${String(day.getDate()).padStart(2, "0")}`,
    lang: l, rtl: isRtl(l), caption: tr("A thought for today"),
  };
}

let last = "";
export async function syncThoughtWidget(thought: { text: string; author?: string | null; source?: string | null } | null | undefined) {
  if (!thought || !isNativeApp()) return;
  const p = widgetPayload(thought);
  const key = `${p.date}|${p.lang}|${p.text}`;
  if (key === last) return;
  last = key;
  await EunoiaWidget.setThought(p).catch(() => { last = ""; });
}
