"use client";
import { t as tr } from "@/lib/i18n";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Scene } from "@/components/Scene";
import { DarkCard } from "@/components/today";
import { Button, Chip, cx, ErrorText, Field, Input, Loading, Select, Textarea } from "@/components/ui";
import { del, get, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Twin() {
  return <AppShell><Inner /></AppShell>;
}

const FIELD_LABELS: Record<string, string> = {
  genres: "Music genres", artists: "Favourite artists", songs: "Favourite songs", movies: "Films & series", hobbies: "Hobbies",
  activities: "Favourite activities", places: "Places you love", social: "Social activities you enjoy", languages: "Languages", general: "Other interests",
};

function TagInput({ value, onChange, placeholder }: { value: string[]; onChange: (v: string[]) => void; placeholder?: string }) {
  const [t, setT] = useState("");
  const add = () => { const x = t.trim(); if (x && !value.some((v) => v.toLowerCase() === x.toLowerCase())) onChange([...value, x]); setT(""); };
  return (
    <div>
      <div className="flex gap-2"><Input value={t} placeholder={placeholder} onChange={(e) => setT(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(); } }} />
        <Button type="button" size="sm" variant="secondary" onClick={add}>{tr("Add")}</Button></div>
      {value.length > 0 && <div className="mt-2 flex flex-wrap gap-1.5">{value.map((v) => <button key={v} type="button" onClick={() => onChange(value.filter((x) => x !== v))} className="rounded-full bg-beige px-3 py-1 text-[13px]">{v} ×</button>)}</div>}
    </div>
  );
}

function Inner() {
  const o = useApi<any>("/twin");
  const [tab, setTab] = useState<"discover" | "requests" | "connections" | "settings">("discover");
  const [editing, setEditing] = useState(false);
  if (o.loading && !o.data) return <Loading />;
  if (o.error?.status === 404) return <DarkCard className="mt-4"><h1 className="text-2xl">{tr("EUNOIA Twin is coming")}</h1><p className="mt-2 text-muted">{tr("We're finishing safety checks before opening it up.")}</p></DarkCard>;
  const d = o.data;
  if (!d) return null;
  if (d.status === "not_started" || editing) return <Setup d={d} onDone={() => { setEditing(false); o.reload(); }} onCancel={editing ? () => setEditing(false) : undefined} />;
  return (
    <div className="flex flex-col gap-4 pb-8">
      <header className="rise pt-2">
        <div className="flex items-center justify-between"><p className="text-[13px] font-medium text-muted">{tr("EUNOIA Twin")}</p>
          {d.demo_label && <span className="rounded-full bg-sage-soft px-2.5 py-0.5 text-[11px] text-sage">{d.demo_label}</span>}</div>
        <h1 className="mt-1 text-[32px] leading-tight">{tr("Meet your EUNOIA Twin.")}</h1>
        <p className="mt-1 text-muted">{tr("Someone in your city might share your vibe.")}</p>
      </header>
      <div className="grid grid-cols-4 gap-1 rounded-full bg-paper p-1 text-sm">
        {(["discover", "requests", "connections", "settings"] as const).map((t) => (
          <button key={t} onClick={() => setTab(t)} aria-pressed={tab === t} className={cx("rounded-full py-2 capitalize", tab === t ? "bg-beige text-ink" : "text-muted")}>
            {t === "requests" && d.pending_requests ? tr("Requests ({pending_requests})", { pending_requests: d.pending_requests }) : t}</button>
        ))}
      </div>
      {tab === "discover" && <Discover paused={d.status === "paused"} />}
      {tab === "requests" && <Requests onChange={o.reload} />}
      {tab === "connections" && <Connections />}
      {tab === "settings" && <Settings d={d} onEdit={() => setEditing(true)} onChange={o.reload} />}
    </div>
  );
}

export function TwinCard({ p, actions }: { p: any; actions?: React.ReactNode }) {
  return (
    <article className="fade-in overflow-hidden rounded-[1.6rem] bg-paper">
      <div className="relative aspect-[4/3]">
        {p.photo ? <img src={p.photo} alt="" className="h-full w-full object-cover" /> : <Scene kind="lanterns" />}
        {!p.photo && <span className="absolute inset-0 flex items-center justify-center font-display text-[64px] text-white/85">{p.nickname?.[0]}</span>}
      </div>
      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <h2 className="font-sans text-[20px] font-semibold">{p.nickname}{p.age ? `, ${p.age}` : ""}</h2>
          {p.demo && <span className="shrink-0 rounded-full bg-sage-soft px-2.5 py-0.5 text-[11px] text-sage">{tr("Illustrative profile")}</span>}
        </div>
        {p.city && <p className="text-sm text-muted">{tr("{city} · City-level location", { city: p.city })}</p>}
        {p.gender && <p className="text-sm text-muted">{p.gender}</p>}
        <p className="mt-3 font-display text-[30px] leading-none text-sage">{tr("{percent}% shared interests", { percent: p.compatibility.percent })}</p>
        <p className="mt-1 text-[11px] text-muted">{tr("{label}: based only on interests you both chose to list.", { label: p.compatibility.label })}</p>
        {p.compatibility.shared.length > 0 && <>
          <h3 className="mt-4 font-sans text-[15px] font-medium">{tr("You both enjoy")}</h3>
          <div className="mt-2 flex flex-wrap gap-1.5">{p.compatibility.shared.map((s: string) => <span key={s} className="rounded-full border border-line px-3 py-1 text-[13px]">{s}</span>)}</div>
        </>}
        {p.bio && <p className="mt-3 text-sm text-ink-soft">{p.bio}</p>}
        <p className="mt-4 border-t border-line pt-3 text-[15px] italic text-ink-soft">“{p.headline}”</p>
        {actions && <div className="mt-4">{actions}</div>}
      </div>
    </article>
  );
}

function Discover({ paused }: { paused: boolean }) {
  const r = useApi<any>("/twin/discover");
  const [sent, setSent] = useState<Record<string, string>>({});
  if (!r.data) return <Loading />;
  if (paused) return <DarkCard><p>{tr("Your discovery is paused. Nobody can find you, and you won't see new people until you resume in Settings.")}</p></DarkCard>;
  const list = r.data.profiles;
  return (
    <div className="flex flex-col gap-4">
      {list.length === 0 && <DarkCard className="text-center"><p className="font-display text-xl">{tr("No one new today")}</p><p className="mt-1 text-sm text-muted">{tr("{note} Adding a few more interests can help.", { note: r.data.note })}</p></DarkCard>}
      {list.map((p: any) => (
        <TwinCard key={p.id} p={p} actions={sent[p.id] ? <p className="rounded-full bg-beige py-3 text-center text-sm">{sent[p.id]}</p> : (
          <div className="flex flex-wrap gap-2">
            <Button onClick={async () => { try { await post("/twin/requests", { to_id: p.id }); setSent({ ...sent, [p.id]: tr("Request sent. Connection needs their acceptance.") }); } catch (e: any) { setSent({ ...sent, [p.id]: e.message }); } }}>{tr("Send a connection request")}</Button>
            <Button variant="ghost" onClick={async () => { await post(`/twin/profiles/${p.id}/action`, { action: "save" }); setSent({ ...sent, [p.id]: tr("Saved for later.") }); }}>{tr("Save")}</Button>
            <Button variant="ghost" onClick={async () => { await post(`/twin/profiles/${p.id}/action`, { action: "skip" }); r.reload(); }}>{tr("Skip")}</Button>
          </div>
        )} />
      ))}
      <p className="text-center text-[12px] text-muted">{tr("Connection requires mutual acceptance. No one can message you unless you accept.")}</p>
    </div>
  );
}

function Requests({ onChange }: { onChange: () => void }) {
  const r = useApi<any>("/twin/requests");
  if (!r.data) return <Loading />;
  return (
    <div className="flex flex-col gap-4">
      {r.data.incoming.length === 0 && <p className="text-sm text-muted">{tr("No requests right now.")}</p>}
      {r.data.incoming.map((q: any) => (
        <TwinCard key={q.id} p={q.from} actions={<div className="flex gap-2">
          <Button onClick={async () => { await post(`/twin/requests/${q.id}/accept`, {}); r.reload(); onChange(); }}>{tr("Accept")}</Button>
          <Button variant="ghost" onClick={async () => { await post(`/twin/requests/${q.id}/decline`, {}); r.reload(); onChange(); }}>{tr("Decline")}</Button></div>} />
      ))}
      {r.data.outgoing.filter((x: any) => x.status === "pending").length > 0 && <p className="text-sm text-muted">{r.data.outgoing.filter((x: any) => x.status === "pending").length}{" "}{tr("request(s) waiting for a reply.")}</p>}
    </div>
  );
}

function Connections() {
  const c = useApi<any[]>("/twin/connections");
  const [open, setOpen] = useState<any>(null);
  if (!c.data) return <Loading />;
  if (open) return <Chat conn={open} onBack={() => { setOpen(null); c.reload(); }} />;
  return c.data.length === 0 ? <p className="text-sm text-muted">{tr("When someone accepts your request (or you accept theirs), you can chat here.")}</p> : (
    <ul className="divide-y divide-line overflow-hidden rounded-[1.25rem] bg-paper">
      {c.data.map((x) => <li key={x.id}><button onClick={() => setOpen(x)} className="flex w-full items-center gap-3 px-5 py-4 text-start hover:bg-beige/50">
        <span className="flex h-11 w-11 items-center justify-center rounded-full bg-beige font-display text-lg">{x.person.nickname[0]}</span>
        <span className="min-w-0 flex-1"><span className="block">{x.person.nickname}</span><span className="block truncate text-sm text-muted">{x.last_message ?? tr("Say hello")}</span></span>
        {x.unread > 0 && <span className="rounded-full bg-sage px-2 text-xs text-ivory">{x.unread}</span>}</button></li>)}
    </ul>
  );
}

function Chat({ conn, onBack }: { conn: any; onBack: () => void }) {
  const m = useApi<any>(`/twin/connections/${conn.id}/messages`);
  const [t, setT] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [menu, setMenu] = useState(false);
  const pid = conn.person.id;
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between"><button onClick={onBack} className="text-sm text-muted">{tr("← Connections")}</button>
        <button onClick={() => setMenu(!menu)} className="text-sm text-muted">{tr("Options")}</button></div>
      <h2 className="text-2xl">{conn.person.nickname}</h2>
      {menu && <DarkCard className="flex flex-wrap gap-2 p-3 text-sm">
        <Button size="sm" variant="ghost" onClick={async () => { await del(`/twin/connections/${conn.id}`); onBack(); }}>{tr("Remove connection")}</Button>
        <Button size="sm" variant="ghost" onClick={async () => { await post(`/twin/block/${pid}`, {}); onBack(); }}>{tr("Block")}</Button>
        <Button size="sm" variant="ghost" onClick={async () => { const reason = prompt("What happened? (harassment, spam, inappropriate, fake_profile, underage, safety_concern, other)", "harassment"); if (reason) { await post("/twin/report", { user_id: pid, reason: reason.trim(), block: true }); onBack(); } }}>{tr("Report")}</Button>
      </DarkCard>}
      <details className="rounded-2xl bg-beige px-4 py-3 text-sm text-ink-soft"><summary className="cursor-pointer">{tr("Staying safe")}</summary>
        <ul className="mt-2 list-disc space-y-1 ps-5">{(m.data?.safety_tips ?? []).map((s: string) => <li key={s}>{s}</li>)}</ul></details>
      <div className="flex min-h-48 flex-col gap-2">
        {(m.data?.messages ?? []).map((x: any) => <div key={x.id} className={cx("max-w-[80%] rounded-2xl px-4 py-2.5 text-[15px]", x.mine ? "self-end bg-sage-soft" : "self-start bg-paper")}>{x.body}</div>)}
        {m.data && m.data.messages.length === 0 && <p className="text-center text-sm text-muted">{tr("You're connected. Maybe start with something you both enjoy.")}</p>}
      </div>
      <ErrorText error={err} />
      {m.data?.active !== false && <form className="flex gap-2" onSubmit={async (e) => { e.preventDefault(); if (!t.trim()) return; setErr(null);
        try { await post(`/twin/connections/${conn.id}/messages`, { body: t }); setT(""); m.reload(); } catch (x: any) { setErr(x.message); } }}>
        <Input value={t} onChange={(e) => setT(e.target.value)} placeholder={tr("Write a message")} maxLength={1000} /><Button type="submit">{tr("Send")}</Button></form>}
    </div>
  );
}

function Settings({ d, onEdit, onChange }: { d: any; onEdit: () => void; onChange: () => void }) {
  const p = d.profile;
  const blocks = useApi<any[]>("/twin/blocks");
  return (
    <div className="flex flex-col gap-3">
      <DarkCard>
        <div className="flex items-center justify-between"><div><p className="font-medium">{tr("Discovery")}</p><p className="text-sm text-muted">{p.discoverable ? tr("Visible to people in {city_label}", { city_label: p.city_label }) : tr("Paused: no one can find you")}</p></div>
          <Button size="sm" variant="secondary" onClick={async () => { await post("/twin/pause", { paused: p.discoverable }); onChange(); }}>{p.discoverable ? tr("Pause") : tr("Resume")}</Button></div>
      </DarkCard>
      <DarkCard><p className="font-medium">{tr("Your profile")}</p><p className="text-sm text-muted">{tr("Edit what you share, who you'd like to discover, your city and what's visible.")}</p>
        <Button size="sm" variant="secondary" className="mt-3" onClick={onEdit}>{tr("Edit profile and preferences")}</Button></DarkCard>
      <DarkCard><p className="font-medium">{tr("Blocked")}</p>
        {(blocks.data ?? []).length === 0 ? <p className="text-sm text-muted">{tr("No one.")}</p> : <ul className="mt-2 space-y-1">{blocks.data!.map((b) => <li key={b.id} className="flex justify-between text-sm">{b.nickname}<button className="text-muted" onClick={async () => { await del(`/twin/block/${b.id}`); blocks.reload(); }}>{tr("Unblock")}</button></li>)}</ul>}</DarkCard>
      <DarkCard className="flex flex-wrap gap-2">
        <Button size="sm" variant="ghost" onClick={async () => { const x = await get("/twin/export"); const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(x, null, 2)], { type: "application/json" })); a.download = "eunoia-twin.json"; a.click(); }}>{tr("Export my Twin data")}</Button>
        <Button size="sm" variant="danger" onClick={async () => { if (confirm(tr("Delete your Twin profile, connections and messages? This can't be undone."))) { await del("/twin/profile"); onChange(); } }}>{tr("Delete Twin profile")}</Button>
      </DarkCard>
      <p className="text-[12px] text-muted">{d.how.never}</p>
    </div>
  );
}

function Setup({ d, onDone, onCancel }: { d: any; onDone: () => void; onCancel?: () => void }) {
  const p = d.profile;
  const [intro, setIntro] = useState(!p);
  const [f, setF] = useState<any>(p ? { ...p, birth_date: "" } : {
    nickname: "", city: "abu_dhabi", extra_city: null, bio: "", gender: "undisclosed", gender_custom: "", discover: ["everyone"],
    interests: Object.fromEntries(Object.keys(FIELD_LABELS).map((k) => [k, []])), visibility: {}, allow_requests: true, notify: true, birth_date: "",
  });
  const [consent, setConsent] = useState(!!p);
  const [err, setErr] = useState<string | null>(null);
  const [loc, setLoc] = useState<string | null>(null);
  const vis = (k: string) => f.visibility[k] ?? k !== "gender";
  if (intro) return (
    <div className="flex flex-col gap-5 pb-8">
      <div className="rise overflow-hidden rounded-[1.6rem]"><div className="aspect-[16/9]"><Scene kind="lanterns" /></div></div>
      <div className="rise-2"><p className="text-[13px] font-medium text-muted">{tr("EUNOIA Twin")}</p>
        <h1 className="mt-1 text-[32px] leading-tight">{tr("Somewhere nearby, someone shares your vibe.")}</h1>
        <p className="mt-2 text-ink-soft">{tr("Ever wondered if someone nearby has the same taste in music, enjoys the same places or shares your interests?")}</p></div>
      <DarkCard className="rise-3"><p className="text-[15px] leading-relaxed">{d.explainer}</p>
        <dl className="mt-4 space-y-3 text-sm">{Object.entries({ "What's used": d.how.uses, "Never used": d.how.never, "What others see": d.how.visible, "How matching works": d.how.matching, "Location": d.how.location, "Connections": d.how.connections, "Turning it off": d.how.disable }).map(([k, v]) => (
          <div key={k}><dt className="font-medium text-ink">{k}</dt><dd className="text-ink-soft">{v as string}</dd></div>))}</dl>
        <p className="mt-4 text-xs text-muted">{tr("{not} Adults 18+ only.", { not: d.how.not })}</p></DarkCard>
      <Button onClick={() => setIntro(false)} className="self-start">{tr("Discover my EUNOIA Twin")}</Button>
    </div>
  );
  async function detect() {
    setLoc(tr("Asking your device…"));
    navigator.geolocation?.getCurrentPosition(async (pos) => {
      const r = await post("/twin/city/detect", { lat: +pos.coords.latitude.toFixed(2), lon: +pos.coords.longitude.toFixed(2) });
      if (r.city) { setF({ ...f, city: r.city }); setLoc(tr("Found {label}. Your exact location wasn't saved.", { label: r.label })); } else setLoc(tr("We couldn't match a nearby city. Please choose from the list."));
    }, () => setLoc(tr("No problem. Choose your city from the list.")), { maximumAge: 600000, timeout: 8000 });
  }
  async function save() {
    setErr(null);
    const body = { ...f, gender_custom: f.gender === "self_describe" ? f.gender_custom : null, bio: f.bio || null };
    try { p ? await put("/twin/profile", body) : await post("/twin/activate", { ...body, consent }); onDone(); } catch (e: any) { setErr(e.message); }
  }
  const O = d.options;
  return (
    <div className="flex flex-col gap-5 pb-10">
      {onCancel && <button onClick={onCancel} className="self-start text-sm text-muted">{tr("← Back")}</button>}
      <h1 className="text-3xl">{p ? tr("Your Twin profile") : tr("Create your Twin profile")}</h1>
      <p className="text-sm text-muted">{tr("Only what you type here is used. Nothing comes from your journal, check-ins, conversations or health data.")}</p>
      <Field label={tr("Nickname")}><Input value={f.nickname} maxLength={40} onChange={(e) => setF({ ...f, nickname: e.target.value })} /></Field>
      {!p && <Field label={tr("Date of birth")} hint={tr("Twin is for adults 18+. Only your age is shown, and only if you allow it.")}><Input type="date" value={f.birth_date} onChange={(e) => setF({ ...f, birth_date: e.target.value })} /></Field>}
      <Field label={tr("Your city")} hint={tr("City only. We never show exact location, distance or neighbourhood.")}>
        <Select value={f.city} onChange={(e) => setF({ ...f, city: e.target.value })}>{Object.entries(O.cities).map(([k, v]: any) => <option key={k} value={k}>{v}</option>)}</Select></Field>
      <div className="-mt-3 text-sm"><button type="button" onClick={detect} className="text-sage">{tr("Suggest my city from my location")}</button>{loc && <span className="ms-2 text-muted">{loc}</span>}</div>
      <Field label={tr("Also discover people in (optional)")}><Select value={f.extra_city ?? ""} onChange={(e) => setF({ ...f, extra_city: e.target.value || null })}>
        <option value="">{tr("Just my city")}</option>{Object.entries(O.cities).filter(([k]) => k !== f.city).map(([k, v]: any) => <option key={k} value={k}>{v}</option>)}</Select></Field>
      <Field label={tr("A line about you (optional)")}><Textarea value={f.bio ?? ""} maxLength={300} onChange={(e) => setF({ ...f, bio: e.target.value })} className="min-h-20" /></Field>
      <fieldset><legend className="mb-2 text-sm font-medium">{tr("Gender (optional)")}</legend>
        <div className="flex flex-wrap gap-2">{Object.entries(O.genders).map(([k, v]: any) => <Chip key={k} selected={f.gender === k} onClick={() => setF({ ...f, gender: k })}>{v}</Chip>)}</div>
        {f.gender === "self_describe" && <Input className="mt-2" value={f.gender_custom ?? ""} maxLength={40} onChange={(e) => setF({ ...f, gender_custom: e.target.value })} placeholder={tr("In your words")} />}
        <label className="mt-2 flex items-center gap-2 text-sm text-ink-soft"><input type="checkbox" checked={vis("gender")} onChange={(e) => setF({ ...f, visibility: { ...f.visibility, gender: e.target.checked } })} />{" "}{tr("Show my gender on my profile")}</label></fieldset>
      <fieldset><legend className="mb-2 text-sm font-medium">{tr("Who would you like to discover?")}</legend>
        <div className="flex flex-wrap gap-2">{Object.entries(O.discover).map(([k, v]: any) => <Chip key={k} selected={f.discover.includes(k)} onClick={() => {
          if (k === "everyone") return setF({ ...f, discover: ["everyone"] });
          const cur = f.discover.filter((x: string) => x !== "everyone"); const n = cur.includes(k) ? cur.filter((x: string) => x !== k) : [...cur, k];
          setF({ ...f, discover: n.length ? n : ["everyone"] });
        }}>{v}</Chip>)}</div>
        <p className="mt-1 text-xs text-muted">{tr("You'll only see people whose own choice includes you too. Choosing several groups is a custom selection.")}</p></fieldset>
      {Object.entries(FIELD_LABELS).map(([k, label]) => (
        <Field key={k} label={label}>
          <TagInput value={f.interests[k] ?? []} onChange={(v) => setF({ ...f, interests: { ...f.interests, [k]: v } })} />
          <label className="mt-1 flex items-center gap-2 text-xs text-muted"><input type="checkbox" checked={vis(k)} onChange={(e) => setF({ ...f, visibility: { ...f.visibility, [k]: e.target.checked } })} />{" "}{tr("Visible on my profile")}</label>
        </Field>
      ))}
      <fieldset className="space-y-1 text-sm"><legend className="mb-1 font-medium">{tr("Also visible")}</legend>
        {["age", "city", "photo", "bio"].map((k) => <label key={k} className="flex items-center gap-2 capitalize text-ink-soft"><input type="checkbox" checked={vis(k)} onChange={(e) => setF({ ...f, visibility: { ...f.visibility, [k]: e.target.checked } })} /> {k}</label>)}
        <label className="flex items-center gap-2 text-ink-soft"><input type="checkbox" checked={f.allow_requests} onChange={(e) => setF({ ...f, allow_requests: e.target.checked })} />{" "}{tr("Accept connection requests")}</label>
        <label className="flex items-center gap-2 text-ink-soft"><input type="checkbox" checked={f.notify} onChange={(e) => setF({ ...f, notify: e.target.checked })} />{" "}{tr("Discreet notifications for requests and messages")}</label></fieldset>
      {!p && <label className="flex items-start gap-3 rounded-2xl bg-beige p-4 text-sm"><input type="checkbox" className="mt-1 h-5 w-5" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
        <span>{tr("I'm 18 or older, and I agree to EUNOIA Twin using only the profile above to suggest people in my city. I understand I can pause or delete it at any time.")}</span></label>}
      <ErrorText error={err} />
      <Button onClick={save} disabled={!f.nickname.trim() || (!p && (!consent || !f.birth_date))} className="self-start">{p ? tr("Save changes") : tr("Start discovering")}</Button>
    </div>
  );
}
