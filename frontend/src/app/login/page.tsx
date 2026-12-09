"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AuthLayout } from "@/components/AuthLayout";
import { Button, ErrorText, Field, Input } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { User } from "@/lib/types";

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const { setUser } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const u = await post<User>("/auth/login", { email, password });
      setUser(u);
      const next = params.get("next");
      router.replace(!u.onboarding_completed ? "/onboarding" : next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't sign in.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="flex flex-col gap-5">
      <Field label="Email" htmlFor="email"><Input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
      <Field label="Password" htmlFor="password"><Input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
      <ErrorText error={error} />
      <Button type="submit" loading={busy} size="lg">Sign in</Button>
      <p className="text-center text-sm text-muted">New here? <Link href="/register" className="text-ink underline">Create an account</Link></p>
    </form>
  );
}

export default function Login() {
  return (
    <AuthLayout title="Welcome back" subtitle="Sign in to continue where you left off.">
      <Suspense><LoginForm /></Suspense>
    </AuthLayout>
  );
}

