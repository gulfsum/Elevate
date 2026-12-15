"use client";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, ErrorText, Input, Loading, Notice, PageHeader, Select, Textarea, cx } from "@/components/ui";
import { ApiError, patch, post } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/useApi";

const TABS = ["Beta", "Overview", "Users", "Clinical governance", "Evidence library", "Audit log"] as const;

export default function Admin() {
  // Staff reach the console without the personal onboarding.
  return <AppShell roles={["admin", "clinical_admin"]} allowOnboarding><AdminInner /></AppShell>;
}

function AdminInner() {
  const { user } = useAuth();
  const [tab, setTab] = useState<(typeof TABS)[number]>(user?.role === "admin" ? "Beta" : "Overview");
  const tabs = TABS.filter((t) => user?.role === "admin" || !["Beta", "Users", "Audit log"].includes(t));
  return (
    <div>
      <PageHeader eyebrow={user?.role === "clinical_admin" ? "Clinical administrator" : "Administrator"} title="Administration"
        subtitle="Accounts, aggregates and content only. Private journals, conversations and answers are not accessible here." />
      <div role="tablist" className="mb-6 flex flex-wrap gap-1 border-b border-line">
        {tabs.map((t) => <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}
          className={cx("-mb-px border-b-2 px-4 py-2 text-sm", tab === t ? "border-ink text-ink" : "border-transparent text-muted")}>{t}</button>)}
      </div>
      {tab === "Beta" && <Beta />}
      {tab === "Overview" && <Overview />}
      {tab === "Users" && <Users />}
      {tab === "Clinical governance" && <Governance />}
      {tab === "Evidence library" && <Library />}
      {tab === "Audit log" && <AuditLog />}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return <div className="rounded-2xl border border-line bg-paper p-4"><p className="text-xs text-muted">{label}</p><p className="font-display text-3xl">{value}</p></div>;
}

function Overview() {
  const sys = useApi<any>("/admin/metrics/system");
  const safety = useApi<any>("/admin/metrics/safety");
  const ai = useApi<any>("/admin/metrics/ai-quality");
  if (sys.loading) return <Loading />;
  const s = sys.data;
  return (
    <div className="flex flex-col gap-8">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Users" value={s.users_total} /><Stat label="Active in 7 days" value={s.users_active_7d} />
        <Stat label="Assessments (30 days)" value={s.assessments_completed_30d} /><Stat label="Active programmes" value={s.active_programmes} />
        <Stat label="Free / Premium / Elite" value={`${s.plans.free} / ${s.plans.premium} / ${s.plans.elite}`} />
        <Stat label="Companion messages (month)" value={s.companion_this_month.messages} />
        <Stat label="AI tokens in / out" value={`${(s.companion_this_month.input_tokens / 1000).toFixed(1)}k / ${(s.companion_this_month.output_tokens / 1000).toFixed(1)}k`} />
        <Stat label="Est. AI cost (USD, month)" value={`$${s.companion_this_month.estimated_cost_usd}`} />
      </div>
      <Card>
        <h2 className="mb-1 text-xl">Safety system (30 days)</h2>
        <p className="mb-4 text-xs text-muted">{safety.data?.note}</p>
        <table className="w-full text-sm"><thead><tr className="text-start text-muted"><th className="font-normal">Level</th><th className="font-normal">Source</th><th className="font-normal">Activations</th></tr></thead>
          <tbody>{(safety.data?.by_level_and_source ?? []).map((r: any) => <tr key={r.level + r.source} className="border-t border-line"><td className="py-1.5"><Badge tone={r.level === "urgent" ? "alert" : r.level === "elevated" ? "amber" : "neutral"}>{r.level}</Badge></td><td>{r.source}</td><td>{r.count}</td></tr>)}</tbody></table>
        <p className="mt-3 text-sm text-ink-soft">By category: {Object.entries(safety.data?.by_category ?? {}).map(([k, v]) => `${k} (${v})`).join(", ") || "none"}</p>
      </Card>
      <Card>
        <h2 className="mb-4 text-xl">AI quality (30 days)</h2>
        {ai.data && <div className="grid gap-3 sm:grid-cols-3">
          <Stat label="Assistant replies" value={ai.data.assistant_replies} />
          <Stat label="Grounded in library" value={ai.data.replies_grounded_in_library} />
          <Stat label="Helpful / not helpful" value={`${ai.data.feedback_helpful} / ${ai.data.feedback_not_helpful}`} />
          <Stat label="Deterministic crisis responses" value={ai.data.deterministic_crisis_responses} />
          <Stat label="Output guard interventions" value={Object.values(ai.data.output_guard_interventions as Record<string, number>).reduce((a, b) => a + b, 0)} />
        </div>}
      </Card>
    </div>
  );
}

function Users() {
  const [q, setQ] = useState("");
  const list = useApi<any>(`/admin/users?q=${encodeURIComponent(q)}`);
  const [error, setError] = useState<string | null>(null);
  async function update(id: string, body: any) {
    setError(null);
    try { await patch(`/admin/users/${id}`, body); list.reload(); } catch (e) { setError(e instanceof ApiError ? e.message : "Failed"); }
  }
  return (
    <div>
      <Input placeholder="Search by email" aria-label="Search users" value={q} onChange={(e) => setQ(e.target.value)} className="mb-4 max-w-sm" />
      <ErrorText error={error} />
      <Card className="overflow-x-auto p-0 sm:p-0">
        <table className="w-full text-sm">
          <thead><tr className="text-start text-muted"><th className="px-4 py-3 font-normal">Email</th><th className="font-normal">Plan</th><th className="font-normal">Role</th><th className="font-normal">Joined</th><th className="px-4 font-normal">Status</th></tr></thead>
          <tbody>{(list.data?.users ?? []).map((u: any) => (
            <tr key={u.id} className="border-t border-line">
              <td className="px-4 py-2">{u.email}</td><td className="capitalize">{u.plan}{u.subscription_status ? ` · ${u.subscription_status}` : ""}</td>
              <td><Select aria-label={`Role for ${u.email}`} className="py-1.5" value={u.role} onChange={(e) => update(u.id, { role: e.target.value })}>
                <option value="user">User</option><option value="clinical_admin">Clinical admin</option><option value="admin">Admin</option></Select></td>
              <td>{new Date(u.created_at).toLocaleDateString()}</td>
              <td className="px-4"><Button size="sm" variant="ghost" onClick={() => update(u.id, { is_active: !u.is_active })}>{u.is_active ? "Deactivate" : "Reactivate"}</Button></td>
            </tr>))}</tbody>
        </table>
      </Card>
    </div>
  );
}

function GovernanceRow({ item, kind, reload, isClinical }: { item: any; kind: "instruments" | "programmes"; reload: () => void; isClinical: boolean }) {
  const [notes, setNotes] = useState(item.notes || "");
  const [error, setError] = useState<string | null>(null);
  const key = item.key || item.focus;
  async function set(body: any) {
    setError(null);
    try { await post(`/admin/governance/${kind}/${key}`, { notes: notes || null, ...body }); reload(); } catch (e) { setError(e instanceof ApiError ? e.message : "Failed"); }
  }
  return (
    <Card className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-sans text-lg">{item.name}</h3>
        <Badge tone={item.enabled ? "sage" : "alert"}>{item.enabled ? "Enabled" : "Disabled"}</Badge>
        <Badge>{item.review_status.replace("_", " ")}</Badge>
        {item.licence_status && item.licence_status !== "cleared" && <Badge tone="amber">{item.licence_status.replace("_", " ")}</Badge>}
      </div>
      {item.licence && <p className="text-xs text-muted">{item.licence}</p>}
      <Input aria-label="Governance notes" placeholder="Notes (e.g. licence permission reference, review findings)" value={notes} onChange={(e) => setNotes(e.target.value)} />
      <div className="flex flex-wrap gap-2">
        {item.enabled ? <Button size="sm" variant="danger" onClick={() => set({ enabled: false })}>Disable immediately</Button>
          : isClinical && <Button size="sm" variant="secondary" onClick={() => set({ enabled: true })}>Enable</Button>}
        {isClinical && item.review_status !== "approved" && <Button size="sm" variant="secondary" onClick={() => set({ enabled: item.enabled, approve: true })}>Record clinical approval</Button>}
      </div>
      <ErrorText error={error} />
    </Card>
  );
}

function Governance() {
  const { user } = useAuth();
  const inst = useApi<any[]>("/admin/governance/instruments");
  const prog = useApi<any[]>("/admin/governance/programmes");
  const isClinical = user?.role === "clinical_admin";
  return (
    <div className="flex flex-col gap-6">
      <Notice tone="amber">Any administrator can disable an instrument or programme immediately. Enabling and approving are restricted to clinical administrators.</Notice>
      <h2 className="text-2xl">Assessment instruments</h2>
      <div className="grid gap-3 md:grid-cols-2">{(inst.data ?? []).map((i) => <GovernanceRow key={i.key} item={i} kind="instruments" reload={inst.reload} isClinical={isClinical} />)}</div>
      <h2 className="text-2xl">Programme templates</h2>
      <div className="grid gap-3 md:grid-cols-2">{(prog.data ?? []).map((p) => <GovernanceRow key={p.focus} item={p} kind="programmes" reload={prog.reload} isClinical={isClinical} />)}</div>
    </div>
  );
}

function Library() {
  const { user } = useAuth();
  const ivs = useApi<any[]>("/admin/library/interventions");
  const srcs = useApi<any[]>("/admin/library/sources");
  const arts = useApi<any[]>("/admin/library/articles");
  const [error, setError] = useState<string | null>(null);
  const [verifyNotes, setVerifyNotes] = useState<Record<string, string>>({});
  const [newSrc, setNewSrc] = useState({ citation: "", source_type: "guideline", url: "", year: "" });
  const isClinical = user?.role === "clinical_admin";
  async function act(fn: () => Promise<any>, reload: () => void) {
    setError(null);
    try { await fn(); reload(); } catch (e) { setError(e instanceof ApiError ? e.message : "Failed"); }
  }
  return (
    <div className="flex flex-col gap-8">
      <ErrorText error={error} />
      <section>
        <h2 className="mb-1 text-2xl">Source verification</h2>
        <p className="mb-4 text-sm text-muted">A clinical reviewer must open each source and confirm the citation supports the claims that use it.</p>
        <div className="flex flex-col gap-2">
          {(srcs.data ?? []).map((s) => (
            <Card key={s.id} className="flex flex-col gap-2 py-4">
              <div className="flex flex-wrap items-center gap-2"><Badge tone={s.verification_status === "verified" ? "sage" : s.verification_status === "rejected" ? "alert" : "amber"}>{s.verification_status}</Badge><span className="text-xs text-muted">{s.source_type} · {s.year}</span></div>
              <p className="text-sm">{s.url ? <a href={s.url} target="_blank" rel="noreferrer" className="underline">{s.citation}</a> : s.citation}</p>
              {s.verification_notes && <p className="text-xs text-muted">Notes: {s.verification_notes}</p>}
              {isClinical && s.verification_status !== "verified" && (
                <div className="flex flex-wrap gap-2">
                  <Input aria-label="What did you check?" placeholder="What did you check?" className="max-w-md py-2" value={verifyNotes[s.id] || ""} onChange={(e) => setVerifyNotes({ ...verifyNotes, [s.id]: e.target.value })} />
                  <Button size="sm" variant="secondary" onClick={() => act(() => post(`/admin/library/sources/${s.id}/verify`, { status: "verified", notes: verifyNotes[s.id] || "" }), srcs.reload)}>Verify</Button>
                  <Button size="sm" variant="ghost" onClick={() => act(() => post(`/admin/library/sources/${s.id}/verify`, { status: "rejected", notes: verifyNotes[s.id] || "" }), srcs.reload)}>Reject</Button>
                </div>
              )}
            </Card>
          ))}
        </div>
        <Card className="mt-4 flex flex-col gap-3">
          <h3 className="font-sans text-lg">Add a source</h3>
          <Textarea aria-label="Citation" placeholder="Full citation" value={newSrc.citation} onChange={(e) => setNewSrc({ ...newSrc, citation: e.target.value })} />
          <div className="grid gap-2 sm:grid-cols-3">
            <Select aria-label="Source type" value={newSrc.source_type} onChange={(e) => setNewSrc({ ...newSrc, source_type: e.target.value })}>
              {["guideline", "systematic_review", "meta_analysis", "rct", "peer_reviewed", "book"].map((t) => <option key={t}>{t}</option>)}</Select>
            <Input aria-label="URL" placeholder="URL or DOI link" value={newSrc.url} onChange={(e) => setNewSrc({ ...newSrc, url: e.target.value })} />
            <Input aria-label="Year" placeholder="Year" value={newSrc.year} onChange={(e) => setNewSrc({ ...newSrc, year: e.target.value })} />
          </div>
          <div><Button size="sm" disabled={!newSrc.citation} onClick={() => act(() => post("/admin/library/sources", { ...newSrc, year: newSrc.year ? Number(newSrc.year) : null, url: newSrc.url || null }), srcs.reload)}>Add source</Button></div>
        </Card>
      </section>
      <section>
        <h2 className="mb-1 text-2xl">Interventions</h2>
        <p className="mb-4 text-sm text-muted">Draft → in review → approved (by a clinical administrator who isn't the author). Retiring removes content from users and from AI retrieval immediately.</p>
        <div className="flex flex-col gap-2">
          {(ivs.data ?? []).map((i) => (
            <Card key={i.slug} as="details">
              <summary className="flex cursor-pointer list-none flex-wrap items-center gap-2">
                <span className="font-display text-lg">{i.name}</span><Badge tone={i.status === "approved" ? "sage" : i.status === "retired" ? "alert" : "amber"}>{i.status}</Badge>
                {i.requires_professional && <Badge>professional only</Badge>}
              </summary>
              <div className="mt-3 space-y-1 text-sm text-ink-soft">
                <p>{i.description}</p><p><strong>Evidence ({i.evidence_quality}):</strong> {i.evidence_summary}</p><p><strong>Limitations:</strong> {i.limitations}</p>
                <p><strong>Cautions:</strong> {i.cautions}</p>{i.review_notes && <p className="text-amber">{i.review_notes}</p>}
                <ul className="text-xs text-muted">{i.sources.map((s: any) => <li key={s.id}>· [{s.verification_status}] {s.citation}</li>)}</ul>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {i.status === "draft" && <Button size="sm" variant="secondary" onClick={() => act(() => post(`/admin/library/interventions/${i.slug}/review`, { action: "submit" }), ivs.reload)}>Submit for review</Button>}
                {isClinical && i.status === "in_review" && <Button size="sm" variant="secondary" onClick={() => act(() => post(`/admin/library/interventions/${i.slug}/review`, { action: "approve" }), ivs.reload)}>Approve</Button>}
                {isClinical && i.status === "in_review" && <Button size="sm" variant="ghost" onClick={() => act(() => post(`/admin/library/interventions/${i.slug}/review`, { action: "reject" }), ivs.reload)}>Send back</Button>}
                {i.status !== "retired" && <Button size="sm" variant="danger" onClick={() => act(() => post(`/admin/library/interventions/${i.slug}/review`, { action: "retire" }), ivs.reload)}>Retire</Button>}
              </div>
            </Card>
          ))}
        </div>
      </section>
      <section>
        <h2 className="mb-4 text-2xl">Articles</h2>
        <div className="flex flex-col gap-2">
          {(arts.data ?? []).map((a) => (
            <Card key={a.slug} className="flex flex-wrap items-center justify-between gap-2 py-4">
              <span><span className="font-medium">{a.title}</span> <span className="text-xs text-muted">· {a.tier}</span></span>
              <span className="flex items-center gap-2"><Badge tone={a.status === "approved" ? "sage" : "amber"}>{a.status}</Badge>
                {a.status !== "retired" && <Button size="sm" variant="ghost" onClick={() => act(() => post(`/admin/library/articles/${a.slug}/review`, { action: "retire" }), arts.reload)}>Retire</Button>}</span>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}

function AuditLog() {
  const log = useApi<any[]>("/admin/audit-log");
  if (log.loading) return <Loading />;
  return (
    <Card className="overflow-x-auto p-0 sm:p-0">
      <table className="w-full text-sm">
        <thead><tr className="text-start text-muted"><th className="px-4 py-3 font-normal">Time</th><th className="font-normal">Action</th><th className="font-normal">Target</th><th className="px-4 font-normal">Detail</th></tr></thead>
        <tbody>{(log.data ?? []).map((r) => <tr key={r.id} className="border-t border-line"><td className="px-4 py-2 whitespace-nowrap">{new Date(r.created_at).toLocaleString()}</td><td>{r.action}</td><td className="max-w-40 truncate">{r.target}</td><td className="px-4 text-xs text-muted">{JSON.stringify(r.detail)}</td></tr>)}</tbody>
      </table>
    </Card>
  );
}

const STEP: Record<string, string> = { signed_up: "Signed up", onboarding_started: "Started onboarding", onboarding_completed: "Finished onboarding",
  checkin_done: "Checked in", session_started: "Started a session", session_completed: "Finished a session" };
const MOOD: Record<string, string> = { love: "😍", okay: "🙂", confused: "😕", frustrated: "😣" };

/** The invite-only beta at a glance: who is using EUNOIA, how far people get, which features they use, and feedback. */
function Beta() {
  const [days, setDays] = useState(30);
  const o = useApi<any>(`/admin/beta/overview?days=${days}`);
  const wl = useApi<any[]>("/admin/beta/waitlist");
  if (o.loading && !o.data) return <Loading />;
  if (!o.data) return <ErrorText error="Couldn't load the beta overview." />;
  const d = o.data;
  const top = Math.max(1, ...d.funnel.map((f: any) => f.people));
  const stat = (label: string, value: any, hint?: string) => (
    <Card><p className="text-sm text-muted">{label}</p><p className="font-display text-3xl">{value}</p>{hint && <p className="text-xs text-muted">{hint}</p>}</Card>);
  async function mark(id: string, status: string) { await post(`/admin/beta/feedback/${id}`, { status }); o.reload(); }
  function csv() {
    const rows = [["email", "platform", "language", "asked on"], ...(wl.data ?? []).map((w) => [w.email, w.platform ?? "", w.language ?? "", w.created_at.slice(0, 10)])];
    const url = URL.createObjectURL(new Blob([rows.map((r) => r.join(",")).join("\n")], { type: "text/csv" }));
    const a = document.createElement("a"); a.href = url; a.download = "eunoia-waitlist.csv"; a.click(); URL.revokeObjectURL(url);
  }
  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center gap-3 text-sm text-muted">Period
        <Select value={String(days)} onChange={(e) => setDays(Number(e.target.value))} className="w-36"><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option></Select></div>
      <div className="grid gap-4 sm:grid-cols-4">
        {stat("Testers", d.testers)}
        {stat("Active today", d.active.today)}
        {stat("Active this week", d.active.last_7_days)}
        {stat("Came back after a week", `${d.returning_after_a_week.returned} of ${d.returning_after_a_week.eligible}`, "Joined 7+ days ago and used EUNOIA in the last 7 days")}
      </div>
      <Card>
        <h2 className="mb-3 text-xl">How far people get</h2>
        <div className="flex flex-col gap-2">{d.funnel.map((f: any) => (
          <div key={f.step} className="grid grid-cols-[170px_1fr_40px] items-center gap-3 text-sm">
            <span>{STEP[f.step] ?? f.step}</span>
            <span className="h-3 rounded-full bg-beige"><span className="block h-3 rounded-full bg-primary" style={{ width: `${(f.people / top) * 100}%` }} /></span>
            <span className="text-end">{f.people}</span></div>))}</div>
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <h2 className="mb-3 text-xl">Features used</h2>
          <table className="w-full text-sm"><thead><tr className="text-start text-muted"><th className="font-normal">Feature</th><th className="font-normal">People</th><th className="font-normal">Uses</th></tr></thead>
            <tbody>{d.features.filter((f: any) => f.name !== "screen_view").map((f: any) => <tr key={f.name} className="border-t border-line"><td className="py-1.5">{f.name.replaceAll("_", " ")}</td><td>{f.people}</td><td>{f.uses}</td></tr>)}</tbody></table>
        </Card>
        <Card>
          <h2 className="mb-3 text-xl">Most visited screens</h2>
          <table className="w-full text-sm"><tbody>{d.top_screens.map((s: any) => <tr key={s.screen} className="border-t border-line first:border-t-0"><td className="py-1.5">{s.screen}</td><td className="text-end">{s.views}</td></tr>)}</tbody></table>
          <p className="mt-4 text-sm text-muted">Platforms: {Object.entries(d.platforms).map(([k, v]) => `${k} ${v}`).join(" · ") || "none yet"}</p>
          <p className="text-sm text-muted">Languages: {Object.entries(d.languages).map(([k, v]) => `${k} ${v}`).join(" · ") || "none yet"}</p>
        </Card>
      </div>
      <Card>
        <div className="mb-3 flex items-center justify-between"><h2 className="text-xl">Feedback</h2><span className="text-sm text-muted">{d.feedback.filter((f: any) => f.status === "new").length} new</span></div>
        {d.feedback.length === 0 ? <p className="text-sm text-muted">No feedback yet.</p> : (
          <ul className="flex flex-col gap-3">{d.feedback.map((f: any) => (
            <li key={f.id} className={cx("rounded-2xl border border-line p-4", f.status === "done" && "opacity-60")}>
              <div className="mb-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                <Badge tone={f.kind === "problem" ? "alert" : f.kind === "praise" ? "sage" : "neutral"}>{f.kind}</Badge>
                {f.mood && <span aria-label={f.mood}>{MOOD[f.mood]}</span>}<span>{f.screen}</span><span>{f.platform}</span><span>{f.language}</span>
                <span>{new Date(f.created_at).toLocaleString()}</span></div>
              <p className="whitespace-pre-wrap text-[15px]">{f.message}</p>
              <div className="mt-2 flex gap-2">{f.status !== "done" && <Button size="sm" variant="ghost" onClick={() => mark(f.id, "done")}>Mark done</Button>}
                {f.status === "new" && <Button size="sm" variant="ghost" onClick={() => mark(f.id, "read")}>Mark read</Button>}</div>
            </li>))}</ul>)}
      </Card>
      <Card>
        <div className="flex items-center justify-between"><h2 className="text-xl">Invite requests</h2>
          <Button size="sm" variant="secondary" onClick={csv} disabled={!wl.data?.length}>Download CSV</Button></div>
        <p className="mt-1 text-sm text-muted">{d.waitlist} people asked for an invite on the website.</p>
      </Card>
    </div>
  );
}
