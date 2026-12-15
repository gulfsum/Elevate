"use client";
import { t as tr } from "@/lib/i18n";
import { useState } from "react";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

// Theme tokens, so charts follow light and dark mode. Single series: identity never depends on colour alone.
const SERIES = "var(--color-primary)";
const GRID = "var(--color-border)";
const AXIS = "var(--color-text-muted)";

export interface Point { label: string; value: number | null }

function fmtDate(iso: string) {
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

/** One metric per chart (small multiples): no legend needed, tooltip on hover, table view for accessibility. */
export function TrendChart({ title, points, domain, unit, caption, reference, height = 160 }:
  { title: string; points: Point[]; domain: [number, number]; unit?: string; caption?: string; reference?: { y: number; label: string }; height?: number }) {
  const [table, setTable] = useState(false);
  const has = points.some((p) => p.value !== null);
  return (
    <figure className="rounded-[1.25rem] bg-surface p-4">
      <div className="mb-2 flex items-baseline justify-between gap-3">
        <figcaption className="text-sm font-medium text-ink">{title}</figcaption>
        <button className="min-h-10 px-1 text-[13px] text-sage underline-offset-4 hover:underline" onClick={() => setTable(!table)} aria-pressed={table}>
          {table ? tr("Show chart") : tr("Show table")}
        </button>
      </div>
      {!has ? (
        <p className="py-8 text-center text-sm text-muted">{tr("No data yet")}</p>
      ) : table ? (
        <table className="w-full text-sm">
          <thead><tr className="text-start text-muted"><th className="py-1 font-normal">{tr("Date")}</th><th className="py-1 font-normal">{tr("Value")}</th></tr></thead>
          <tbody>{points.map((p) => <tr key={p.label} className="border-t border-line"><td className="py-1">{fmtDate(p.label)}</td><td className="py-1">{p.value ?? "—"}{p.value !== null && unit ? ` ${unit}` : ""}</td></tr>)}</tbody>
        </table>
      ) : (
        <div style={{ height }} role="img" aria-label={tr("{title} chart. Use Show table for values.", { title: title })}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
              <CartesianGrid stroke={GRID} vertical={false} />
              <XAxis dataKey="label" tickFormatter={fmtDate} tick={{ fill: AXIS, fontSize: 11 }} axisLine={false} tickLine={false} minTickGap={24} />
              <YAxis domain={domain} tick={{ fill: AXIS, fontSize: 11 }} axisLine={false} tickLine={false} allowDecimals={false} />
              {reference && <ReferenceLine y={reference.y} stroke={AXIS} strokeDasharray="3 4" label={{ value: reference.label, fill: AXIS, fontSize: 10, position: "insideTopRight" }} />}
              <Tooltip cursor={{ stroke: AXIS, strokeDasharray: "2 3" }} labelFormatter={(l) => fmtDate(String(l))}
                formatter={(v) => [`${v}${unit ? ` ${unit}` : ""}`, title]}
                contentStyle={{ borderRadius: 12, border: tr("1px solid var(--color-border)"), fontSize: 13, color: "var(--color-text-primary)", background: "var(--color-surface)" }} />
              <Line type="monotone" dataKey="value" stroke={SERIES} strokeWidth={2} dot={{ r: 4, fill: SERIES, stroke: "var(--color-surface)", strokeWidth: 2 }}
                activeDot={{ r: 6 }} connectNulls isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
      {caption && <p className="mt-2 text-xs text-muted">{caption}</p>}
    </figure>
  );
}
