/** Personalisation from the first run: what people want help with, and how Home meets today's feeling. */
import { t as tr } from "./i18n";

// What people would like help with, in their words. Each maps to existing goals (for programme suggestions)
// and to activity interests (for the daily idea).
export const HELP_WITH: { key: string; label: string; goals: string[]; interests: string[] }[] = [
  { key: "calm", label: "Feeling calmer", goals: ["anxiety", "stress"], interests: ["relax", "outside"] },
  { key: "myself", label: "Believing in myself", goals: ["self_esteem", "confidence"], interests: ["growth"] },
  { key: "energy", label: "Getting my energy back", goals: ["low_mood", "motivation"], interests: ["movement", "outside"] },
  { key: "sleep", label: "Sleeping better", goals: ["sleep"], interests: ["relax"] },
  { key: "overthinking", label: "Quieter overthinking", goals: ["overthinking"], interests: ["pleasures", "relax"] },
  { key: "people", label: "Feeling closer to people", goals: ["relationships", "boundaries"], interests: ["connection"] },
  { key: "past", label: "Making peace with the past", goals: ["feeling_safe"], interests: ["pleasures"] },
];

// The first step on Home follows today's feeling: gentler when the day is hard.
export function firstStepFor(feeling: string | null) {
  if (feeling === "struggling") return { title: "Take a moment first", body: "A short guided pause, at your pace. Urgent help is always one tap away.", href: "/moment" };
  if (feeling === "not_great") return { title: "Start small today", body: "The shorter version of your first session, about 5 minutes.", href: "" };
  return { title: "Your first session", body: "About 15 minutes, one step per screen. You can pause any time.", href: "" };
}

// A different gentle line each day, so it doesn't feel repetitive.
const LINES = ["Take today one step at a time.", "You don’t have to figure everything out today.", "Small steps still count.",
  "Be gentle with yourself today.", "However today goes, you’re allowed to go slowly.", "One thing at a time is enough."];
// When someone has told us how they feel today, the line meets them there.
const FEELING_LINE: Record<string, string> = {
  great: "Glad today feels good. Let's make the most of it, gently.",
  good: "A good day to take one small step.",
  okay: "An okay day is a fine day to begin.",
  not_great: "Let's keep today gentle. Small is more than enough.",
  struggling: "Today, only the next small thing. You're not alone in this.",
};
export const homeLine = (feeling?: string | null) => tr(feeling && FEELING_LINE[feeling] ? FEELING_LINE[feeling] : LINES[Math.floor(Date.now() / 86_400_000) % LINES.length]);
