import { useState } from "react";

import { Button, Card, Field, Page } from "../components/ui";
import { api, type Settings } from "../lib/api";
import { useAction, useResource } from "../lib/hooks";

const PRESETS: Record<string, string> = {
  OpenAI: "https://api.openai.com/v1",
  Gemini: "https://generativelanguage.googleapis.com/v1beta/openai",
  Anthropic: "https://api.anthropic.com/v1",
  "Ollama (local)": "http://localhost:11434/v1",
};

export function SettingsPage() {
  const { data, error: loadError, setData } = useResource(() => Promise.all([api.settings(), api.status()]));
  const [saved, setSaved] = useState(false);
  const { busy, error, run } = useAction();
  const [settings, status] = data ?? [];
  const update = (change: Partial<Settings>) => {
    setSaved(false);
    if (data) setData([{ ...data[0], ...change }, data[1]]);
  };

  return (
    <Page title="Settings" subtitle="Choose who reads your documents and job ads." error={error ?? loadError}>
      {settings && status && (
        <>
          <Card title="Model">
            <div className="max-w-xl space-y-4">
              <Field label="Provider">
                <select value={settings.provider} onChange={(e) => update({ provider: e.target.value as Settings["provider"] })}>
                  <option value="none">None: I use an assistant in my terminal</option>
                  <option value="api">API key or local model</option>
                  <option value="command">Command from config.yaml</option>
                  <option value="demo">Offline demo</option>
                </select>
              </Field>
              {settings.provider === "api" && (
                <>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(PRESETS).map(([label, base_url]) => (
                      <Button key={label} variant="ghost" onClick={() => update({ base_url })}>{label}</Button>
                    ))}
                  </div>
                  <Field label="Base URL">
                    <input value={settings.base_url} onChange={(e) => update({ base_url: e.target.value })} />
                  </Field>
                  <Field label="Model name">
                    <input value={settings.model} onChange={(e) => update({ model: e.target.value })} />
                  </Field>
                  <p className="text-sm text-muted">
                    Set the key in the environment variable <code>BULLETPROOF_API_KEY</code> before starting the
                    app. It is never saved or shown here. Your documents and job ads are sent to this provider.
                  </p>
                </>
              )}
              <div className="flex items-center gap-3">
                <Button disabled={busy} onClick={() => run(async () => { await api.saveSettings(settings); setSaved(true); })}>
                  Save settings
                </Button>
                {saved && <span role="status" className="text-sm text-green-900">Saved</span>}
              </div>
            </div>
          </Card>
          <Card title="Workspace">
            <p className="text-sm"><code>{status.workspace}</code></p>
            <p className="mt-2 text-sm text-muted">
              Plain YAML files you can edit, back up and version. Version {status.version}.
            </p>
          </Card>
        </>
      )}
    </Page>
  );
}
