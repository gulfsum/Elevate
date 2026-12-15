"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ResourceList } from "@/components/SafetyPanel";
import { Logo } from "@/components/AppShell";
import { Loading, Select } from "@/components/ui";
import { get } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { CrisisResources } from "@/lib/types";

const COUNTRIES = [["AE", "United Arab Emirates"], ["SA", "Saudi Arabia"], ["GB", "United Kingdom"], ["US", "United States"], ["XX", "Somewhere else"]];

/** Public crisis page. No sign-in, no plan check, minimal dependencies. */
export default function Help() {
  const { user } = useAuth();
  const [country, setCountry] = useState<string>("");
  const [res, setRes] = useState<CrisisResources | null>(null);
  useEffect(() => { if (user?.country && !country) setCountry(user.country); }, [user, country]);
  useEffect(() => {
    get<CrisisResources>(`/safety/resources${country ? `?country=${country}` : ""}`).then(setRes).catch(() => setRes(null));
  }, [country]);
  return (
    <div className="mx-auto min-h-dvh max-w-2xl px-5 py-6">
      <div className="mb-10 flex items-center justify-between"><Logo /><Link href={user ? "/dashboard" : "/"} className="text-sm text-muted underline">{tr("Back")}</Link></div>
      <h1 className="mb-4 text-4xl text-ink">{tr("You don't have to face this alone")}</h1>
      <p className="mb-6 leading-relaxed text-ink-soft">{tr("If you might act on thoughts of harming yourself or someone else, or you're in danger,")}{" "}<strong>{tr("call your local emergency number now")}</strong>{" "}{tr("or go to the nearest emergency department. If you can, contact someone you trust and ask them to stay with you.")}</p>
      <div className="mb-6 max-w-xs">
        <label htmlFor="country" className="mb-1 block text-sm font-medium">{tr("Where are you?")}</label>
        <Select id="country" value={country} onChange={(e) => setCountry(e.target.value)}>
          <option value="">{tr("Choose a country")}</option>
          {COUNTRIES.map(([c, n]) => <option key={c} value={c}>{tr(n)}</option>)}
        </Select>
      </div>
      {res ? <ResourceList resources={res} /> : (
        <div>
          <Loading label={tr("Loading local numbers")} />
          <p className="text-sm text-ink-soft">{tr("If this doesn't load, call your local emergency number. In the UAE: 999 (police) or 998 (ambulance).")}</p>
        </div>
      )}
      <div className="mt-10 rounded-2xl bg-beige/60 p-5 text-sm leading-relaxed text-ink-soft">
        <p className="mb-2 font-medium text-ink">{tr("While you reach out")}</p>
        <p>{tr("Try to move away from anything you could use to hurt yourself. Slow your breathing: in for about four seconds, out for about six. Name five things you can see around you. You can come back to Elevate any time, but please contact a person first.")}</p>
      </div>
      <p className="mt-6 text-xs text-muted">{tr("Phone numbers are reviewed regularly; please tell us if one is wrong. EUNOIA is not a crisis service and cannot contact anyone on your behalf.")}</p>
    </div>
  );
}
