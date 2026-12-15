"use client";
import { t as tr } from "@/lib/i18n";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PrefsCard } from "@/components/PrefsCard";
import { ThemePicker } from "@/components/ThemePicker";
import { LanguageSwitch } from "@/components/LanguageSwitch";
import { Button, Card, ErrorText, Field, Input, Loading, Notice, PageHeader, Select } from "@/components/ui";
import { ApiError, get, patch, post, put } from "@/lib/api";
import { setAnalyticsEnabled } from "@/lib/analytics";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/useApi";

const CONSENTS: [string, string, string][] = [
  ["ai_processing", "AI companion", "Send your companion messages to our AI provider, Anthropic, to generate replies."],
  ["research_and_model_training", "Improve EUNOIA", "Use anonymised, aggregated data to improve the service and train models."],
  ["email_reminders", "Reminders", "Occasional email reminders."],
  ["companion_memory", "Companion memory", "Let your companion remember things you mentioned in earlier conversations."],
];

export default function Settings() {
  return <AppShell><SettingsInner /></AppShell>;
}

function SettingsInner() {
  const me = useApi<any>("/users/me");
  const prefs = useApi<any>("/users/me/preferences");
  const { reload, setUser } = useAuth();
  const router = useRouter();
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [del, setDel] = useState({ password: "", confirm: "" });
  if (me.loading || !me.data) return <Loading />;
  const p = me.data;

  async function wrap(fn: () => Promise<any>, ok: string) {
    setError(null); setMsg(null);
    try { await fn(); setMsg(ok); me.reload(); reload(); } catch (e) { setError(e instanceof ApiError ? e.message : tr("Something went wrong.")); }
  }
  async function exportData() {
    const data = await get("/users/me/export");
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url; a.download = `eunoia-export-${new Date().toISOString().slice(0, 10)}.json`; a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader eyebrow={tr("Settings")} title={tr("Settings & privacy")} />
      {msg && <Notice tone="sage">{msg}</Notice>}
      <ErrorText error={error} />
      <Card className="flex flex-col gap-4">
        <h2 className="text-xl">{tr("Profile")}</h2>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); const f = new FormData(e.currentTarget);
          wrap(() => patch("/users/me", { display_name: f.get("display_name"), country: f.get("country"), programme_intensity: f.get("intensity") }), tr("Profile saved.")); }}>
          <Field label={tr("Preferred name")} htmlFor="dn"><Input id="dn" name="display_name" defaultValue={p.display_name} maxLength={80} /></Field>
          <Field label={tr("Country (for crisis numbers)")} htmlFor="c"><Select id="c" name="country" defaultValue={p.country}><option value="AE">{tr("United Arab Emirates")}</option><option value="SA">{tr("Saudi Arabia")}</option><option value="GB">{tr("United Kingdom")}</option><option value="US">{tr("United States")}</option><option value="XX">{tr("Other")}</option></Select></Field>
          
          <Field label={tr("Programme intensity")} htmlFor="i"><Select id="i" name="intensity" defaultValue={p.programme_intensity}><option value="light">{tr("Light")}</option><option value="standard">{tr("Standard")}</option><option value="intensive">{tr("Intensive")}</option></Select></Field>
          <div><Button type="submit">{tr("Save profile")}</Button></div>
        </form>
      </Card>

      <Card>
        <h2 className="mb-1 text-xl">{tr("Appearance")}</h2>
        <p className="mb-4 text-[15px] text-muted">{tr("Light is the default. Dark mode uses warm forest tones. This is saved on this device.")}</p>
        <ThemePicker />
      </Card>

      <Card>
        <h2 className="mb-1 text-xl">{tr("Language")}</h2>
        <p className="mb-4 text-[15px] text-muted">{tr("EUNOIA, your Daily Thoughts and your companion follow this choice.")}</p>
        <LanguageSwitch />
      </Card>

      <PrefsCard onSaved={setMsg} />

      <Card>
        <h2 className="mb-1 text-xl">{tr("Privacy choices")}</h2>
        <p className="mb-4 text-sm text-muted">{tr("Your conversations and journal are never used to train AI models unless you opt in below.")}</p>
        <div className="flex flex-col gap-3">
          {CONSENTS.map(([k, l, d]) => (
            <label key={k} className="flex gap-4 rounded-2xl border border-line p-4 min-h-12">
              <input type="checkbox" className="mt-1" checked={!!p.consents[k]} onChange={(e) => wrap(() => post("/users/consents", { consent_type: k, granted: e.target.checked }), tr("Privacy choice updated."))} />
              <span><span className="block font-medium">{tr(l)}</span><span className="text-sm text-muted">{tr(d)}</span></span>
            </label>
          ))}
          {prefs.data && (
            <label className="flex gap-4 rounded-2xl border border-line p-4 min-h-12">
              <input type="checkbox" className="mt-1" checked={prefs.data.analytics !== false} onChange={(e) => wrap(async () => {
                const on = e.target.checked;
                await put("/users/me/preferences", { ...prefs.data, analytics: on }); setAnalyticsEnabled(on); prefs.reload();
              }, tr("Privacy choice updated."))} />
              <span><span className="block font-medium">{tr("Usage statistics")}</span><span className="text-sm text-muted">{tr("Count which screens and features you use, so we can improve EUNOIA during the beta. Never what you write, feel or choose.")}</span></span>
            </label>
          )}
        </div>
      </Card>

      <Card>
        <h2 className="mb-1 text-xl">{tr("Your data")}</h2>
        <p className="mb-4 text-sm text-muted">{tr("Download everything EUNOIA stores about you, in a machine-readable format.")}</p>
        <Button variant="secondary" onClick={() => wrap(exportData, tr("Your export has been downloaded."))}>{tr("Export my data")}</Button>
      </Card>

      <Card>
        <h2 className="mb-4 text-xl">{tr("Change password")}</h2>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); wrap(() => post("/auth/change-password", pw), tr("Password changed. Other sessions were signed out.")); }}>
          <Field label={tr("Current password")} htmlFor="cp"><Input id="cp" type="password" autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} /></Field>
          <Field label={tr("New password")} htmlFor="np"><Input id="np" type="password" autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></Field>
          <div><Button type="submit" variant="secondary">{tr("Update password")}</Button></div>
        </form>
      </Card>

      <Card className="border-alert/30">
        <h2 className="mb-1 text-xl">{tr("Delete account")}</h2>
        <p className="mb-4 text-sm text-muted">{tr("Permanently deletes your account and all your data, and cancels any subscription immediately. This can't be undone.")}</p>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); wrap(async () => { await post("/users/me/delete", { ...del, confirm: "DELETE" }); setUser(null); router.replace("/"); }, tr("Account deleted.")); }}>
          <Field label={tr("Password")} htmlFor="dp"><Input id="dp" type="password" value={del.password} onChange={(e) => setDel({ ...del, password: e.target.value })} /></Field>
          <Field label={tr("Type \"{word}\" to confirm", { word: tr("DELETE") })} htmlFor="dc"><Input id="dc" value={del.confirm} onChange={(e) => setDel({ ...del, confirm: e.target.value })} /></Field>
          <div><Button type="submit" variant="danger" disabled={del.confirm.trim().toUpperCase() !== tr("DELETE") || !del.password}>{tr("Delete my account")}</Button></div>
        </form>
      </Card>
    </div>
  );
}
