import { ArrowUp } from "lucide-react";

import { api, type Fact, type Profile, type Variant } from "../lib/api";
import { useResource } from "../lib/hooks";
import { Field } from "./ui";

/** Choose and order confirmed facts. The text of a fact cannot be changed here. */
export function SelectionEditor<T extends Variant>({
  value,
  onChange,
  facts,
  profile,
}: {
  value: T;
  onChange: (value: T) => void;
  facts: Fact[];
  profile: Profile;
}) {
  const confirmed = facts.filter((f) => f.status === "confirmed");
  const groups = [
    ...[...profile.experience, ...profile.education].map((p) => ({
      key: p.id,
      title: `${p.title}, ${p.organization}`,
      options: confirmed.filter((f) => f.kind === "bullet" && f.position === p.id),
      chosen: value.bullets[p.id] ?? [],
      update: (ids: string[]) => onChange({ ...value, bullets: { ...value.bullets, [p.id]: ids } }),
    })),
    {
      key: "skills",
      title: "Skills",
      options: confirmed.filter((f) => f.kind === "skill"),
      chosen: value.skills,
      update: (ids: string[]) => onChange({ ...value, skills: ids }),
    },
  ].filter((g) => g.options.length > 0);

  return (
    <div className="space-y-5">
      <Field label="Summary (checked against your facts)">
        <textarea
          rows={3}
          value={value.summary}
          onChange={(e) => onChange({ ...value, summary: e.target.value })}
        />
      </Field>
      {groups.map(({ key, title, options, chosen, update }) => {
        const order = (id: string) => (chosen.includes(id) ? chosen.indexOf(id) : chosen.length);
        return (
          <fieldset key={key}>
            <legend className="mb-2 text-sm font-medium">{title}</legend>
            <ul className="space-y-1">
              {[...options]
                .sort((a, b) => order(a.id) - order(b.id))
                .map((fact) => {
                  const index = chosen.indexOf(fact.id);
                  return (
                    <li key={fact.id} className="flex items-start gap-2 text-sm">
                      <label className="flex flex-1 items-start gap-2">
                        <input
                          type="checkbox"
                          className="mt-1 accent-accent"
                          checked={index >= 0}
                          onChange={() =>
                            update(index >= 0 ? chosen.filter((i) => i !== fact.id) : [...chosen, fact.id])
                          }
                        />
                        <span className={index < 0 ? "text-muted" : undefined}>
                          {fact.label && <b>{fact.label}: </b>}
                          {fact.text}
                        </span>
                      </label>
                      {index > 0 && (
                        <button
                          type="button"
                          aria-label={`Move up: ${fact.text}`}
                          className="rounded p-1 text-muted hover:text-ink"
                          onClick={() => {
                            const next = [...chosen];
                            next.splice(index - 1, 0, ...next.splice(index, 1));
                            update(next);
                          }}
                        >
                          <ArrowUp className="size-4" aria-hidden />
                        </button>
                      )}
                    </li>
                  );
                })}
            </ul>
          </fieldset>
        );
      })}
    </div>
  );
}

/** The pages as images, so the preview does not depend on the browser's PDF viewer. */
export function Preview({ path, version }: { path: string; version: number }) {
  const { data, error } = useResource(() => api.preview(path), `${path}#${version}`);
  return (
    <div className="space-y-4">
      {error && <p role="alert" className="text-sm text-red-900">{error}</p>}
      {data?.map((page, i) => (
        <img key={i} src={page} alt={`Page ${i + 1}`} className="w-full rounded-lg border border-line shadow-sm" />
      ))}
      <a className="text-sm text-accent underline" href={`/api${path}/pdf?v=${version}`} target="_blank" rel="noreferrer">
        Open the PDF
      </a>
    </div>
  );
}
