import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { Button, Card, Field, Page } from "../components/ui";
import { api, type Position, type Profile } from "../lib/api";
import { useAction, useResource } from "../lib/hooks";
import { lines, parseContact, slug } from "../lib/text";

const EMPTY: Position = { id: "", title: "", organization: "", location: "", start: "", end: "" };
const COLUMNS: [keyof Position, string][] = [
  ["title", "Title"],
  ["organization", "Organization"],
  ["location", "Location"],
  ["start", "Start"],
  ["end", "End"],
];

function Positions({ title, items, onChange }: { title: string; items: Position[]; onChange: (p: Position[]) => void }) {
  return (
    <Card title={title}>
      <div className="space-y-4">
        {items.map((item, i) => (
          <div key={i} role="group" aria-label={`${title} ${i + 1}`} className="flex flex-wrap items-end gap-3">
            {COLUMNS.map(([key, label]) => (
              <Field key={key} label={label}>
                <input
                  value={item[key]}
                  onChange={(e) => onChange(items.map((p, j) => (j === i ? { ...p, [key]: e.target.value } : p)))}
                />
              </Field>
            ))}
            <Button variant="ghost" aria-label="Remove" onClick={() => onChange(items.filter((_, j) => j !== i))}>
              <Trash2 className="size-4" aria-hidden />
            </Button>
          </div>
        ))}
        <Button variant="ghost" onClick={() => onChange([...items, EMPTY])}>
          <Plus className="size-4" aria-hidden /> Add
        </Button>
      </div>
    </Card>
  );
}

/** New positions get a readable id; existing ids never change because facts refer to them. */
export function withIds(profile: Profile): Profile {
  const taken = new Set([...profile.experience, ...profile.education].map((p) => p.id).filter(Boolean));
  const assign = (p: Position) => {
    if (p.id) return p;
    const stem = slug(p.organization || p.title);
    let id = stem;
    for (let n = 2; taken.has(id); n++) id = `${stem}-${n}`;
    taken.add(id);
    return { ...p, id };
  };
  return { ...profile, experience: profile.experience.map(assign), education: profile.education.map(assign) };
}

function Form({ initial }: { initial: Profile }) {
  const [profile, setProfile] = useState(initial);
  const [contacts, setContacts] = useState(initial.contacts.map((c) => c.label).join("\n"));
  const [languages, setLanguages] = useState(initial.languages.join("\n"));
  const [certifications, setCertifications] = useState(
    initial.certifications.map((c) => [c.name, c.issuer, c.date].join(" | ")).join("\n"),
  );
  const [saved, setSaved] = useState(false);
  const { busy, error, run } = useAction();

  const save = () =>
    run(async () => {
      setSaved(false);
      const known = new Map(profile.contacts.map((c) => [c.label, c]));
      const next = await api.saveProfile(
        withIds({
          ...profile,
          contacts: lines(contacts).map((label) => known.get(label) ?? parseContact(label)),
          languages: lines(languages),
          certifications: lines(certifications).map((line) => {
            const [name = "", issuer = "", date = ""] = line.split("|").map((s) => s.trim());
            return { name, issuer, date };
          }),
        }),
      );
      setProfile(next);
      setSaved(true);
    });

  return (
    <Page
      title="Profile"
      subtitle="Fixed facts: titles, dates and employers are the same in every CV you make."
      error={error}
      actions={
        <>
          {saved && <span role="status" className="text-sm text-green-900">Saved</span>}
          <Button onClick={save} disabled={busy}>Save profile</Button>
        </>
      }
    >
      <Card title="About you">
        <div className="grid gap-4 md:grid-cols-2">
          <Field label="Name">
            <input value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
          </Field>
          <Field label="Languages, one per line">
            <textarea rows={3} value={languages} onChange={(e) => setLanguages(e.target.value)} />
          </Field>
          <Field label="Contacts, one per line">
            <textarea rows={3} value={contacts} onChange={(e) => setContacts(e.target.value)} />
          </Field>
          <Field label="Certifications, one per line: name | issuer | date">
            <textarea rows={3} value={certifications} onChange={(e) => setCertifications(e.target.value)} />
          </Field>
        </div>
      </Card>
      <Positions title="Experience" items={profile.experience} onChange={(experience) => setProfile({ ...profile, experience })} />
      <Positions title="Education" items={profile.education} onChange={(education) => setProfile({ ...profile, education })} />
    </Page>
  );
}

export function ProfilePage() {
  const { data, error } = useResource(api.profile);
  if (data) return <Form initial={data} />;
  return <Page title="Profile" subtitle="Loading..." error={error}>{null}</Page>;
}
