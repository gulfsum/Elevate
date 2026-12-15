"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button, Card, Loading, Notice, PageHeader, cx } from "@/components/ui";
import { get, put } from "@/lib/api";
import { fmtTime, t as tr } from "@/lib/i18n";
import { HomeScreenPreview } from "@/components/WidgetPreview";
import { enableReminders, isNativeApp, previewReminder, schedule } from "@/lib/reminders";
import { useApi } from "@/lib/useApi";

export default function Reminders() {
  return <AppShell><RemindersInner /></AppShell>;
}

function Toggle({ label, hint, on, onChange, id }: { label: string; hint?: string; on: boolean; onChange: (v: boolean) => void; id: string }) {
  return (
    <div className="flex min-h-14 items-center justify-between gap-4 py-2">
      <label htmlFor={id} className="min-w-0"><span className="block text-[16px] text-ink">{label}</span>{hint && <span className="block text-[14px] text-muted">{hint}</span>}</label>
      <button id={id} role="switch" aria-checked={on} onClick={() => onChange(!on)}
        className={cx("relative h-8 w-[52px] shrink-0 rounded-full transition-colors", on ? "bg-primary" : "bg-border-strong/60")}>
        <span aria-hidden="true" className={cx("absolute top-1 h-6 w-6 rounded-full bg-surface shadow transition-all", on ? "start-[24px]" : "start-1")} />
      </button>
    </div>
  );
}

function TimeRow({ label, value, onChange, id }: { label: string; value: string; onChange: (v: string) => void; id: string }) {
  return (
    <div className="flex min-h-12 items-center justify-between gap-4 ps-1">
      <label htmlFor={id} className="text-[15px] text-ink-soft">{label}</label>
      <input id={id} type="time" value={value} onChange={(e) => onChange(e.target.value)} className="min-h-11 rounded-xl border border-border-strong bg-surface px-3 text-[16px] text-ink" />
    </div>
  );
}

function RemindersInner() {
  const [p, setP] = useState<any>(null);
  const [status, setStatus] = useState<string | null>(null);
  const today = useApi<any>("/thoughts/today");
  useEffect(() => { get("/users/me/preferences").then(setP).catch(() => setP(null)); }, []);
  if (!p) return <Loading />;
  const N = p.notifications;
  async function save(notifications: any) {
    const n = { ...p, notifications: { ...notifications, enabled: notifications.checkin_reminder || notifications.daily_thought } };
    setP(n);
    const r = await put("/users/me/preferences", n).catch(() => null);
    if (r) setP(r.preferences ?? r);
    if (n.notifications.enabled) {
      const res = await enableReminders(n.notifications);
      setStatus(res === "denied" ? tr("Notifications are turned off for EUNOIA in your phone's settings, so reminders can't arrive yet.") : tr("Saved."));
    } else { await schedule(n.notifications); setStatus(tr("Reminders are off.")); }
  }
  return (
    <div className="flex flex-col gap-5 pb-4">
      <PageHeader title={tr("Reminders & widget")} subtitle={tr("A gentle nudge if you'd like one, and today's thought on your Home Screen.")} />
      {status && <p role="status" className="sr-only">{status}</p>}

      <Card className="flex flex-col">
        <h2 className="font-sans text-[17px] font-semibold text-ink">{tr("Gentle reminders")}</h2>
        <p className="mt-0.5 text-[14px] text-muted">{tr("Off unless you want them. Never about streaks, and they never say how you feel on your lock screen.")}</p>
        <div className="mt-2 divide-y divide-line">
          <div>
            <Toggle id="r-checkin" label={tr("Evening check-in")} hint={tr("One soft nudge to check in")} on={N.checkin_reminder} onChange={(v) => save({ ...N, checkin_reminder: v })} />
            {N.checkin_reminder && <TimeRow id="r-checkin-t" label={tr("Time")} value={N.checkin_time ?? "20:30"} onChange={(v) => save({ ...N, checkin_time: v })} />}
          </div>
          <div>
            <Toggle id="r-thought" label={tr("Morning Daily Thought")} hint={tr("A short thought to start the day")} on={N.daily_thought && N.enabled} onChange={(v) => save({ ...N, daily_thought: v })} />
            {N.daily_thought && N.enabled && <TimeRow id="r-thought-t" label={tr("Time")} value={N.time ?? "09:00"} onChange={(v) => save({ ...N, time: v })} />}
          </div>
          <Toggle id="r-weekend" label={tr("Quiet on weekends")} on={N.quiet_weekends} onChange={(v) => save({ ...N, quiet_weekends: v })} />
        </div>
        {N.enabled && (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Button size="sm" variant="secondary" onClick={() => previewReminder("checkin")}>{tr("Show me what it looks like")}</Button>
            <span className="text-[14px] text-muted">{N.checkin_reminder ? tr("Next: today at {time}", { time: fmtTime(N.checkin_time ?? "20:30") }) : ""}</span>
          </div>
        )}
        {!isNativeApp() && <div className="mt-3"><Notice>{tr("Reminders arrive through the EUNOIA app on your phone. Your choices here are saved and apply there.")}</Notice></div>}
      </Card>

      <Card className="flex flex-col gap-3">
        <h2 className="font-sans text-[17px] font-semibold text-ink">{tr("Daily Thought widget")}</h2>
        <p className="text-[14px] text-muted">{tr("Today's thought on your Home Screen. It shows only the thought, never anything personal.")}</p>
        <HomeScreenPreview thought={today.data} />
        <ol className="ms-5 list-decimal text-[15px] leading-relaxed text-ink-soft">
          <li>{tr("Touch and hold an empty area of your Home Screen.")}</li>
          <li>{tr("Tap the + button (Edit, then Add Widget on newer iPhones).")}</li>
          <li>{tr("Search for EUNOIA and choose a size.")}</li>
        </ol>
      </Card>
    </div>
  );
}

