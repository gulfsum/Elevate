import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import { AR } from "@/locales/ar";
import { fmtTime, getLocale, setLocale, t } from "@/lib/i18n";
import { HELP_WITH, firstStepFor, homeLine } from "@/lib/personal";
import { CHECKIN_LINES, THOUGHT_LINES, plan } from "@/lib/reminders";
import { widgetPayload } from "@/lib/widget";

const files = (d: string): string[] => readdirSync(d).flatMap((f) => {
  const p = join(d, f);
  return statSync(p).isDirectory() ? files(p) : /\.tsx?$/.test(f) ? [p] : [];
});
// Everything the app passes to tr()/t() as a literal string.
const KEYS = new Set<string>();
for (const f of files(join(__dirname, "../src")).filter((f) => !f.includes("/admin/") && !f.includes("/locales/"))) {
  for (const m of readFileSync(f, "utf8").matchAll(/\btr?\(\s*"((?:[^"\\]|\\.)*)"/g)) KEYS.add(JSON.parse(`"${m[1]}"`));
}
// Brand, instrument names and codes stay as they are.
const KEEP = new Set(["GAD-7", "PHQ-9", "PCL-5", "RSES", "AE", "SA", "GB", "US", "XX", "1px solid var(--color-border)"]);

afterEach(() => setLocale("en"));

describe("Arabic translation", () => {
  it("has an Arabic string for every piece of app text", () => {
    const missing = [...KEYS].filter((k) => !KEEP.has(k) && !(k in AR) && /[A-Za-z]/.test(k));
    expect(missing).toEqual([]);
  });
  it("keeps every {placeholder} in the Arabic", () => {
    const bad = Object.entries(AR).filter(([k, v]) => [...k.matchAll(/\{(\w+)\}/g)].some((m) => !v.includes(`{${m[1]}}`)));
    expect(bad).toEqual([]);
  });
  it("lists every onboarding, reminder and personal line", () => {
    for (const s of [...CHECKIN_LINES, ...THOUGHT_LINES, ...HELP_WITH.map((h) => h.label)]) expect(AR[s], s).toBeTruthy();
  });
  it("switches language, direction and number style", () => {
    expect(getLocale()).toBe("en");
    expect(t("Continue")).toBe("Continue");
    setLocale("ar");
    expect(document.documentElement.dir).toBe("rtl");
    expect(document.documentElement.lang).toBe("ar");
    expect(t("Continue")).toBe("تابع");
    expect(t("Suggested pathway · {n} weeks", { n: 6 })).toContain("6");
    expect(fmtTime("20:30")).toMatch(/8:30/);    // Western digits, as most UAE apps use
    setLocale("en");
    expect(document.documentElement.dir).toBe("ltr");
  });
  it("falls back to English when a string has no translation", () => {
    setLocale("ar");
    expect(t("A sentence nobody translated")).toBe("A sentence nobody translated");
  });
});

describe("first-run personalisation", () => {
  it("meets a hard feeling gently on Home and in the first step", () => {
    expect(firstStepFor("struggling").href).toBe("/moment");
    expect(firstStepFor("not_great").title).toBe("Start small today");
    expect(firstStepFor("good").title).toBe("Your first session");
    expect(homeLine("struggling")).toMatch(/not alone/);
    expect(typeof homeLine(null)).toBe("string");
  });
  it("maps every help choice to goals and activity interests", () => {
    for (const h of HELP_WITH) { expect(h.goals.length).toBeGreaterThan(0); expect(h.interests.length).toBeGreaterThan(0); }
  });
});

describe("gentle reminders", () => {
  const base = { enabled: true, checkin_reminder: true, checkin_time: "20:30", daily_thought: false, time: "09:00", quiet_weekends: false };
  const from = new Date(2026, 11, 14, 12, 0);   // Monday 14 Dec 2026, noon
  it("plans one evening check-in a day for two weeks, opening Home with the check-in ready", () => {
    const p = plan(base, from);
    expect(p).toHaveLength(14);
    expect(p[0].at.getHours()).toBe(20);
    expect(p[0].href).toBe("/dashboard?checkin=1");
    expect(new Set(p.map((x) => x.id)).size).toBe(14);
  });
  it("never schedules in the past and rotates the wording", () => {
    const late = plan(base, new Date(2026, 11, 14, 21, 0));
    expect(late[0].at.getDate()).toBe(15);
    expect(new Set(plan(base, from).map((x) => x.body)).size).toBeGreaterThan(3);
  });
  it("keeps weekends quiet when asked (Saturday and Sunday)", () => {
    const p = plan({ ...base, quiet_weekends: true }, from);
    expect(p.every((x) => x.at.getDay() !== 0 && x.at.getDay() !== 6)).toBe(true);
    expect(p).toHaveLength(10);
  });
  it("adds the morning thought only when chosen, and nothing when off", () => {
    expect(plan({ ...base, daily_thought: true }, from)).toHaveLength(27);   // today 09:00 has already passed
    expect(plan({ ...base, enabled: false }, from)).toHaveLength(0);
  });
  it("never mentions feelings, streaks or missed days on the lock screen", () => {
    for (const s of [...CHECKIN_LINES, ...THOUGHT_LINES]) expect(s).not.toMatch(/streak|haven't|missed|sad|anxious|depress|mood/i);
  });
});

describe("Home Screen widget", () => {
  it("sends only the thought, its source, the local day and the language", () => {
    setLocale("ar");
    const w = widgetPayload({ text: "فكرة", source: null }, new Date(2026, 11, 15, 1, 30));
    expect(Object.keys(w).sort()).toEqual(["caption", "date", "lang", "rtl", "source", "text"]);
    expect(w).toMatchObject({ text: "فكرة", lang: "ar", rtl: true, date: "2026-12-15" });
    expect(w.caption).toBe(AR["A thought for today"]);
  });
});
