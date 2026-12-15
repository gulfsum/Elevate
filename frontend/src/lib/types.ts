export interface User {
  id: string;
  email: string;
  role: "user" | "clinical_admin" | "admin";
  display_name: string | null;
  onboarding_completed: boolean;
  country: string | null;
  language: string;
}

export interface CrisisResources {
  country: string;
  emergency: { name: string; phone?: string; url?: string; verified: boolean; note?: string }[];
  support: { name: string; phone?: string; url?: string; verified: boolean; note?: string }[];
  international: { name: string; phone?: string; url?: string }[];
  disclaimer: string;
}

export interface SafetyPayload {
  level: "check_in" | "elevated" | "urgent";
  kind: string;
  categories: string[];
  message: string;
  resources: CrisisResources;
  pause_recommendations: boolean;
}

export interface Subscription {
  effective_plan: "free" | "premium" | "elite";
  limits: Record<string, any>;
  subscription: null | {
    plan: string;
    interval: string | null;
    status: string;
    provider: string | null;
    current_period_end: string | null;
    cancel_at_period_end: boolean;
    past_due_since: string | null;
  };
  payments_mode: "stripe" | "mock" | "none";
  beta?: boolean;
}

export interface Activity {
  kind: "learn" | "practice" | "reflect" | "review" | "reassess";
  title: string;
  minutes: number;
  text?: string;
  article?: string | null;
  prompt?: string;
  exercise?: string;
  intervention?: string;
  instructions?: string[];
  journal_prompt?: string | null;
  instrument?: string;
  completed?: boolean;
}
