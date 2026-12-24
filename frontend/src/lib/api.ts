// Typed client for the local backend.

import type { Language } from "./preferences";

export type FactStatus = "proposed" | "confirmed" | "rejected";
export type Contribution = "led" | "built" | "contributed" | "unknown";

export interface Translation {
  text: string;
  label: string;
  status: "proposed" | "confirmed";
  questions: string[];
}

export interface Template {
  name: string;
  title: string;
  source: string;
  license: string;
  included: boolean;
}

export interface Fact {
  id: string;
  kind: "bullet" | "skill";
  position: string | null;
  label: string;
  text: string;
  tags: string[];
  contribution: Contribution;
  state: string;
  status: FactStatus;
  source: string;
  evidence: string;
  questions: string[];
  confirmed_on: string | null;
  translations: Partial<Record<Language, Translation>>;
}

export interface Position {
  id: string;
  title: string;
  organization: string;
  location: string;
  start: string;
  end: string;
}

export interface Profile {
  name: string;
  photo: string;
  contacts: { label: string; url: string | null }[];
  experience: Position[];
  education: Position[];
  certifications: { name: string; issuer: string; date: string; badge: string }[];
  languages: string[];
  translations: Partial<Record<Language, Record<string, string>>>;
}

export interface Variant {
  name: string;
  title: string;
  language: Language;
  template: string;
  show_photo: boolean;
  show_badges: boolean;
  summary: string;
  sections: string[];
  bullets: Record<string, string[]>;
  skills: string[];
}

export interface Application extends Variant {
  base: string;
  rationale: string;
  gaps: string[];
  status: "draft" | "approved";
}

export interface Issue {
  level: "error" | "warning";
  code: string;
  message: string;
}

export interface Keywords {
  coverage: number;
  present: string[];
  addable: string[];
  pending: string[];
  gaps: string[];
}

export interface ApplicationView {
  application: Application;
  job_ad: string;
  report: { pages: number; issues: Issue[]; keywords: Keywords | null; final: boolean };
}

export interface ExtractReport {
  added: Fact[];
  dropped: string[];
  skipped: string[];
}

export interface Settings {
  provider: "none" | "api" | "command" | "demo";
  base_url: string;
  model: string; // provider/model
  saved_keys: string[]; // owners only: the backend never sends a key
}

export type SettingsChange = Omit<Settings, "saved_keys"> & { api_key?: string };

export interface Status {
  version: string;
  workspace: string;
  provider: Settings["provider"];
  facts: Record<FactStatus, number>;
}

export class ApiError extends Error {}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const form = body instanceof FormData;
  const response = await fetch(`/api${path}`, {
    method,
    headers: body && !form ? { "Content-Type": "application/json" } : undefined,
    body: form ? body : body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const detail = await response.json().then(
      (data) => data.detail,
      () => undefined,
    );
    throw new ApiError(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return response.json();
}

const seg = encodeURIComponent;

export const api = {
  status: () => request<Status>("GET", "/status"),
  settings: () => request<Settings>("GET", "/settings"),
  saveSettings: (settings: SettingsChange) => request<Settings>("PUT", "/settings", settings),
  testModel: () => request<{ answer: string }>("POST", "/settings/test"),
  models: () => request<Record<string, string[]>>("GET", "/models"),
  profile: () => request<Profile>("GET", "/profile"),
  saveProfile: (profile: Profile) => request<Profile>("PUT", "/profile", profile),
  context: () => request<{ name: string; size: number }[]>("GET", "/context"),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ name: string }>("POST", "/context", form);
  },
  addImage: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ name: string }>("POST", "/images", form);
  },
  extract: () => request<ExtractReport>("POST", "/extract"),
  facts: () => request<Fact[]>("GET", "/facts"),
  editFact: (id: string, edit: Partial<Fact>) => request<Fact>("PATCH", `/facts/${seg(id)}`, edit),
  setStatus: (id: string, status: FactStatus) =>
    request<Fact>("POST", `/facts/${seg(id)}/status`, { status }),
  translate: (language: Language) => request<Fact[]>("POST", `/translate/${language}`),
  editTranslation: (id: string, language: Language, text: string, label: string) =>
    request<Fact>("PUT", `/facts/${seg(id)}/translations/${language}`, { text, label }),
  confirmTranslation: (id: string, language: Language) =>
    request<Fact>("POST", `/facts/${seg(id)}/translations/${language}/confirm`),
  templates: () => request<Template[]>("GET", "/templates"),
  uploadTemplate: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Template>("POST", "/templates", form);
  },
  addPublicTemplate: (name: string) => request<Template>("POST", "/templates/public", { package: name }),
  variants: () => request<Variant[]>("GET", "/variants"),
  createVariant: (name: string, language: Language) =>
    request<Variant>("POST", `/variants?name=${seg(name)}&language=${language}`),
  saveVariant: (variant: Variant) => request<Variant>("PUT", `/variants/${seg(variant.name)}`, variant),
  preview: (path: string) => request<string[]>("GET", `${path}/preview`),
  applications: () => request<Application[]>("GET", "/applications"),
  application: (name: string) => request<ApplicationView>("GET", `/applications/${seg(name)}`),
  tailor: (name: string, job_ad: string, language: Language) =>
    request<ApplicationView>("POST", "/applications", { name, job_ad, language }),
  saveApplication: (application: Application) =>
    request<ApplicationView>("PUT", `/applications/${seg(application.name)}`, application),
  approve: (name: string) => request<ApplicationView>("POST", `/applications/${seg(name)}/approve`),
};
