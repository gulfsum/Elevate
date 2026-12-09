"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, ErrorText, Field, Input } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { User } from "@/lib/types";
import { AuthLayout } from "@/components/AuthLayout";

export default function Register() {
  const router = useRouter();
  const { setUser } = useAuth();
  const [form, setForm] = useState({ display_name: "", email: "", password: "" });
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
      router.replace("/onboarding");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't create your account.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <AuthLayout title="Create your space" subtitle="Private by default. You decide what to share.">
      <form onSubmit={submit} className="flex flex-col gap-5">
        <Field label="What should we call you?" htmlFor="name" hint="A first name or nickname is fine.">
          <Input id="name" required maxLength={80} value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
        </Field>
        <Field label="Email" htmlFor="email"><Input id="email" type="email" autoComplete="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
        <Field label="Password" htmlFor="password" hint="At least 10 characters, with upper and lower case letters and a number.">
          <Input id="password" type="password" autoComplete="new-password" required minLength={10} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </Field>
        <label className="flex gap-3 text-sm text-ink-soft">
          <input type="checkbox" className="mt-1 accent-[#4f6b58]" checked={terms} onChange={(e) => setTerms(e.target.checked)} required />
          <span>I agree to the <Link href="/legal/terms" className="underline">Terms</Link> and <Link href="/legal/privacy" className="underline">Privacy Policy</Link>, and I am 18 or older.</span>
        </label>
        <label className="flex gap-3 text-sm text-ink-soft">
          <input type="checkbox" className="mt-1 accent-[#4f6b58]" checked={sensitive} onChange={(e) => setSensitive(e.target.checked)} required />
          <span>I consent to Elevate storing wellbeing information I choose to share (such as check-ins and questionnaire answers) to provide the service. It is encrypted and never sold.</span>
        </label>
        <ErrorText error={error} />
        <Button type="submit" size="lg" loading={busy}>Create account</Button>
        <p className="text-center text-sm text-muted">Already have an account? <Link href="/login" className="text-ink underline">Sign in</Link></p>
      </form>
    </AuthLayout>
  );
}
