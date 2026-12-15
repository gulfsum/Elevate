"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { useBeta } from "@/lib/beta";
import { Button, ErrorText, Field, Input } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { User } from "@/lib/types";
import { AuthLayout } from "@/components/AuthLayout";
import { track } from "@/lib/analytics";

export default function Register() {
  return <Suspense><RegisterInner /></Suspense>;
}

function RegisterInner() {
  const router = useRouter();
  const { setUser } = useAuth();
  const [form, setForm] = useState({ display_name: "", email: "", password: "", invite_code: "" });
  const beta = useBeta();
  useEffect(() => {   // invite links look like /register?invite=CODE
    const code = new URLSearchParams(window.location.search).get("invite");
    if (code) setForm((f) => ({ ...f, invite_code: code }));
  }, []);
  const [terms, setTerms] = useState(false);
  const [sensitive, setSensitive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const u = await post<User>("/auth/register", { ...form, accept_terms: terms, accept_sensitive_data: sensitive });
      setUser(u);
      track("signed_up");
      router.replace("/onboarding");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : tr("Couldn't create your account."));
    } finally {
      setBusy(false);
    }
  }
  return (
    <AuthLayout title={tr("Create your space")} subtitle={tr("Private by default. You decide what to share.")}>
      <form onSubmit={submit} className="flex flex-col gap-5">
        {beta?.invite_only && (
          <Field label={tr("Invite code")} htmlFor="invite" hint={tr("EUNOIA is invite-only while we test it with a small group.")}>
            <Input id="invite" required autoCapitalize="none" autoCorrect="off" maxLength={64} value={form.invite_code} onChange={(e) => setForm({ ...form, invite_code: e.target.value })} />
          </Field>
        )}
        <Field label={tr("What should we call you?")} htmlFor="name" hint={tr("A first name or nickname is fine.")}>
          <Input id="name" required maxLength={80} value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
        </Field>
        <Field label={tr("Email")} htmlFor="email"><Input id="email" type="email" autoComplete="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
        <Field label={tr("Password")} htmlFor="password" hint={tr("At least 10 characters, with upper and lower case letters and a number.")}>
          <Input id="password" type="password" autoComplete="new-password" required minLength={10} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </Field>
        <label className="flex gap-3 text-sm text-ink-soft">
          <input type="checkbox" className="mt-1" checked={terms} onChange={(e) => setTerms(e.target.checked)} required />
          <span>{tr("I agree to the")}{" "}<Link href="/legal/terms" className="underline">{tr("Terms")}</Link>{" "}{tr("and")}{" "}<Link href="/legal/privacy" className="underline">{tr("Privacy Policy")}</Link>{tr(", and I am 18 or older.")}</span>
        </label>
        <label className="flex gap-3 text-sm text-ink-soft">
          <input type="checkbox" className="mt-1" checked={sensitive} onChange={(e) => setSensitive(e.target.checked)} required />
          <span>{tr("I consent to EUNOIA storing wellbeing information I choose to share (such as check-ins and questionnaire answers) to provide the service. It is encrypted and never sold.")}</span>
        </label>
        <ErrorText error={error} />
        <Button type="submit" size="lg" loading={busy}>{tr("Create account")}</Button>
        <p className="text-center text-sm text-muted">{tr("Already have an account?")}{" "}<Link href="/login" className="text-ink underline">{tr("Sign in")}</Link></p>
      </form>
    </AuthLayout>
  );
}
