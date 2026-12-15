import "../src/app/globals.css";
import { createRoot } from "react-dom/client";
import { useEffect } from "react";
import { installMockApi, signInAsDemo } from "./mockApi";
import { navigate, useLoc } from "./shims/nav";
import { AuthProvider, useAuth } from "@/lib/auth";
import { LocaleRoot } from "@/components/LocaleRoot";
import { t as tr } from "@/lib/i18n";

import Landing from "@/app/page";
import Login from "@/app/login/page";
import Register from "@/app/register/page";
import Onboarding from "@/app/onboarding/page";
import Dashboard from "@/app/dashboard/page";
import CheckIn from "@/app/check-in/page";
import Assessments from "@/app/assessments/page";
import Take from "@/app/assessments/take/page";
import Result from "@/app/assessments/result/page";
import Companion from "@/app/companion/page";
import Programmes from "@/app/programmes/page";
import Today from "@/app/programmes/today/page";
import Journal from "@/app/journal/page";
import Progress from "@/app/progress/page";
import Library from "@/app/library/page";
import Article from "@/app/library/article/page";
import Billing from "@/app/billing/page";
import Settings from "@/app/settings/page";
import Help from "@/app/help/page";
import Privacy from "@/app/legal/privacy/page";
import Terms from "@/app/legal/terms/page";
import More from "@/app/more/page";
import Soundtrack from "@/app/soundtrack/page";
import Comfort from "@/app/comfort/page";
import Letters from "@/app/letters/page";
import Wrapped from "@/app/wrapped/page";
import Twin from "@/app/twin/page";
import Wellness from "@/app/wellness/page";
import Thoughts from "@/app/thoughts/page";
import ProgrammeSession from "@/app/programmes/session/page";
import Moment from "@/app/moment/page";
import InnerMap from "@/app/inner-map/page";
import Plan from "@/app/plan/page";
import SupportCircle from "@/app/support-circle/page";
import AudioCompanion from "@/app/audio/page";
import Reminders from "@/app/reminders/page";

installMockApi();

const ROUTES: Record<string, () => React.ReactNode> = {
  "/": Landing, "/login": Login, "/register": Register, "/onboarding": Onboarding, "/dashboard": Dashboard,
  "/check-in": CheckIn, "/assessments": Assessments, "/assessments/take": Take, "/assessments/result": Result,
  "/companion": Companion, "/programmes": Programmes, "/programmes/today": Today, "/journal": Journal,
  "/progress": Progress, "/library": Library, "/library/article": Article, "/billing": Billing, "/settings": Settings,
  "/help": Help, "/legal/privacy": Privacy, "/legal/terms": Terms,
  "/more": More, "/soundtrack": Soundtrack, "/comfort": Comfort, "/letters": Letters, "/wrapped": Wrapped, "/twin": Twin,
  "/wellness": Wellness, "/thoughts": Thoughts, "/programmes/session": ProgrammeSession,
  "/moment": Moment, "/inner-map": InnerMap, "/plan": Plan, "/support-circle": SupportCircle, "/audio": AudioCompanion,
  "/reminders": Reminders,
};

function Banner() {
  const { user, reload } = useAuth();
  return (
    <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 bg-ink px-4 py-2 text-center text-xs text-ivory">
      <span>{tr("Preview with sample data. Nothing you enter leaves this page.")}</span>
      {!user && (
        <button className="underline underline-offset-2" onClick={async () => { signInAsDemo(); await reload(); navigate("/dashboard"); }}>
          {tr("Skip to the app")}
        </button>
      )}
    </div>
  );
}

function App() {
  const { path } = useLoc();
  const Page = ROUTES[path] ?? Landing;
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      const a = (e.target as HTMLElement).closest("a");
      const href = a?.getAttribute("href");
      if (!a || !href || a.target === "_blank" || e.defaultPrevented) return;
      if (href.startsWith("/")) { e.preventDefault(); navigate(href); }
      else if (href.startsWith("tel:")) { e.preventDefault(); }
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);
  return <><Banner /><Page /></>;
}

createRoot(document.getElementById("root")!).render(<AuthProvider><LocaleRoot><App /></LocaleRoot></AuthProvider>);
