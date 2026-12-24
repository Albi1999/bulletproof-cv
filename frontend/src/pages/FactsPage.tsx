import { Check, Pencil, X } from "lucide-react";
import { useState } from "react";

import { Badge, Button, Card, Field, Page } from "../components/ui";
import { api, type Contribution, type Fact, type FactStatus, type Position } from "../lib/api";
import { useAction, useResource } from "../lib/hooks";

const TABS: FactStatus[] = ["proposed", "confirmed", "rejected"];
const TONE = { proposed: "amber", confirmed: "green", rejected: "red" } as const;

function FactCard({ fact, positions, onDone }: { fact: Fact; positions: Position[]; onDone: () => Promise<void> }) {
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
          <Field label="Text">
            <textarea rows={3} value={draft.text} onChange={(e) => setDraft({ ...draft, text: e.target.value })} />
          </Field>
          {draft.kind === "skill" ? (
            <Field label="Group">
              <input value={draft.label} onChange={(e) => setDraft({ ...draft, label: e.target.value })} />
            </Field>
          ) : (
            <div className="flex flex-wrap gap-3">
              <Field label="Job or degree">
                <select
                  value={draft.position ?? ""}
                  onChange={(e) => setDraft({ ...draft, position: e.target.value || null })}
                >
                  <option value="">None</option>
                  {positions.map((p) => <option key={p.id} value={p.id}>{p.title}, {p.organization}</option>)}
                </select>
              </Field>
              <Field label="Your role">
                <select
                  value={draft.contribution}
                  onChange={(e) => setDraft({ ...draft, contribution: e.target.value as Contribution })}
                >
                  {["unknown", "led", "built", "contributed"].map((c) => <option key={c}>{c}</option>)}
                </select>
              </Field>
              <Field label="State, e.g. in production">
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
              Save as proposed
            </Button>
            <Button variant="ghost" onClick={() => setDraft(undefined)}>Cancel</Button>
          </div>
        </div>
      ) : (
        <>
          <p>{fact.label && <b>{fact.label}: </b>}{fact.text}</p>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted">
            <Badge tone={TONE[fact.status]}>{fact.status}</Badge>
            {fact.kind === "bullet" && <Badge>role: {fact.contribution}</Badge>}
            {fact.state && <Badge>{fact.state}</Badge>}
            {position && <span>{position.organization}</span>}
          </div>
          {fact.evidence && (
            <blockquote className="mt-3 border-l-2 border-line pl-3 font-serif text-sm text-muted">
              “{fact.evidence}” <cite className="text-xs">{fact.source}</cite>
            </blockquote>
          )}
          {fact.questions.length > 0 && fact.status === "proposed" && (
            <ul aria-label="Questions" className="mt-3 list-disc pl-5 text-sm text-amber-900">
              {fact.questions.map((q) => <li key={q}>{q}</li>)}
            </ul>
          )}
          <div className="mt-4 flex gap-2">
            {fact.status !== "confirmed" && (
              <Button disabled={busy} onClick={() => change(() => api.setStatus(fact.id, "confirmed"))}>
                <Check className="size-4" aria-hidden /> It is true
              </Button>
            )}
            <Button variant="ghost" onClick={() => setDraft(fact)}>
              <Pencil className="size-4" aria-hidden /> Edit
            </Button>
            {fact.status !== "rejected" && (
              <Button variant="ghost" disabled={busy} onClick={() => change(() => api.setStatus(fact.id, "rejected"))}>
                <X className="size-4" aria-hidden /> Reject
              </Button>
            )}
          </div>
        </>
      )}
      {error && <p role="alert" className="mt-2 text-sm text-red-900">{error}</p>}
    </li>
  );
}

export function FactsPage() {
  const facts = useResource(api.facts);
  const profile = useResource(api.profile);
  const [tab, setTab] = useState<FactStatus>("proposed");
  const shown = facts.data?.filter((f) => f.status === tab) ?? [];
  const positions = profile.data ? [...profile.data.experience, ...profile.data.education] : [];

  return (
    <Page
      title="Facts"
      subtitle="Everything a CV may say about you. Only facts you confirm can be used."
      error={facts.error ?? profile.error}
    >
      <div role="tablist" className="flex gap-2">
        {TABS.map((status) => (
          <Button
            key={status}
            role="tab"
            aria-selected={tab === status}
            variant={tab === status ? "primary" : "ghost"}
            className="capitalize"
            onClick={() => setTab(status)}
          >
            {status} ({facts.data?.filter((f) => f.status === status).length ?? 0})
          </Button>
        ))}
      </div>
      {facts.data && shown.length === 0 && (
        <Card><p className="text-sm text-muted">Nothing here. Add documents and choose “Find facts”.</p></Card>
      )}
      <ul className="space-y-4">
        {shown.map((fact) => <FactCard key={fact.id} fact={fact} positions={positions} onDone={facts.refresh} />)}
      </ul>
    </Page>
  );
}
