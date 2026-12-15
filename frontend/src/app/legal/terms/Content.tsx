"use client";
import { LegalDoc } from "@/components/LegalDoc";
import { TERMS } from "@/content/legal";

export default function Content() {
  return <LegalDoc doc={TERMS} />;
}
