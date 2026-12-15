"use client";
import { t as tr } from "@/lib/i18n";
import { useSearchParams } from "next/navigation";
import { Fragment, Suspense } from "react";
import { AppShell } from "@/components/AppShell";
import { ButtonLink, Card, Loading } from "@/components/ui";
import { useApi } from "@/lib/useApi";

/** Minimal, safe markdown: paragraphs, **bold**, *italic*. No HTML injection. */
function Md({ text }: { text: string }) {
  return (
    <>{text.split(/\n\n+/).map((para, i) => (
      <p key={i} className="mb-4 leading-relaxed text-ink-soft">
        {para.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).map((part, j) =>
          part.startsWith("**") ? <strong key={j} className="text-ink">{part.slice(2, -2)}</strong>
            : part.startsWith("*") ? <em key={j}>{part.slice(1, -1)}</em> : <Fragment key={j}>{part}</Fragment>)}
      </p>
    ))}</>
  );
}

function Article() {
  const slug = useSearchParams().get("slug");
  const { data: a, error, loading } = useApi<any>(slug ? `/library/articles/${slug}` : null);
  if (loading) return <Loading />;
  if (error) return <Card><p className="mb-3">{error.message}</p>{error.status === 402 && <ButtonLink href="/billing" size="sm">{tr("See plans")}</ButtonLink>}</Card>;
  if (!a) return null;
  return (
    <article className="mx-auto max-w-2xl">
      <p className="text-[13px] font-medium text-muted">{tr("{reading_minutes} min read", { reading_minutes: a.reading_minutes })}</p>
      <h1 className="mb-4 mt-1 text-4xl">{a.title}</h1>
      <p className="mb-8 text-lg text-ink-soft">{a.summary}</p>
      <Md text={a.body} />
      {a.intervention && (
        <Card className="mt-8">
          <p className="mb-1 text-[13px] font-medium text-muted">{tr("Evidence note")}</p>
          <p className="text-sm text-ink-soft">{a.intervention.evidence_summary} <strong>{tr("Limitations:")}</strong> {a.intervention.limitations}</p>
        </Card>
      )}
    </article>
  );
}

export default function ArticlePage() {
  return <AppShell><Suspense fallback={<Loading />}><Article /></Suspense></AppShell>;
}
