import { ArrowUp } from "lucide-react";

import { api, type Fact, type Profile, type Template, type Variant } from "../lib/api";
import { useResource } from "../lib/hooks";
import { useI18n } from "../lib/i18n";
import type { Language } from "../lib/preferences";
import { Badge, Field } from "./ui";

export function CvLanguage({ value, onChange }: { value: Language; onChange: (value: Language) => void }) {
  const { t } = useI18n();
  return (
    <Field label={t("Language of the CV")}>
      <select value={value} onChange={(e) => onChange(e.target.value as Language)}>
        <option value="en">English</option>
        <option value="it">Italiano</option>
      </select>
    </Field>
  );
}

/** The fact in the language of the CV, or in English when it has no confirmed translation. */
function wording(fact: Fact, language: Language) {
  const translation = fact.translations[language];
  return translation?.status === "confirmed" ? translation : fact;
}

/** Choose and order confirmed facts. The text of a fact cannot be changed here. */
export function SelectionEditor<T extends Variant>({
  value,
  onChange,
  facts,
  profile,
  templates,
}: {
  value: T;
  onChange: (value: T) => void;
  facts: Fact[];
  profile: Profile;
  templates: Template[];
}) {
  const { t } = useI18n();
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
      title: t("Skills"),
      options: confirmed.filter((f) => f.kind === "skill"),
      chosen: value.skills,
      update: (ids: string[]) => onChange({ ...value, skills: ids }),
    },
  ].filter((g) => g.options.length > 0);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-4">
        <CvLanguage value={value.language} onChange={(language) => onChange({ ...value, language })} />
        <Field label={t("Template")}>
          <select value={value.template} onChange={(e) => onChange({ ...value, template: e.target.value })}>
            {templates.map((item) => <option key={item.name} value={item.name}>{item.title}</option>)}
          </select>
        </Field>
        <div className="flex flex-col justify-end gap-1 text-sm">
          {profile.photo && (
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="accent-accent"
                checked={value.show_photo}
                onChange={(e) => onChange({ ...value, show_photo: e.target.checked })}
              />
              {t("Show my photo")}
            </label>
          )}
          {profile.certifications.some((c) => c.badge) && (
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="accent-accent"
                checked={value.show_badges}
                onChange={(e) => onChange({ ...value, show_badges: e.target.checked })}
              />
              {t("Show certification badges")}
            </label>
          )}
        </div>
      </div>
      <Field label={t("Summary (checked against your facts)")}>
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
                          {fact.label && <b>{wording(fact, value.language).label}: </b>}
                          {wording(fact, value.language).text}{" "}
                          {value.language !== "en" && wording(fact, value.language) === fact && (
                            <Badge tone="amber">{t("not translated")}</Badge>
                          )}
                        </span>
                      </label>
                      {index > 0 && (
                        <button
                          type="button"
                          aria-label={t("Move up: {text}", { text: fact.text })}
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
  const { t, server } = useI18n();
  const { data, error } = useResource(() => api.preview(path), `${path}#${version}`);
  return (
    <div className="space-y-4">
      {error && <p role="alert" className="text-sm text-bad">{server(error)}</p>}
      {data?.map((page, i) => (
        <img key={i} src={page} alt={t("Page {n}", { n: i + 1 })} className="w-full rounded-lg border border-line shadow-sm" />
      ))}
      <a className="text-sm text-accent underline" href={`/api${path}/pdf?v=${version}`} target="_blank" rel="noreferrer">
        {t("Open the PDF")}
      </a>
    </div>
  );
}
