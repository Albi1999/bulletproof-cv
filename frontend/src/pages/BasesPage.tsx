import { useState } from "react";

import { Preview, SelectionEditor } from "../components/SelectionEditor";
import { Button, Card, Field, Page } from "../components/ui";
import { api, type Variant } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { useAction, useResource } from "../lib/hooks";
import { slug } from "../lib/text";

export function BasesPage() {
  const { t } = useI18n();
  const { data, error: loadError, refresh } = useResource(() =>
    Promise.all([api.variants(), api.facts(), api.profile()]),
  );
  const [name, setName] = useState("");
  const [draft, setDraft] = useState<Variant>();
  const [version, setVersion] = useState(0);
  const { busy, error, run } = useAction();
  const [variants, facts, profile] = data ?? [];
  const current = draft ?? variants?.[0];

  return (
    <Page
      title={t("Base CVs")}
      subtitle={t("Your honest profile from one angle. Applications start from a base and may add only a few facts.")}
      error={error ?? loadError}
    >
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          void run(async () => {
            const created = await api.createVariant(slug(name || "general"));
            setName("");
            await refresh();
            setDraft(created);
          });
        }}
      >
        <Field label={t("Name of a new base CV")}>
          <input value={name} placeholder="general" onChange={(e) => setName(e.target.value)} />
        </Field>
        <Button type="submit" disabled={busy}>{t("Create from confirmed facts")}</Button>
      </form>
      {variants && variants.length > 1 && (
        <Field label={t("Base CV")}>
          <select
            className="max-w-xs"
            value={current?.name}
            onChange={(e) => setDraft(variants.find((v) => v.name === e.target.value))}
          >
            {variants.map((v) => <option key={v.name}>{v.name}</option>)}
          </select>
        </Field>
      )}
      {current && facts && profile && (
        <div className="grid gap-6 xl:grid-cols-2">
          <Card title={current.name}>
            <SelectionEditor value={current} onChange={setDraft} facts={facts} profile={profile} />
            <Button
              className="mt-5"
              disabled={busy}
              onClick={() =>
                run(async () => {
                  setDraft(await api.saveVariant(current));
                  await refresh();
                  setVersion((v) => v + 1);
                })
              }
            >
              {t("Save base CV")}
            </Button>
          </Card>
          <Preview path={`/variants/${current.name}`} version={version} />
        </div>
      )}
    </Page>
  );
}
