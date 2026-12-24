import { Upload } from "lucide-react";
import { useRef, useState } from "react";

import { Badge, Button, Card, Field, Page } from "../components/ui";
import { api, type Template } from "../lib/api";
import { useAction, useResource } from "../lib/hooks";
import { useI18n } from "../lib/i18n";

function Sample({ template }: { template: Template }) {
  const { t, server } = useI18n();
  const { data, error } = useResource(() => api.preview(`/templates/${template.name}`), template.name);
  return (
    <li aria-label={template.title} className="rounded-lg border border-line bg-card p-4">
      <div className="aspect-3/4 overflow-hidden rounded border border-line bg-white">
        {data && <img src={data[0]} alt={t("Sample of {name}", { name: template.title })} className="w-full" />}
        {error && <p role="alert" className="p-3 text-sm text-bad">{server(error)}</p>}
      </div>
      <h2 className="mt-3 font-serif text-lg font-semibold">{template.title}</h2>
      <p className="mt-1 flex items-center gap-2 text-sm">
        <Badge tone={template.included ? "slate" : "green"}>{template.included ? t("included") : t("added by you")}</Badge>
        {template.license && <span className="text-muted">{template.license}</span>}
        {template.source.startsWith("https://") && (
          <a className="text-accent underline" href={template.source} target="_blank" rel="noreferrer">{t("Source")}</a>
        )}
      </p>
    </li>
  );
}

export function TemplatesPage() {
  const { t } = useI18n();
  const templates = useResource(api.templates);
  const [name, setName] = useState("");
  const [added, setAdded] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const { busy, error, run } = useAction();
  const add = (action: () => Promise<Template>) =>
    run(async () => {
      setAdded("");
      setAdded((await action()).title);
      setName("");
      await templates.refresh();
    });

  return (
    <Page
      title={t("Templates")}
      subtitle={t("The look of your PDF. Choose one in each base CV or application.")}
      error={error ?? templates.error}
    >
      <ul aria-label={t("Templates")} className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        {templates.data?.map((template) => <Sample key={template.name} template={template} />)}
      </ul>
      <Card title={t("Add a template")}>
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            void add(() => api.addPublicTemplate(name));
          }}
        >
          <Field label={t("Public template: name or link from Typst Universe")}>
            <input required className="w-80 max-w-full" value={name} placeholder="vantage-cv" onChange={(e) => setName(e.target.value)} />
          </Field>
          <Button type="submit" disabled={busy}>{busy ? t("Working...") : t("Add")}</Button>
          <a
            className="py-2 text-sm text-accent underline"
            href="https://typst.app/universe/search/?category=cv"
            target="_blank"
            rel="noreferrer"
          >
            {t("Browse public templates")}
          </a>
        </form>
        <p className="mt-3 text-sm text-muted">
          {t(
            "Your model connects the template to your data. It is added only if a sample CV comes out complete and with no extra text.",
          )}
        </p>
        <input
          ref={input}
          type="file"
          accept=".typ"
          hidden
          aria-label={t("Upload a .typ file")}
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void add(() => api.uploadTemplate(file));
            e.target.value = "";
          }}
        />
        <Button className="mt-4" variant="ghost" disabled={busy} onClick={() => input.current?.click()}>
          <Upload className="size-4" aria-hidden /> {t("Upload a .typ file")}
        </Button>
        {added && !error && <p role="status" className="mt-3 text-sm text-ok">{t("Added: {name}", { name: added })}</p>}
      </Card>
    </Page>
  );
}
