import type { Application, ApplicationView, Fact, Profile, Template, Variant } from "../lib/api";

export const profile: Profile = {
  name: "Robin Vale",
  photo: "",
  contacts: [{ label: "robin@example.com", url: "mailto:robin@example.com" }],
  experience: [{ id: "job", title: "Engineer", organization: "Northwind", location: "", start: "2023", end: "" }],
  education: [],
  certifications: [],
  languages: ["English"],
  translations: {},
};

export const fact = (change: Partial<Fact> = {}): Fact => ({
  id: "api",
  kind: "bullet",
  position: "job",
  label: "",
  text: "Built an API.",
  tags: [],
  contribution: "built",
  state: "",
  status: "confirmed",
  source: "notes.md",
  evidence: "We built an API",
  questions: [],
  confirmed_on: null,
  translations: {},
  ...change,
});

export const variant: Variant = {
  name: "general",
  title: "General",
  language: "en",
  template: "classic",
  show_photo: false,
  show_badges: true,
  summary: "",
  sections: ["experience"],
  bullets: { job: ["api"] },
  skills: [],
};

export const template: Template = {
  name: "classic",
  title: "Classic",
  source: "https://example.com",
  license: "MIT",
  included: true,
};

export const view = (change: Partial<Application> = {}, report: Partial<ApplicationView["report"]> = {}): ApplicationView => ({
  application: { ...variant, name: "acme", base: "general", rationale: "Best match.", gaps: ["Kafka"], status: "draft", ...change },
  job_ad: "Python and Kafka",
  report: {
    pages: 1,
    issues: [],
    final: false,
    keywords: { coverage: 50, present: ["Python"], addable: [], pending: [], gaps: ["Kafka"] },
    ...report,
  },
});
