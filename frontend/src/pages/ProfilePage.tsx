import { Plus, Trash2, Upload } from "lucide-react";
import { useRef, useState } from "react";

import { Button, Card, Field, Page } from "../components/ui";
import { api, type Position, type Profile } from "../lib/api";
import { useAction, useResource } from "../lib/hooks";
import { useI18n, type Key } from "../lib/i18n";
import { lines, parseContact, slug } from "../lib/text";

const EMPTY: Position = { id: "", title: "", organization: "", location: "", start: "", end: "" };
const COLUMNS: [keyof Position, Key][] = [
  ["title", "Title"],
  ["organization", "Organization"],
  ["location", "Location"],
  ["start", "Start"],
  ["end", "End"],
];

function Positions({ title, items, onChange }: { title: string; items: Position[]; onChange: (p: Position[]) => void }) {
  const { t } = useI18n();
  return (
    <Card title={title}>
      <div className="space-y-4">
        {items.map((item, i) => (
          <div key={i} role="group" aria-label={`${title} ${i + 1}`} className="flex flex-wrap items-end gap-3">
            {COLUMNS.map(([key, label]) => (
              <Field key={key} label={t(label)}>
                <input
                  value={item[key]}
                  onChange={(e) => onChange(items.map((p, j) => (j === i ? { ...p, [key]: e.target.value } : p)))}
                />
              </Field>
            ))}
            <Button variant="ghost" aria-label={t("Remove")} onClick={() => onChange(items.filter((_, j) => j !== i))}>
              <Trash2 className="size-4" aria-hidden />
            </Button>
          </div>
        ))}
        <Button variant="ghost" onClick={() => onChange([...items, EMPTY])}>
          <Plus className="size-4" aria-hidden /> {t("Add")}
        </Button>
      </div>
    </Card>
  );
}

function Picture({ label, name, onChange }: { label: string; name: string; onChange: (name: string) => void }) {
  const { t, server } = useI18n();
  const input = useRef<HTMLInputElement>(null);
  const { busy, error, run } = useAction();
  return (
    <div role="group" aria-label={label} className="flex items-center gap-3 text-sm">
      {name ? (
        <img src={`/api/images/${encodeURIComponent(name)}`} alt={label} className="size-14 rounded border border-line bg-white object-contain" />
      ) : (
        <span className="size-14 rounded border border-dashed border-line" />
      )}
      <span className="min-w-32">{label}</span>
      <input
        ref={input}
        type="file"
        accept="image/png,image/jpeg,image/webp"
        hidden
        aria-label={t("Upload: {name}", { name: label })}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) void run(async () => onChange((await api.addImage(file)).name));
          e.target.value = "";
        }}
      />
      <Button variant="ghost" disabled={busy} onClick={() => input.current?.click()}>
        <Upload className="size-4" aria-hidden /> {t("Upload")}
      </Button>
      {name && (
        <Button variant="ghost" aria-label={t("Remove")} onClick={() => onChange("")}>
          <Trash2 className="size-4" aria-hidden />
        </Button>
      )}
      {error && <span role="alert" className="text-bad">{server(error)}</span>}
    </div>
  );
}

const parseCertifications = (text: string, badges: Record<string, string>) =>
  lines(text).map((line) => {
    const [name = "", issuer = "", date = ""] = line.split("|").map((s) => s.trim());
    return { name, issuer, date, badge: badges[name] ?? "" };
  });

/** Everything in the profile that may read differently in Italian. */
const phrases = (profile: Profile, languages: string[]) => [
  ...new Set(
    [
      ...[...profile.experience, ...profile.education].flatMap((p) => [p.title, p.location, p.start, p.end]),
      ...languages,
    ].filter((text) => /[a-z]/i.test(text)),
  ),
];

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
  const { t } = useI18n();
  const [profile, setProfile] = useState(initial);
  const [contacts, setContacts] = useState(initial.contacts.map((c) => c.label).join("\n"));
  const [languages, setLanguages] = useState(initial.languages.join("\n"));
  const [certifications, setCertifications] = useState(
    initial.certifications.map((c) => [c.name, c.issuer, c.date].join(" | ")).join("\n"),
  );
  const [badges, setBadges] = useState<Record<string, string>>(
    Object.fromEntries(initial.certifications.map((c) => [c.name, c.badge])),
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
          certifications: parseCertifications(certifications, badges),
        }),
      );
      setProfile(next);
      setSaved(true);
    });

  return (
    <Page
      title={t("Profile")}
      subtitle={t("Fixed facts: titles, dates and employers are the same in every CV you make.")}
      error={error}
      actions={
        <>
          {saved && <span role="status" className="text-sm text-ok">{t("Saved")}</span>}
          <Button onClick={save} disabled={busy}>{t("Save profile")}</Button>
        </>
      }
    >
      <Card title={t("About you")}>
        <div className="grid gap-4 md:grid-cols-2">
          <Field label={t("Name")}>
            <input value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
          </Field>
          <Field label={t("Languages, one per line")}>
            <textarea rows={3} value={languages} onChange={(e) => setLanguages(e.target.value)} />
          </Field>
          <Field label={t("Contacts, one per line")}>
            <textarea rows={3} value={contacts} onChange={(e) => setContacts(e.target.value)} />
          </Field>
          <Field label={t("Certifications, one per line: name | issuer | date")}>
            <textarea rows={3} value={certifications} onChange={(e) => setCertifications(e.target.value)} />
          </Field>
        </div>
      </Card>
      <Card title={t("Photo and badges")}>
        <p className="mb-4 text-sm text-muted">
          {t(
            "Optional. Each CV decides whether to show them, and new CVs start without the photo: in some countries it is discouraged. Pictures are never sent to a model.",
          )}
        </p>
        <div className="space-y-3">
          <Picture label={t("Photo")} name={profile.photo} onChange={(photo) => setProfile((p) => ({ ...p, photo }))} />
          {parseCertifications(certifications, badges)
            .filter((c) => c.name)
            .map((c, i) => (
              <Picture
                key={`${c.name}-${i}`}
                label={c.name}
                name={c.badge}
                onChange={(badge) => setBadges((b) => ({ ...b, [c.name]: badge }))}
              />
            ))}
        </div>
      </Card>
      <Positions title={t("Experience")} items={profile.experience} onChange={(experience) => setProfile({ ...profile, experience })} />
      <Positions title={t("Education")} items={profile.education} onChange={(education) => setProfile({ ...profile, education })} />
      <Card title={t("For CVs in Italian")}>
        <p className="mb-3 text-sm text-muted">
          {t("How titles, places and languages read in an Italian CV. Empty ones stay as they are.")}
        </p>
        <div className="grid gap-3 md:grid-cols-2">
          {phrases(profile, lines(languages)).map((text) => (
            <Field key={text} label={text}>
              <input
                value={profile.translations.it?.[text] ?? ""}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    translations: { it: { ...profile.translations.it, [text]: e.target.value } },
                  })
                }
              />
            </Field>
          ))}
        </div>
      </Card>
    </Page>
  );
}

export function ProfilePage() {
  const { t } = useI18n();
  const { data, error } = useResource(api.profile);
  if (data) return <Form initial={data} />;
  return <Page title={t("Profile")} subtitle={t("Loading...")} error={error}>{null}</Page>;
}
