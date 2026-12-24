import { Check, Pencil, X } from "lucide-react";
import { useState } from "react";

import { Badge, Button, Card, Field, Page } from "../components/ui";
import { api, type Contribution, type Fact, type FactStatus, type Position } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { useAction, useResource } from "../lib/hooks";

const TABS: FactStatus[] = ["proposed", "confirmed", "rejected"];

function FactCard({ fact, positions, onDone }: { fact: Fact; positions: Position[]; onDone: () => Promise<void> }) {
  const { t, server } = useI18n();
  const [draft, setDraft] = useState<Fact>();
  const { busy, error, run } = useAction();
  const position = positions.find((p) => p.id === fact.position);
  const change = (action: () => Promise<unknown>) =>
    run(async () => {
      await action();
      setDraft(undefined);
      await onDone();
    });

  return (
    <li aria-label={fact.text} className="rounded-lg border border-line bg-card p-5">
      {draft ? (
        <div className="space-y-3">
          <Field label={t("Text")}>
            <textarea rows={3} value={draft.text} onChange={(e) => setDraft({ ...draft, text: e.target.value })} />
          </Field>
          {draft.kind === "skill" ? (
            <Field label={t("Group")}>
              <input value={draft.label} onChange={(e) => setDraft({ ...draft, label: e.target.value })} />
            </Field>
          ) : (
            <div className="flex flex-wrap gap-3">
              <Field label={t("Job or degree")}>
                <select
                  value={draft.position ?? ""}
                  onChange={(e) => setDraft({ ...draft, position: e.target.value || null })}
                >
                  <option value="">{t("None")}</option>
                  {positions.map((p) => <option key={p.id} value={p.id}>{p.title}, {p.organization}</option>)}
                </select>
              </Field>
              <Field label={t("Your role")}>
                <select
                  value={draft.contribution}
                  onChange={(e) => setDraft({ ...draft, contribution: e.target.value as Contribution })}
                >
                  {(["unknown", "led", "built", "contributed"] as const).map((c) => (
                    <option key={c} value={c}>{t(c)}</option>
                  ))}
                </select>
              </Field>
              <Field label={t("State, e.g. in production")}>
                <input value={draft.state} onChange={(e) => setDraft({ ...draft, state: e.target.value })} />
              </Field>
            </div>
          )}
          <div className="flex gap-2">
            <Button
              disabled={busy || !draft.text.trim()}
              onClick={() => {
                const { text, label, position: at, contribution, state } = draft;
                void change(() => api.editFact(fact.id, { text, label, position: at, contribution, state }));
              }}
            >
              {t("Save as proposed")}
            </Button>
            <Button variant="ghost" onClick={() => setDraft(undefined)}>{t("Cancel")}</Button>
          </div>
        </div>
      ) : (
        <>
          <p>{fact.label && <b>{fact.label}: </b>}{fact.text}</p>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted">
            {fact.kind === "bullet" && <Badge>{t("role: {role}", { role: t(fact.contribution) })}</Badge>}
            {fact.state && <Badge>{fact.state}</Badge>}
            {position && <span>{position.organization}</span>}
          </div>
          {fact.evidence && (
            <blockquote className="mt-3 border-l-2 border-line pl-3 font-serif text-sm text-muted">
              “{fact.evidence}” <cite className="text-xs">{fact.source}</cite>
            </blockquote>
          )}
          {fact.questions.length > 0 && fact.status === "proposed" && (
            <ul aria-label={t("Questions")} className="mt-3 list-disc pl-5 text-sm text-warn">
              {fact.questions.map((q) => <li key={q}>{server(q)}</li>)}
            </ul>
          )}
          <div className="mt-4 flex gap-2">
            {fact.status !== "confirmed" && (
              <Button disabled={busy} onClick={() => change(() => api.setStatus(fact.id, "confirmed"))}>
                <Check className="size-4" aria-hidden /> {t("It is true")}
              </Button>
            )}
            <Button variant="ghost" onClick={() => setDraft(fact)}>
              <Pencil className="size-4" aria-hidden /> {t("Edit")}
            </Button>
            {fact.status !== "rejected" && (
              <Button variant="ghost" disabled={busy} onClick={() => change(() => api.setStatus(fact.id, "rejected"))}>
                <X className="size-4" aria-hidden /> {t("Reject")}
              </Button>
            )}
          </div>
        </>
      )}
      {error && <p role="alert" className="mt-2 text-sm text-bad">{server(error)}</p>}
    </li>
  );
}

export function FactsPage() {
  const { t } = useI18n();
  const facts = useResource(api.facts);
  const profile = useResource(api.profile);
  const [tab, setTab] = useState<FactStatus>("proposed");
  const shown = facts.data?.filter((f) => f.status === tab) ?? [];
  const positions = profile.data ? [...profile.data.experience, ...profile.data.education] : [];

  return (
    <Page
      title={t("Facts")}
      subtitle={t("Everything a CV may say about you. Only facts you confirm can be used.")}
      error={facts.error ?? profile.error}
    >
      <div role="tablist" className="flex gap-2">
        {TABS.map((status) => (
          <Button
            key={status}
            role="tab"
            aria-selected={tab === status}
            variant={tab === status ? "primary" : "ghost"}
            className="first-letter:uppercase"
            onClick={() => setTab(status)}
          >
            {t(status)} ({facts.data?.filter((f) => f.status === status).length ?? 0})
          </Button>
        ))}
      </div>
      {facts.data && shown.length === 0 && (
        <Card><p className="text-sm text-muted">{t("Nothing here. Add documents and choose “Find facts”.")}</p></Card>
      )}
      <ul className="space-y-4">
        {shown.map((fact) => <FactCard key={fact.id} fact={fact} positions={positions} onDone={facts.refresh} />)}
      </ul>
    </Page>
  );
}
