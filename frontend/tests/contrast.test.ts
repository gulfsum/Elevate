/**
 * WCAG 2.2 AA contrast for the EUNOIA colour tokens, in light and dark mode.
 * Reads the real values from globals.css, so a token change that breaks contrast fails this test.
 */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(join(__dirname, "../src/app/globals.css"), "utf8");
function block(start: string) {
  const i = css.indexOf(start);
  return css.slice(i, css.indexOf("\n}", i));
}
function tokens(src: string) {
  const out: Record<string, string> = {};
  for (const m of src.matchAll(/--color-([a-z-]+):\s*(#[0-9a-fA-F]{6})/g)) out[m[1]] ??= m[2];
  return out;
}
const light = tokens(block("@theme {"));
const dark = { ...light, ...tokens(block('html[data-theme="dark"] {')) };

const lum = (hex: string) => {
  const [r, g, b] = hex.slice(1).match(/../g)!.map((x) => parseInt(x, 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
export const ratio = (a: string, b: string) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

const SURFACES = ["background", "surface", "surface-secondary", "programme", "reflection", "selected"];
// [foreground, backgrounds, minimum ratio, why]
const PAIRS: [string, string[], number, string][] = [
  ["text-primary", SURFACES, 4.5, "body text"],
  ["text-secondary", SURFACES, 4.5, "secondary text"],
  ["text-muted", SURFACES, 4.5, "captions and hints"],
  ["primary", ["background", "surface", "surface-secondary", "programme", "reflection"], 4.5, "links and text buttons"],
  ["primary-foreground", ["primary"], 4.5, "text on primary buttons"],
  ["on-editorial", ["editorial"], 4.5, "text on letter cards"],
  ["error", ["background", "surface", "error-soft"], 4.5, "help button and error text"],
  ["warning", ["background", "warning-soft"], 4.5, "notices"],
  ["border-strong", ["background", "surface"], 3, "input and control outlines (non-text 3:1)"],
  ["primary", ["selected", "surface-secondary"], 3, "selected outline and progress fill (non-text 3:1)"],
];

for (const [name, t] of [["light", light], ["dark", dark]] as const) {
  describe(`${name} mode contrast`, () => {
    for (const [fg, bgs, min, why] of PAIRS)
      for (const bg of bgs)
        it(`${fg} on ${bg} ≥ ${min}:1 (${why})`, () => {
          expect(t[fg], `missing token ${fg}`).toBeTruthy();
          expect(t[bg], `missing token ${bg}`).toBeTruthy();
          expect(ratio(t[fg], t[bg])).toBeGreaterThanOrEqual(min);
        });
  });
}

describe("palette", () => {
  it("uses the official EUNOIA colours", () => {
    expect(light.background).toBe("#F1EEE4");
    expect(light["text-primary"]).toBe("#263D34");
    expect(light.signature).toBe("#789B91");
    expect(light["reflection-strong"]).toBe("#A9C5D5");
    expect(light["programme-strong"]).toBe("#B5C5AE");
    expect(light.editorial).toBe("#E6DCCB");
    expect(dark.background).toBe("#192A21");
    expect(dark["surface-secondary"]).toBe("#263D34");
    expect(dark.surface).toBe("#30483A");
    expect(dark["text-primary"]).toBe("#F1EEE4");
    expect(dark["text-secondary"]).toBe("#C3CEC4");
    expect(dark.primary).toBe("#A9C5D5");
  });
  it("never uses pure black or pure white as a surface", () => {
    for (const t of [light, dark]) for (const k of SURFACES) expect(["#000000", "#FFFFFF", "#ffffff"]).not.toContain(t[k]);
  });
});
