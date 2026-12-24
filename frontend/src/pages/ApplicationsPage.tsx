import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { CvLanguage, Preview, SelectionEditor } from "../components/SelectionEditor";
import { Badge, Button, Card, Field, Issues, Page } from "../components/ui";
import { api, type Application, type ApplicationView, type Keywords } from "../lib/api";
import { useI18n, type Key } from "../lib/i18n";
import { useAction, useResource } from "../lib/hooks";
import type { Language } from "../lib/preferences";
import { slug } from "../lib/text";

export function ApplicationsPage() {
  const { t } = useI18n();
  const list = useResource(api.applications);
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [ad, setAd] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const { busy, error, run } = useAction();

  return (
    <Page
      title={t("Applications")}
      subtitle={t("Paste a job ad. The model picks among your confirmed facts, and tells you what you are missing.")}
      error={error ?? list.error}
    >
      <Card title={t("New application")}>
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            void run(async () => {
              const { application } = await api.tailor(slug(name), ad, language);
              navigate(`/applications/${application.name}`);
            });
          }}
        >
          <Field label={t("Company and role")}>
            <input required value={name} placeholder="Acme backend" onChange={(e) => setName(e.target.value)} />
          </Field>
          <CvLanguage value={language} onChange={setLanguage} />
          <Field label={t("Job ad")}>
            <textarea required rows={8} value={ad} onChange={(e) => setAd(e.target.value)} />
          </Field>
          <Button type="submit" disabled={busy}>{busy ? t("Selecting facts...") : t("Tailor my CV")}</Button>
        </form>
      </Card>
      {!!list.data?.length && (
        <Card title={t("Your applications")}>
          <ul aria-label={t("Applications")} className="divide-y divide-line">
            {list.data.map((a) => (
              <li key={a.name} className="flex items-center gap-3 py-2 text-sm">
                <Link className="flex-1 text-accent underline" to={`/applications/${a.name}`}>{a.name}</Link>
                <Badge tone={a.status === "approved" ? "green" : "amber"}>{t(a.status)}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </Page>
  );
}

function KeywordCard({ keywords }: { keywords: Keywords }) {
  const { t } = useI18n();
  const rows: [Key, string[]][] = [
    ["In your CV", keywords.present],
    ["In confirmed facts, not in this CV", keywords.addable],
    ["Only in facts you have not confirmed", keywords.pending],
    ["Not in your archive: real gaps", keywords.gaps],
  ];
  return (
    <Card title={t("Keyword coverage: {n}%", { n: keywords.coverage })}>
      <dl className="space-y-2 text-sm">
        {rows.filter(([, terms]) => terms.length).map(([label, terms]) => (
          <div key={label}>
            <dt className="text-muted">{t(label)}</dt>
            <dd>{terms.join(", ")}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}

export function ApplicationPage() {
  const { t } = useI18n();
  const { name = "" } = useParams();
  const { data, error: loadError, setData } = useResource(
    () => Promise.all([api.application(name), api.facts(), api.profile(), api.templates()]),
    name,
  );
  const [draft, setDraft] = useState<Application>();
  const [version, setVersion] = useState(0);
  const { busy, error, run } = useAction();

  if (!data) return <Page title={name} subtitle={t("Checking...")} error={loadError}>{null}</Page>;
  const [view, facts, profile, templates] = data;
  const { application, report } = view;
  const current = draft ?? application;
  const show = (next: ApplicationView) => {
    setData([next, facts, profile, templates]);
    setDraft(undefined);
    setVersion((v) => v + 1);
  };
  const blocked = report.issues.some((i) => i.level === "error");
  const pdf = `/api/applications/${name}/pdf?v=${version}`;

  return (
    <Page
      title={name}
      subtitle={`${t("Based on {base}.", { base: application.base })} ${application.rationale}`}
      error={error}
      actions={
        report.final && !draft ? (
          <a className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-on-accent" href={pdf} download={`${name}.pdf`}>
            {t("Download final PDF")}
          </a>
        ) : draft ? (
          <Button disabled={busy} onClick={() => run(async () => show(await api.saveApplication(draft)))}>
            {t("Save changes")}
          </Button>
        ) : (
          <Button disabled={busy || blocked} onClick={() => run(async () => show(await api.approve(name)))}>
            {t("I checked it: approve")}
          </Button>
        )
      }
    >
      <div className="grid gap-6 xl:grid-cols-2">
        <div className="space-y-6">
          <Card title={t("Checks")}>
            <p className="mb-3 flex items-center gap-2 text-sm">
              <Badge tone={report.final ? "green" : "amber"}>{t(report.final ? "final" : "draft")}</Badge>
              {t("Pages: {n}", { n: report.pages })}
            </p>
            <Issues issues={report.issues} />
          </Card>
          {application.gaps.length > 0 && (
            <Card title={t("What you are missing")}>
              <ul aria-label={t("Gaps")} className="list-disc pl-5 text-sm">
                {application.gaps.map((gap) => <li key={gap}>{gap}</li>)}
              </ul>
            </Card>
          )}
          {report.keywords && <KeywordCard keywords={report.keywords} />}
          <Card title={t("Content")}>
            <SelectionEditor value={current} onChange={setDraft} facts={facts} profile={profile} templates={templates} />
          </Card>
        </div>
        <Preview path={`/applications/${name}`} version={version} />
      </div>
    </Page>
  );
}
