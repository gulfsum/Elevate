/** Original, lightweight landscape illustrations (inline SVG, no external images). */
import { cx } from "./ui";

type Kind = "dawn" | "hills" | "sun" | "dusk" | "mist" | "leaves" | "horizon" | "vinyl" | "paper" | "coffee" | "water" | "path" | "road"
  | "sprout" | "lanterns" | "chart" | "ivory" | "night";

const SKY: Record<string, [string, string]> = {
  dawn: ["#f3c9a0", "#f6e6cf"], hills: ["#cfe0d2", "#eef1e6"], sun: ["#f2d79f", "#f7eedb"], dusk: ["#b9a3c4", "#f0c9a6"],
  mist: ["#c9d6d0", "#eef0ea"], leaves: ["#d7e4d3", "#f2f0e6"], horizon: ["#a9c3cf", "#f1e5cf"], coffee: ["#e9cfae", "#f6ecdc"],
  water: ["#bcd6db", "#eef3ee"], path: ["#d9e2c8", "#f4f0e2"], road: ["#f0c7a0", "#f4e7d2"], sprout: ["#dce8d6", "#f5f2e8"],
  lanterns: ["#2c3f52", "#a37f6b"], night: ["#1b2b3a", "#46566a"], vinyl: ["#203a2d", "#2f5240"], paper: ["#efe7d8", "#f8f4ea"],
  chart: ["#1f3328", "#2b4637"], ivory: ["#f2ede1", "#f8f5ec"],
};

export function Scene({ kind = "hills", className, label }: { kind?: Kind | string; className?: string; label?: string }) {
  const k = (kind in SKY ? kind : "hills") as Kind;
  const [a, b] = SKY[k];
  const id = `g-${k}`;
  return (
    <svg viewBox="0 0 400 220" preserveAspectRatio="xMidYMid slice" className={cx("block h-full w-full", className)} role={label ? "img" : undefined}
      aria-label={label} aria-hidden={label ? undefined : true}>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={a} /><stop offset="1" stopColor={b} /></linearGradient>
      </defs>
      <rect width="400" height="220" fill={`url(#${id})`} />
      {(k === "dawn" || k === "sun" || k === "road" || k === "horizon" || k === "dusk") && <circle cx="270" cy={k === "dusk" ? 150 : 110} r="38" fill="#f6b26b" opacity=".9" />}
      {(k === "night" || k === "lanterns") && <><circle cx="300" cy="55" r="16" fill="#f2ead2" opacity=".9" />{[40, 90, 150, 210, 340, 370].map((x, i) => <circle key={i} cx={x} cy={20 + (i * 17) % 50} r="1.4" fill="#f2ead2" />)}</>}
      {k === "mist" && [0, 1, 2].map((i) => <rect key={i} x={-20 + i * 60} y={70 + i * 22} width="440" height="10" rx="5" fill="#fff" opacity=".35" />)}
      {k !== "vinyl" && k !== "paper" && k !== "chart" && k !== "ivory" && k !== "coffee" && <>
        <path d="M0 150 C 60 110, 120 120, 180 140 S 300 120, 400 135 V220 H0Z" fill="#7f9c86" opacity=".75" />
        <path d="M0 175 C 80 150, 160 165, 230 175 S 340 160, 400 170 V220 H0Z" fill="#4f6b58" opacity=".9" />
        <path d="M0 200 C 90 185, 200 195, 260 200 S 360 190, 400 196 V220 H0Z" fill="#2f4a3a" />
      </>}
      {k === "water" && <><rect x="0" y="168" width="400" height="52" fill="#8fb3ba" /><path d="M20 185h40M120 195h60M250 182h50M320 200h40" stroke="#eef3ee" strokeWidth="2" strokeLinecap="round" opacity=".7" /></>}
      {k === "path" && <path d="M180 220 C 200 190, 210 170, 205 150" stroke="#e8dcc0" strokeWidth="14" fill="none" strokeLinecap="round" />}
      {k === "road" && <path d="M150 220 L 205 150 L 215 150 L 260 220Z" fill="#3a3a36" opacity=".8" />}
      {k === "sprout" && <g transform="translate(200 150)"><path d="M0 40 V0" stroke="#3c5444" strokeWidth="3" /><path d="M0 8 C -20 -6, -30 4, -28 14 C -14 16, -4 12, 0 8Z M0 0 C 18 -16, 32 -8, 30 4 C 16 8, 4 4, 0 0Z" fill="#6f9a77" /></g>}
      {(k === "leaves" || k === "hills") && [[60, 120], [90, 128], [330, 118]].map(([x, y], i) => <g key={i}><rect x={x - 1.5} y={y} width="3" height="22" fill="#3c5444" /><circle cx={x} cy={y} r="13" fill="#5f8a6a" /></g>)}
      {k === "lanterns" && [110, 200, 290].map((x, i) => <g key={i}><path d={`M${x} 0 V${60 + i * 10}`} stroke="#e7d8b0" strokeWidth="1" /><rect x={x - 9} y={60 + i * 10} width="18" height="24" rx="8" fill="#f2c06b" opacity=".9" /></g>)}
      {k === "coffee" && <g>
        <rect x="0" y="160" width="400" height="60" fill="#b08866" /><rect x="0" y="160" width="400" height="6" fill="#c9a17d" />
        <ellipse cx="200" cy="170" rx="70" ry="10" fill="#efe6d8" /><path d="M160 120 h80 v30 a40 25 0 0 1 -80 0z" fill="#f4ede2" />
        <path d="M240 128 a14 12 0 1 1 0 22" stroke="#f4ede2" strokeWidth="6" fill="none" />
        <path d="M185 108 c -8 -12, 8 -18, 0 -32 M205 108 c -8 -12, 8 -18, 0 -32 M225 108 c -8 -12, 8 -18, 0 -32" stroke="#fff" strokeWidth="3" fill="none" opacity=".6" strokeLinecap="round" />
      </g>}
      {k === "vinyl" && <g transform="translate(200 110)"><circle r="86" fill="#101a15" /><circle r="70" fill="none" stroke="#2a3a31" /><circle r="55" fill="none" stroke="#2a3a31" /><circle r="40" fill="none" stroke="#2a3a31" /><circle r="26" fill="#a3cbac" /><circle r="4" fill="#101a15" /></g>}
      {k === "paper" && <g><rect x="110" y="30" width="180" height="170" rx="6" fill="#fffdf7" stroke="#e4dccb" /><path d="M135 70h130M135 95h130M135 120h100M135 145h120" stroke="#d6ccb8" strokeWidth="3" strokeLinecap="round" /></g>}
    </svg>
  );
}

export const ACTIVITY_SCENE: Record<string, Kind> = {
  outside: "hills", pleasures: "coffee", connection: "lanterns", growth: "sprout", relax: "water", movement: "path", solo_adventure: "road",
};

/** A small square "artwork" tile for songs, generated from the title. Real artwork only comes from a provider. */
export function ArtTile({ seed, className, artwork }: { seed: string; className?: string; artwork?: string | null }) {
  if (artwork) return <img src={artwork} alt="" className={cx("aspect-square rounded-xl object-cover", className)} />;
  let h = 0;
  for (const c of seed) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  const hues = [[150, 25], [28, 45], [200, 25], [100, 20], [340, 25], [45, 40]][h % 6];
  return (
    <div aria-hidden="true" className={cx("aspect-square overflow-hidden rounded-xl", className)}
      style={{ background: `radial-gradient(circle at ${20 + (h % 60)}% ${30 + (h % 40)}%, hsl(${hues[0]} ${hues[1]}% 72%), hsl(${hues[0] + 20} ${hues[1]}% 28%))` }} />
  );
}
