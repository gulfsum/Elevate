"use client";
import { t as tr } from "@/lib/i18n";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { ArtTile } from "@/components/Scene";
import { DarkCard } from "@/components/today";
import { Button, Chip, cx, Loading, Notice } from "@/components/ui";
import { del, get, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Soundtrack() {
  return <AppShell><Inner /></AppShell>;
}

function TrackRow({ t, onSave, onReplace, n }: { t: any; onSave: (t: any) => void; onReplace?: (t: any) => void; n?: number }) {
  return (
    <li className="flex items-center gap-3 py-2.5">
      {n !== undefined && <span className="w-4 text-end text-sm text-muted">{n}</span>}
      <ArtTile seed={t.key} artwork={t.artwork_url} className="w-11 shrink-0" />
      <a href={t.links.spotify} target="_blank" rel="noopener noreferrer" className="min-w-0 flex-1" onClick={() => post(`/soundtrack/tracks/${t.key}/opened`, {}).catch(() => {})}>
        <p className="truncate text-[15px] text-ink">{t.title}{t.explicit && <span className="ms-1.5 rounded bg-beige px-1 text-[10px] text-muted">E</span>}</p>
        <p className="truncate text-[13px] text-muted">{t.artist} · {t.genre}</p>
      </a>
      <button onClick={() => onSave(t)} aria-pressed={t.saved} aria-label={t.saved ? tr("Remove {title} from favourites", { title: t.title }) : tr("Save {title}", { title: t.title })} className="grid h-11 w-11 place-items-center rounded-full text-sage hover:bg-beige">
        <svg width="18" height="18" viewBox="0 0 24 24" fill={t.saved ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.7"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" /></svg>
      </button>
      {onReplace && <button onClick={() => onReplace(t)} aria-label={tr("Replace {title}", { title: t.title })} className="rounded-full p-2 text-muted hover:bg-beige">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"><path d="M4 7h13l-3-3M20 17H7l3 3" /></svg>
      </button>}
    </li>
  );
}

function Inner() {
  const o = useApi<any>(`/soundtrack?hour=${new Date().getHours()}`);
  const [mood, setMood] = useState<any>(null);
  const [disc, setDisc] = useState<any[] | null>(null);
  const [setup, setSetup] = useState(false);
  const [listen, setListen] = useState(false);
  if (o.loading && !o.data) return <Loading />;
  const d = o.data;
  if (!d) return null;
  const today = d.today;

  async function toggleSave(t: any) {
    t.saved ? await del(`/soundtrack/saved/${t.key}`) : await put(`/soundtrack/saved/${t.key}`, {});
    o.reload();
    if (mood) setMood(await get(`/soundtrack/moods/${mood.key}`));
  }
  async function replace(t: any) {
    const today2 = await post(`/soundtrack/today/replace/${t.key}`, {});
    o.setData({ ...d, today: today2 });
  }

  if (setup || (!d.setup.done && !listen)) return <Setup initial={d.preferences} first={!d.setup.done} onDone={() => { setSetup(false); setListen(true); o.reload(); }} />;

  return (
    <div className="flex flex-col gap-5 pb-6">
      <header className="rise flex items-start justify-between pt-2">
        <div>
          <h1 className="text-[34px] leading-tight">{tr("Your playlist for today.")}</h1>
          <p className="mt-1 text-muted">{tr("A little music for wherever your mind is today.")}</p>
        </div>
        <span className="mt-2 shrink-0 rounded-full bg-sage-soft px-3 py-1 text-[12px] text-sage">{tr("Your soundtrack")}</span>
      </header>

      <DarkCard className="rise-2 bg-reflection">
        <div className="relative grid aspect-[16/10] grid-cols-3 grid-rows-2 gap-1.5 overflow-hidden rounded-2xl">
          {today.tracks.slice(0, 5).map((t: any, i: number) => <ArtTile key={t.key} seed={t.key} artwork={t.artwork_url} className={cx("h-full w-full rounded-lg", i === 0 && "col-span-2 row-span-2")} />)}
          {today.mood_label && <span className="absolute bottom-3 start-3 rounded-full bg-black/40 px-3 py-1 text-[12px] text-white backdrop-blur">{today.mood_label}</span>}
        </div>
        <h2 className="mt-4 font-sans text-[22px] font-semibold">{today.title}</h2>
        <p className="mt-1 text-sm text-ink-soft">{today.line}</p>
        <p className="mt-0.5 text-[13px] text-muted">{today.description}</p>
        <h3 className="mt-5 font-sans text-[16px] font-medium">{tr("Today's selection")}</h3>
        <ul className="mt-1 divide-y divide-line">
          {today.tracks.map((t: any, i: number) => <TrackRow key={t.key} t={t} n={i + 1} onSave={toggleSave} onReplace={replace} />)}
        </ul>
        <div className="mt-3 flex items-center justify-between">
          <span className="rounded-full bg-sage-soft px-3 py-1 text-[12px] text-sage">{tr("{count} songs", { count: today.count })}</span>
          {d.connections.length > 0 ? (
            today.provider_playlist_url ? <a href={today.provider_playlist_url} target="_blank" rel="noreferrer" className="text-sm text-sage">{tr("Open in Spotify →")}</a>
              : <Button size="sm" variant="secondary" onClick={async () => { const r = await post("/soundtrack/today/save-to/spotify", {}); o.setData({ ...d, today: { ...today, provider_playlist_url: r.url } }); }}>{tr("Save to Spotify")}</Button>
          ) : <span className="text-[12px] text-muted">{tr("Tap a song to listen on Spotify")}</span>}
        </div>
      </DarkCard>

      <section>
        <h2 className="mb-3 font-sans text-[18px] font-medium">{tr("Explore your mood")}</h2>
        <div className="flex flex-wrap gap-2">
          {d.moods.map((m: any) => (
            <button key={m.key} aria-pressed={mood?.key === m.key} onClick={async () => setMood(mood?.key === m.key ? null : await get(`/soundtrack/moods/${m.key}`))}
              className={cx("rounded-full border px-4 py-1.5 text-sm", mood?.key === m.key ? "border-sage bg-sage-soft text-ink" : "border-line text-ink-soft")}>{m.chip}</button>
          ))}
        </div>
        {mood && (
          <DarkCard className="fade-in mt-3">
            <h3 className="font-display text-xl">{mood.title}</h3>
            <p className="text-sm text-muted">{mood.line}</p>
            <ul className="mt-2 divide-y divide-line">{mood.tracks.map((t: any) => <TrackRow key={t.key} t={t} onSave={toggleSave} />)}</ul>
          </DarkCard>
        )}
      </section>

      {d.favourite_artists.length > 0 && (
        <section>
          <h2 className="mb-3 font-sans text-[18px] font-medium">{tr("Favourite artists")}</h2>
          <div className="flex gap-3 overflow-x-auto no-scrollbar">
            {d.favourite_artists.map((a: string) => (
              <div key={a} className="w-20 shrink-0 text-center"><ArtTile seed={a} className="w-20 rounded-full" /><p className="mt-1.5 truncate text-[12px] text-ink-soft">{a}</p></div>
            ))}
          </div>
        </section>
      )}

      <section>
        <h2 className="mb-2 font-sans text-[18px] font-medium">{tr("Saved songs")}</h2>
        {d.saved.length ? <DarkCard><ul className="divide-y divide-line">{d.saved.map((t: any) => <TrackRow key={t.key} t={t} onSave={toggleSave} />)}</ul></DarkCard>
          : <p className="text-sm text-muted">{tr("Tap the heart on any song to keep it here.")}</p>}
      </section>

      <section>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="font-sans text-[18px] font-medium">{tr("Discover something new")}</h2>
          <button onClick={async () => setDisc((await get("/soundtrack/discover")).tracks)} className="text-sm text-sage">{disc ? tr("Refresh") : tr("Show me")}</button>
        </div>
        {disc && <DarkCard className="fade-in"><ul className="divide-y divide-line">{disc.map((t: any) => <TrackRow key={t.key} t={t} onSave={toggleSave} />)}</ul></DarkCard>}
      </section>

      <DarkCard>
        <h2 className="font-sans text-[16px] font-medium">{tr("Listening")}</h2>
        {d.connections.length ? (
          <p className="mt-1 text-sm text-ink-soft">{tr("Connected to Spotify")}{d.connections[0].display_name ? ` as ${d.connections[0].display_name}` : ""}. <button className="text-sage" onClick={async () => { await del("/soundtrack/connect/spotify"); o.reload(); }}>{tr("Disconnect")}</button></p>
        ) : (
          <>
            <p className="mt-1 text-sm text-ink-soft">{tr("Your soundtrack works without an account: every song opens on Spotify, Apple Music or YouTube Music.")}</p>
            <Button size="sm" variant="secondary" className="mt-3" onClick={async () => {
              try { const r = await post("/soundtrack/connect/spotify", {}); window.location.href = r.url; } catch (e: any) { alert(e.message); }
            }}>{tr("Connect Spotify")}</Button>
          </>
        )}
        <button onClick={() => setSetup(true)} className="mt-3 block text-sm text-muted underline">{tr("Music preferences")}</button>
      </DarkCard>
      <p className="text-center text-[12px] text-muted">{d.note}</p>
    </div>
  );
}

function Setup({ initial, first, onDone }: { initial: any; first: boolean; onDone: () => void }) {
  const opts = useApi<any>("/soundtrack/options");
  const [p, setP] = useState<any>(initial);
  const [artist, setArtist] = useState("");
  if (!opts.data) return <Loading />;
  const O = opts.data;
  const tog = (k: string, v: string) => setP({ ...p, [k]: p[k].includes(v) ? p[k].filter((x: string) => x !== v) : [...p[k], v] });
  return (
    <div className="flex flex-col gap-6 pb-8">
      <header className="pt-2">
        <p className="text-[13px] font-medium text-muted">{tr("Your soundtrack")}</p>
        <h1 className="mt-1 text-[32px] leading-tight">{tr("Every feeling has a soundtrack.")}</h1>
        <p className="mt-1 text-muted">{tr("A few optional questions so the music feels like yours. Skip anything.")}</p>
      </header>
      <section><h2 className="mb-2 font-sans text-[16px] font-medium">{tr("What do you enjoy?")}</h2>
        <div className="flex flex-wrap gap-2">{Object.entries(O.genres).map(([k, v]: any) => <Chip key={k} selected={p.genres.includes(k)} onClick={() => tog("genres", k)}>{v}</Chip>)}</div></section>
      <section><h2 className="mb-2 font-sans text-[16px] font-medium">{tr("Artists you listen to")}</h2>
        <div className="flex gap-2"><input value={artist} onChange={(e) => setArtist(e.target.value)} placeholder={tr("e.g. Frank Ocean")} list="artists"
          className="flex-1 rounded-xl border border-line bg-paper px-4 py-2.5 text-[15px]" />
          <Button size="sm" variant="secondary" onClick={() => { if (artist.trim()) { setP({ ...p, artists: [...p.artists, artist.trim()] }); setArtist(""); } }}>{tr("Add")}</Button></div>
        <datalist id="artists">{O.artists.map((a: string) => <option key={a} value={a} />)}</datalist>
        <div className="mt-2 flex flex-wrap gap-2">{p.artists.map((a: string) => <Chip key={a} selected onClick={() => tog("artists", a)}>{a} ×</Chip>)}</div></section>
      <section><h2 className="mb-2 font-sans text-[16px] font-medium">{tr("Should music match your mood, or change it?")}</h2>
        <div className="flex flex-wrap gap-2">{Object.entries(O.mood_goal).map(([k, v]: any) => <Chip key={k} selected={p.mood_goal === k} onClick={() => setP({ ...p, mood_goal: k })}>{v}</Chip>)}</div></section>
      <section><h2 className="mb-2 font-sans text-[16px] font-medium">{tr("Familiar songs or something new?")}</h2>
        <div className="flex flex-wrap gap-2">{Object.entries(O.discovery).map(([k, v]: any) => <Chip key={k} selected={p.discovery === k} onClick={() => setP({ ...p, discovery: k })}>{v}</Chip>)}</div></section>
      <section><h2 className="mb-2 font-sans text-[16px] font-medium">{tr("Languages")}</h2>
        <div className="flex flex-wrap gap-2">{Object.entries(O.languages).map(([k, v]: any) => <Chip key={k} selected={p.languages.includes(k)} onClick={() => tog("languages", k)}>{v}</Chip>)}</div>
        <p className="mt-1 text-xs text-muted">{tr("Leave empty for any language.")}</p></section>
      <section><h2 className="mb-2 font-sans text-[16px] font-medium">{tr("Anything you'd rather not hear?")}</h2>
        <div className="flex flex-wrap gap-2">{Object.entries(O.genres).map(([k, v]: any) => <Chip key={k} selected={p.disliked_genres.includes(k)} onClick={() => tog("disliked_genres", k)}>{v}</Chip>)}</div>
        <label className="mt-3 flex items-center gap-2 text-sm text-ink-soft"><input type="checkbox" checked={p.clean_only} onChange={(e) => setP({ ...p, clean_only: e.target.checked })} />{" "}{tr("Prefer clean versions")}</label></section>
      <Notice>{tr("We only use what you choose here, never assumptions about who you are.")}</Notice>
      <div className="flex gap-3">
        <Button onClick={async () => { await put("/soundtrack/preferences", { preferences: p, completed: true }); onDone(); }}>{tr("Show my soundtrack")}</Button>
        {first && <Button variant="ghost" onClick={async () => { await post("/soundtrack/preferences/skip", {}); onDone(); }}>{tr("Skip for now")}</Button>}
      </div>
    </div>
  );
}
