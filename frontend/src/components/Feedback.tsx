"use client";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Button, Chip, ErrorText, Sheet, Textarea, cx } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { track } from "@/lib/analytics";
import { t as tr, useT } from "@/lib/i18n";
import { APP_VERSION, platform } from "@/lib/native";

const KINDS = [["idea", "An idea"], ["problem", "Something's not working"], ["praise", "Something I like"], ["other", "Something else"]] as const;
const MOODS = [["love", "😍", "Love it"], ["okay", "🙂", "It's okay"], ["confused", "😕", "Confused"], ["frustrated", "😣", "Frustrated"]] as const;

/** The beta feedback button: a small speech bubble in the header that opens a short form. */
export function FeedbackButton({ className, label }: { className?: string; label?: boolean }) {
  const [open, setOpen] = useState(false);
  const t = useT();
  return (
    <>
      <button onClick={() => { setOpen(true); track("feedback_opened"); }} aria-label={t("Send feedback")}
        className={cx(label ? "flex min-h-10 items-center gap-2 rounded-xl px-3 text-start text-ink-soft hover:bg-beige"
          : "grid h-11 w-11 place-items-center rounded-full text-ink-soft hover:bg-beige", className)}>
        <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M5 5h14a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-8l-4 3.5V16H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z" /><path d="M8.5 9.5h7M8.5 12.5h4.5" /></svg>
        {label && t("Send feedback")}
      </button>
      <FeedbackSheet open={open} onClose={() => setOpen(false)} />
    </>
  );
}

export function FeedbackSheet({ open, onClose }: { open: boolean; onClose: () => void }) {
  const path = usePathname();
  const t = useT();
  const [kind, setKind] = useState<string>("idea");
  const [mood, setMood] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  function close() { onClose(); setTimeout(() => { setSent(false); setMessage(""); setMood(null); setError(null); }, 200); }
  async function send() {
    setBusy(true); setError(null);
    try {
      await post("/beta/feedback", { kind, mood, message, screen: path, platform: platform(), app_version: APP_VERSION });
      setSent(true);
    } catch (e) { setError(e instanceof ApiError ? e.message : tr("Couldn't send. Please try again.")); } finally { setBusy(false); }
  }
  return (
    <Sheet open={open} onClose={close} title={t("Send feedback")}>
      {sent ? (
        <div className="flex flex-col gap-4 py-2">
          <p className="text-[16px] text-ink">{t("Thank you. We read every message, and it shapes what we build next.")}</p>
          <Button full onClick={close}>{t("Done")}</Button>
        </div>
      ) : (
        <div className="flex flex-col gap-4">
          <p className="text-[14px] text-ink-soft">{t("You're one of the first people using EUNOIA. Tell us what's working and what isn't.")}</p>
          <div role="group" aria-label={t("What is it about?")} className="flex flex-wrap gap-2">
            {KINDS.map(([k, l]) => <Chip key={k} selected={kind === k} onClick={() => setKind(k)}>{t(l)}</Chip>)}
          </div>
          <div role="group" aria-label={t("How does EUNOIA feel so far?")} className="flex gap-2">
            {MOODS.map(([k, e, l]) => (
              <button key={k} onClick={() => setMood(mood === k ? null : k)} aria-pressed={mood === k} aria-label={t(l)}
                className={cx("flex min-h-12 flex-1 flex-col items-center justify-center rounded-2xl border text-[12px]", mood === k ? "border-primary bg-selected text-ink" : "border-line text-ink-soft")}>
                <span className="text-[20px]" aria-hidden="true">{e}</span>{t(l)}</button>
            ))}
          </div>
          <label className="text-[14px] text-ink-soft">{t("Your message")}
            <Textarea rows={4} maxLength={4000} value={message} onChange={(e) => setMessage(e.target.value)} className="mt-1"
              placeholder={t("What happened, or what would make this better?")} /></label>
          <p className="text-[12px] text-muted">{t("We see your message and which screen you were on, nothing else. Please don't use this for urgent help: tap Need a moment instead.")}</p>
          <ErrorText error={error} />
          <Button full loading={busy} disabled={!message.trim()} onClick={send}>{t("Send")}</Button>
        </div>
      )}
    </Sheet>
  );
}
