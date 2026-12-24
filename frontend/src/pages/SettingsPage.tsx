import { useState } from "react";

import { Button, Card, Field, Page } from "../components/ui";
import { api, type Settings, type Status } from "../lib/api";
import { useAction, useResource } from "../lib/hooks";
import { useI18n } from "../lib/i18n";
import { setPreferences, usePreferences, type Language, type Theme } from "../lib/preferences";

// LiteLLM id, the name people know, and the address when the model runs on this computer.
const COMMON: [string, string, string?][] = [
  ["openai", "OpenAI"],
  ["anthropic", "Anthropic"],
  ["gemini", "Google Gemini"],
  ["mistral", "Mistral"],
  ["openrouter", "OpenRouter"],
  ["azure", "Azure"],
  ["bedrock", "AWS Bedrock"],
  ["ollama_chat", "Ollama", "http://localhost:11434"],
];

/** Must match `key_owner` in the backend. */
export function keyOwner(vendor: string, baseUrl: string) {
  const host = URL.canParse(baseUrl) ? new URL(baseUrl).hostname : "";
  return host ? `${vendor}@${host}` : vendor;
}

function Appearance() {
  const { t } = useI18n();
  const { language, theme } = usePreferences();
  return (
    <Card title={t("Appearance")}>
      <div className="flex flex-wrap gap-4">
        <Field label={t("Language")}>
          <select value={language} onChange={(e) => setPreferences({ language: e.target.value as Language })}>
            <option value="en">English</option>
            <option value="it">Italiano</option>
          </select>
        </Field>
        <Field label={t("Theme")}>
          <select value={theme} onChange={(e) => setPreferences({ theme: e.target.value as Theme })}>
            <option value="system">{t("Same as the system")}</option>
            <option value="light">{t("Light")}</option>
            <option value="dark">{t("Dark")}</option>
          </select>
        </Field>
      </div>
      <p className="mt-3 text-sm text-muted">
        {t("This changes the interface. The language of each CV is a separate choice.")}
      </p>
    </Card>
  );
}

function ModelForm({ initial }: { initial: Settings }) {
  const { t, server } = useI18n();
  const [saved, setSaved] = useState(initial);
  const [provider, setProvider] = useState(initial.provider);
  const [baseUrl, setBaseUrl] = useState(initial.base_url);
  const slash = initial.model.indexOf("/");
  const [vendor, setVendor] = useState(slash < 0 ? "openai" : initial.model.slice(0, slash));
  const [model, setModel] = useState(initial.model.slice(slash + 1));
  const [key, setKey] = useState("");
  const [message, setMessage] = useState("");
  const { busy, error, run } = useAction();
  const catalog = useResource(() => (provider === "api" ? api.models() : Promise.resolve({})), provider);
  const hasKey = saved.saved_keys.includes(keyOwner(vendor, baseUrl));

  const save = async (api_key?: string) => {
    setMessage("");
    const id = provider === "api" ? `${vendor.trim()}/${model.trim()}` : saved.model;
    setSaved(await api.saveSettings({ provider, base_url: baseUrl.trim(), model: id, api_key }));
    setKey("");
    setMessage(t("Saved"));
  };

  return (
    <Card title={t("Model")}>
      <form
        className="max-w-xl space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          void run(() => save(key || undefined));
        }}
      >
        <Field label={t("How to run the model")}>
          <select value={provider} onChange={(e) => setProvider(e.target.value as Settings["provider"])}>
            <option value="none">{t("None: I use an assistant in my terminal")}</option>
            <option value="api">{t("API key or local model")}</option>
            <option value="command">{t("Command from config.yaml")}</option>
            <option value="demo">{t("Offline demo")}</option>
          </select>
        </Field>
        {provider === "api" && (
          <>
            <div className="flex flex-wrap gap-2">
              {COMMON.map(([id, label, url = ""]) => (
                <Button
                  key={id}
                  variant={vendor === id ? "primary" : "ghost"}
                  aria-pressed={vendor === id}
                  onClick={() => {
                    setVendor(id);
                    setBaseUrl(url);
                    if (id !== vendor) setModel("");
                  }}
                >
                  {label}
                </Button>
              ))}
            </div>
            <Field label={t("Provider")}>
              <input required list="providers" value={vendor} onChange={(e) => setVendor(e.target.value)} />
            </Field>
            <datalist id="providers">
              {Object.keys(catalog.data ?? {}).map((id) => <option key={id} value={id} />)}
            </datalist>
            <Field label={t("Model name")}>
              <input required list="models" value={model} onChange={(e) => setModel(e.target.value)} />
            </Field>
            <datalist id="models">
              {(catalog.data as Record<string, string[]> | undefined)?.[vendor]?.map((id) => <option key={id} value={id} />)}
            </datalist>
            <p className="text-sm text-muted">
              {t("Lists are suggestions: any provider and model that LiteLLM supports works.")}
            </p>
            <Field label={t("Base URL (only for local models and custom servers)")}>
              <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} />
            </Field>
            <Field label={t("API key")}>
              <input
                type="password"
                autoComplete="off"
                value={key}
                placeholder={hasKey ? t("Saved. Type a new key to replace it") : t("Not needed for local models")}
                onChange={(e) => setKey(e.target.value)}
              />
            </Field>
            {hasKey && (
              <Button variant="ghost" disabled={busy} onClick={() => run(() => save(""))}>
                {t("Remove the saved key")}
              </Button>
            )}
            <p className="text-sm text-muted">
              {t(
                "Keys are saved on this computer, outside the workspace, and never shown again. Environment variables work too. Your documents and job ads are sent to this provider.",
              )}
            </p>
          </>
        )}
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" disabled={busy}>{t("Save settings")}</Button>
          {provider !== "none" && (
            <Button
              variant="ghost"
              disabled={busy}
              onClick={() =>
                run(async () => {
                  await save(key || undefined);
                  setMessage(t("The model answered: {answer}", await api.testModel()));
                })
              }
            >
              {busy ? t("Working...") : t("Save and test")}
            </Button>
          )}
          {!busy && !error && message && <span role="status" className="text-sm text-ok">{message}</span>}
        </div>
        {error && <p role="alert" className="text-sm text-bad">{server(error)}</p>}
      </form>
    </Card>
  );
}

function WorkspaceCard({ status }: { status: Status }) {
  const { t } = useI18n();
  return (
    <Card title={t("Workspace")}>
      <p className="text-sm"><code>{status.workspace}</code></p>
      <p className="mt-2 text-sm text-muted">
        {t("Plain YAML files you can edit, back up and version. Version {version}.", { version: status.version })}
      </p>
    </Card>
  );
}

export function SettingsPage() {
  const { t } = useI18n();
  const { data, error } = useResource(() => Promise.all([api.settings(), api.status()]));
  return (
    <Page
      title={t("Settings")}
      subtitle={t("Appearance, language and the model that reads your documents.")}
      error={error}
    >
      <Appearance />
      {data && <ModelForm initial={data[0]} />}
      {data && <WorkspaceCard status={data[1]} />}
    </Page>
  );
}
