"use client";
import Link from "next/link";
import { AppShell, MORE } from "@/components/AppShell";
import { useAuth } from "@/lib/auth";
import { useRouter } from "next/navigation";

export default function More() {
  return <AppShell><MoreInner /></AppShell>;
}

function MoreInner() {
  const { logout, user } = useAuth();
  const router = useRouter();
  return (
    <div className="fade-in">
      <h1 className="mb-6 text-3xl">More</h1>
      <ul className="divide-y divide-line overflow-hidden rounded-[1.25rem] border border-line bg-paper">
        {MORE.map((m) => (
          <li key={m.href}>
            <Link href={m.href} className="flex items-center justify-between px-5 py-4 hover:bg-beige/50">
              <span><span className="block text-[15px] text-ink">{m.label}</span><span className="text-sm text-muted">{m.hint}</span></span>
              <span aria-hidden="true" className="text-muted">›</span>
            </Link>
          </li>
        ))}
        {(user?.role === "admin" || user?.role === "clinical_admin") && <li><Link href="/admin" className="block px-5 py-4 hover:bg-beige/50">Admin</Link></li>}
      </ul>
      <button onClick={async () => { await logout(); router.replace("/"); }} className="mt-6 w-full rounded-full border border-line py-3 text-sm text-ink-soft">Sign out</button>
    </div>
  );
}
