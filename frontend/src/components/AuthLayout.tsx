import Link from "next/link";
import { Logo } from "./AppShell";

export function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col items-center px-5 py-6">
      <div className="w-full max-w-md">
        <div className="mb-14 flex justify-between"><Logo /><Link href="/help" className="text-sm text-alert">Get help now</Link></div>
        <h1 className="mb-2 text-4xl text-ink">{title}</h1>
        <p className="mb-8 text-ink-soft">{subtitle}</p>
        {children}
      </div>
    </div>
  );
}
