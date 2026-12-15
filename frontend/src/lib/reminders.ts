/**
 * Gentle reminders: an evening (or morning) check-in nudge and the morning Daily Thought.
 *
 * In the iPhone and Android apps (Capacitor) they are local notifications: scheduled on the device, so nothing about
 * how someone feels leaves the phone to make them work. We schedule the next 14 days, each with a different gentle line,
 * and top the schedule up whenever the app opens. Tapping one opens Home with the check-in ready.
 * In a web browser there is no reliable way to schedule them, so the settings are saved and apply in the app.
 *
 * Wording rules: never streaks, never guilt, never "you haven't…", nothing about health in the lock-screen text.
 */
import { Capacitor } from "@capacitor/core";
import { LocalNotifications } from "@capacitor/local-notifications";
import { t as tr } from "./i18n";

export interface ReminderPrefs {
  enabled: boolean;
  checkin_reminder: boolean;
  checkin_time?: string;   // "20:30"
  daily_thought: boolean;
  time: string;            // Daily Thought time, "09:00"
  quiet_weekends: boolean;
}

export const CHECKIN_LINES = [
  "How was today, really? One tap is enough.",
  "A quiet moment for you, whenever you're ready.",
  "Before the day ends: how are you feeling?",
  "No need to do anything big. Just a gentle check-in.",
  "However today went, you're welcome here.",
  "Take a breath. How are you, right now?",
  "A soft end to the day: one tap to check in.",
];
export const THOUGHT_LINES = ["Today's thought is ready whenever you are.", "A small thought for your morning."];

const CHECKIN_ID = 1000;   // 1000..1013
const THOUGHT_ID = 2000;   // 2000..2013
const DAYS = 14;

export const isNativeApp = () => {
  try { return Capacitor.isNativePlatform(); } catch { return false; }
};

/** Pure planning step (tested): the next N reminder times and their text, skipping weekends if asked. */
export function plan(p: ReminderPrefs, from: Date = new Date(), days = DAYS) {
  const out: { id: number; at: Date; title: string; body: string; href: string; kind: "checkin" | "thought" }[] = [];
  if (!p.enabled) return out;
  // UAE weekend is Saturday and Sunday, as in most places.
  const weekend = (d: Date) => d.getDay() === 0 || d.getDay() === 6;
  const add = (kind: "checkin" | "thought", hhmm: string, base: number, lines: string[], href: string) => {
    const [h, m] = hhmm.split(":").map(Number);
    for (let i = 0; i < days; i++) {
      const at = new Date(from.getFullYear(), from.getMonth(), from.getDate() + i, h, m, 0, 0);
      if (at <= from || (p.quiet_weekends && weekend(at))) continue;
      const seq = Math.floor(at.getTime() / 86_400_000);
      out.push({ id: base + i, at, kind, href, title: "EUNOIA", body: tr(lines[seq % lines.length]) });
    }
  };
  if (p.checkin_reminder) add("checkin", p.checkin_time || "20:30", CHECKIN_ID, CHECKIN_LINES, "/dashboard?checkin=1");
  if (p.daily_thought) add("thought", p.time || "09:00", THOUGHT_ID, THOUGHT_LINES, "/dashboard");
  return out.sort((a, b) => a.at.getTime() - b.at.getTime());
}

async function cancelAll() {
  const ids = [...Array(DAYS).keys()].flatMap((i) => [{ id: CHECKIN_ID + i }, { id: THOUGHT_ID + i }]);
  await LocalNotifications.cancel({ notifications: ids }).catch(() => null);
}

/** Ask for permission (only when someone turns a reminder on) and schedule. Returns whether they'll arrive. */
export async function enableReminders(p: ReminderPrefs): Promise<"scheduled" | "denied" | "web"> {
  if (!isNativeApp()) return "web";
  let perm = await LocalNotifications.checkPermissions();
  if (perm.display === "prompt" || perm.display === "prompt-with-rationale") perm = await LocalNotifications.requestPermissions();
  if (perm.display !== "granted") return "denied";
  await schedule(p);
  return "scheduled";
}

export async function schedule(p: ReminderPrefs) {
  if (!isNativeApp()) return;
  await cancelAll();
  const items = plan(p);
  if (!items.length) return;
  await LocalNotifications.schedule({
    notifications: items.map((x) => ({ id: x.id, title: x.title, body: x.body, schedule: { at: x.at, allowWhileIdle: true }, extra: { href: x.href } })),
  });
}

/** Called when the app opens: tops up the 14-day schedule and routes taps to the right screen. */
let listening = false;
export async function refreshReminders(p: ReminderPrefs | null, go: (href: string) => void) {
  if (!isNativeApp()) return;
  if (!listening) {
    listening = true;
    LocalNotifications.addListener("localNotificationActionPerformed", (a) => go(a.notification.extra?.href || "/dashboard"));
  }
  if (p) await schedule(p);
}

/** Preview only: lets people see a reminder without waiting for it (shown inside the page). */
export function previewReminder(kind: "checkin" | "thought" = "checkin") {
  const lines = kind === "checkin" ? CHECKIN_LINES : THOUGHT_LINES;
  const body = tr(lines[Math.floor(Date.now() / 86_400_000) % lines.length]);
  window.dispatchEvent(new CustomEvent("eunoia:reminder-preview", { detail: { title: "EUNOIA", body, href: kind === "checkin" ? "/dashboard?checkin=1" : "/dashboard" } }));
}
