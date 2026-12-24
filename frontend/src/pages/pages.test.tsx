import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { fact, profile, template, variant, view } from "../test/data";
import { failure, mockApi } from "../test/fetch";
import { renderAt } from "../test/render";
import { withIds } from "./ProfilePage";
import { keyOwner } from "./SettingsPage";

describe("profile", () => {
  it("saves edits, links new contacts and gives new jobs an id", async () => {
    const calls = mockApi({ "GET /profile": profile, "PUT /profile": (body: unknown) => body });
    renderAt("/");
    await userEvent.type(await screen.findByLabelText(/Contacts/), "\ngithub.com/robin");
    await userEvent.click(screen.getAllByRole("button", { name: "Add" })[0]);
    await userEvent.type(within(screen.getByRole("group", { name: "Experience 2" })).getByLabelText("Organization"), "Acme");
    await userEvent.click(screen.getByRole("button", { name: "Save profile" }));
    expect(await screen.findByText("Saved")).toBeInTheDocument();
    const body = calls.at(-1)!.body as typeof profile;
    expect(body.contacts[1]).toEqual({ label: "github.com/robin", url: "https://github.com/robin" });
    expect(body.experience.map((p) => p.id)).toEqual(["job", "acme"]);
  });

  it("keeps the photo and gives each certification its badge", async () => {
    let n = 0;
    const calls = mockApi({
      "GET /profile": { ...profile, certifications: [{ name: "Cloud", issuer: "X", date: "2024", badge: "" }] },
      "POST /images": () => ({ name: ["me.jpg", "cloud.png"][n++] }),
      "PUT /profile": (body: unknown) => body,
    });
    renderAt("/profile");
    await userEvent.upload(await screen.findByLabelText("Upload: Photo"), new File(["x"], "me.jpg", { type: "image/jpeg" }));
    await userEvent.upload(screen.getByLabelText("Upload: Cloud"), new File(["x"], "c.png", { type: "image/png" }));
    expect(await screen.findByRole("img", { name: "Cloud" })).toHaveAttribute("src", "/api/images/cloud.png");
    await userEvent.click(screen.getByRole("button", { name: "Save profile" }));
    await screen.findByText("Saved");
    expect(calls.at(-1)!.body).toMatchObject({
      photo: "me.jpg",
      certifications: [{ name: "Cloud", issuer: "X", date: "2024", badge: "cloud.png" }],
    });
  });

  it("never reuses an id", () => {
    const blank = { ...profile.experience[0], id: "", organization: "Job" };
    const result = withIds({ ...profile, experience: [profile.experience[0], blank], education: [blank] });
    expect([...result.experience, ...result.education].map((p) => p.id)).toEqual(["job", "job-2", "job-3"]);
  });
});

describe("documents", () => {
  it("uploads files and shows what was dropped", async () => {
    const calls = mockApi({
      "GET /context": [{ name: "notes.md", size: 2048 }],
      "POST /context": { name: "cv.md" },
      "POST /extract": { added: [fact()], dropped: ["Increased revenue by 300%."], skipped: ["x.pdf: no text"] },
    });
    renderAt("/context");
    await screen.findByText("notes.md");
    await userEvent.upload(screen.getByLabelText("Upload documents"), new File(["x"], "cv.md"));
    await waitFor(() => expect(calls.some((c) => c.key === "POST /context" && c.body instanceof FormData)).toBe(true));
    await userEvent.click(await screen.findByRole("button", { name: "Find facts" }));
    expect(await screen.findByText("Increased revenue by 300%.")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("New facts proposed: 1.");
    expect(screen.getByText("x.pdf: no text")).toBeInTheDocument();
  });

  it("explains a model error", async () => {
    mockApi({ "GET /context": [{ name: "a.md", size: 1 }], "POST /extract": failure("No model is configured", 502) });
    renderAt("/context");
    await screen.findByText("a.md");
    await userEvent.click(screen.getByRole("button", { name: "Find facts" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("No model is configured");
  });
});

describe("facts", () => {
  it("confirms, rejects and edits proposals", async () => {
    let status = "proposed";
    const calls = mockApi({
      "GET /profile": profile,
      "GET /facts": () => [fact({ status: status as never, questions: ["Did you lead this?"] })],
      "PATCH /facts/api": () => fact(),
      "POST /facts/api/status": (body: unknown) => {
        status = (body as { status: string }).status;
        return fact();
      },
    });
    renderAt("/facts");
    expect(await screen.findByText("Did you lead this?")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Edit" }));
    await userEvent.type(screen.getByLabelText("Text"), " In Python.");
    await userEvent.selectOptions(screen.getByLabelText("Your role"), "led");
    await userEvent.click(screen.getByRole("button", { name: "Save as proposed" }));
    await waitFor(() =>
      expect(calls.find((c) => c.key.startsWith("PATCH"))?.body).toMatchObject({
        text: "Built an API. In Python.",
        contribution: "led",
        position: "job",
      }),
    );

    await userEvent.click(await screen.findByRole("button", { name: "It is true" }));
    await userEvent.click(await screen.findByRole("tab", { name: "confirmed (1)" }));
    await userEvent.click(screen.getByRole("button", { name: "Reject" }));
    expect(await screen.findByRole("tab", { name: "rejected (1)" })).toBeInTheDocument();
  });
});

describe("Italian CVs", () => {
  it("confirms a translation, but shows differences first", async () => {
    let it: Partial<ReturnType<typeof fact>["translations"]["it"]> | undefined;
    const current = () => fact({ translations: it ? { it: it as never } : {} });
    const calls = mockApi({
      "GET /profile": profile,
      "GET /facts": () => [current()],
      "POST /translate/it": () => {
        it = { text: "Realizzata un'API.", label: "", status: "proposed", questions: [] };
        return [current()];
      },
      "PUT /facts/api/translations/it": (body: unknown) => {
        it = { ...(body as object), status: "proposed", questions: ["Numbers differ from the original: 3"] };
        return current();
      },
      "POST /facts/api/translations/it/confirm": () => {
        it = { ...it, status: "confirmed" };
        return current();
      },
    });
    renderAt("/facts");
    await userEvent.click(await screen.findByRole("button", { name: "Translate into Italian" }));
    const box = await screen.findByDisplayValue("Realizzata un'API.");
    await userEvent.type(box, " In 3 giorni.");
    await userEvent.click(screen.getByRole("button", { name: "Confirm translation" }));
    expect(await screen.findByText("Numbers differ from the original: 3")).toBeInTheDocument();
    expect(calls.some((c) => c.key.endsWith("/confirm"))).toBe(false);
    await userEvent.click(screen.getByRole("button", { name: "Confirm translation" }));
    expect(await screen.findByText("Italian text confirmed")).toBeInTheDocument();
  });

  it("keeps the person's wording of titles", async () => {
    const calls = mockApi({ "GET /profile": profile, "PUT /profile": (body: unknown) => body });
    renderAt("/profile");
    await userEvent.type(await screen.findByLabelText("Engineer"), "Ingegnere");
    await userEvent.click(screen.getByRole("button", { name: "Save profile" }));
    await screen.findByText("Saved");
    expect(calls.at(-1)!.body).toMatchObject({ translations: { it: { Engineer: "Ingegnere" } } });
  });
});

describe("templates", () => {
  it("shows samples and adds public or own templates", async () => {
    const mine = { ...template, name: "vantage-cv", title: "vantage-cv", included: false };
    let list = [template];
    const page = ["data:image/png;base64,AA"];
    const calls = mockApi({
      "GET /templates": () => list,
      "GET /templates/classic/preview": page,
      "GET /templates/vantage-cv/preview": page,
      "POST /templates/public": () => {
        list = [template, mine];
        return mine;
      },
      "POST /templates": failure("The template does not work: This text is missing: Robin"),
    });
    renderAt("/templates");
    expect(await screen.findByRole("img", { name: "Sample of Classic" })).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText(/Public template/), "vantage-cv");
    await userEvent.click(screen.getByRole("button", { name: "Add" }));
    expect(await screen.findByText("Added: vantage-cv")).toBeInTheDocument();
    expect(calls.find((c) => c.key === "POST /templates/public")!.body).toEqual({ package: "vantage-cv" });
    await userEvent.upload(screen.getByLabelText("Upload a .typ file", { selector: "input" }), new File(["x"], "a.typ"));
    expect(await screen.findByRole("alert")).toHaveTextContent("does not work");
  });
});

describe("base CVs", () => {
  it("creates, reorders and saves a base", async () => {
    const both = { ...variant, bullets: { job: ["api", "docs"] } };
    const calls = mockApi({
      "GET /variants": [both],
      "GET /templates": [template],
      "GET /variants/general/preview": ["data:image/png;base64,AA"],
      "GET /facts": [fact(), fact({ id: "docs", text: "Wrote docs." }), fact({ id: "no", text: "Hidden", status: "proposed" })],
      "GET /profile": profile,
      "POST /variants?name=data-roles&language=en": both,
      "PUT /variants/general": (body: unknown) => body,
    });
    renderAt("/bases");
    await userEvent.type(await screen.findByLabelText("Name of a new base CV"), "Data roles");
    await userEvent.click(screen.getByRole("button", { name: "Create from confirmed facts" }));
    expect(screen.queryByText("Hidden")).not.toBeInTheDocument();
    await userEvent.click(await screen.findByRole("button", { name: "Move up: Wrote docs." }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Built an API." }));
    await userEvent.click(screen.getByRole("button", { name: "Save base CV" }));
    await waitFor(() => expect(calls.find((c) => c.key.startsWith("PUT"))?.body).toMatchObject({ bullets: { job: ["docs"] } }));
  });
});

describe("applications", () => {
  const extra = {
    "GET /facts": [fact()],
    "GET /profile": profile,
    "GET /templates": [template],
    "GET /applications/acme/preview": ["data:image/png;base64,AA"],
  };

  it("tailors a CV, shows the gaps and approves it", async () => {
    mockApi({
      ...extra,
      "GET /applications": [view().application],
      "POST /applications": view(),
      "GET /applications/acme": view(),
      "POST /applications/acme/approve": view({ status: "approved" }, { final: true }),
    });
    renderAt("/applications");
    await userEvent.type(await screen.findByLabelText("Company and role"), "Acme");
    await userEvent.type(screen.getByLabelText("Job ad"), "Python and Kafka");
    await userEvent.click(screen.getByRole("button", { name: "Tailor my CV" }));
    expect(await screen.findByRole("list", { name: "Gaps" })).toHaveTextContent("Kafka");
    expect(screen.getByText("Every check passed.")).toBeInTheDocument();
    expect(await screen.findByRole("img", { name: "Page 1" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "I checked it: approve" }));
    expect(await screen.findByRole("link", { name: "Download final PDF" })).toBeInTheDocument();
  });

  it("blocks approval while a rule is broken and saves edits first", async () => {
    const issues = [{ level: "error" as const, code: "too_long", message: "2 pages (limit 1)" }];
    const calls = mockApi({
      ...extra,
      "GET /applications/acme": view({}, { issues }),
      "PUT /applications/acme": () => view(),
    });
    renderAt("/applications/acme");
    expect(await screen.findByText("2 pages (limit 1)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "I checked it: approve" })).toBeDisabled();
    await userEvent.type(screen.getByLabelText(/Summary/), "Hello");
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));
    expect(await screen.findByRole("button", { name: "I checked it: approve" })).toBeEnabled();
    expect(calls.find((c) => c.key.startsWith("PUT"))!.body).toMatchObject({ summary: "Hello" });
  });

  it("shows a load error", async () => {
    mockApi({ ...extra, "GET /applications/ghost": failure("Not found") });
    renderAt("/applications/ghost");
    expect(await screen.findByRole("alert")).toHaveTextContent("Not found");
  });
});

describe("settings", () => {
  const settings = { provider: "none", base_url: "", model: "", saved_keys: [] as string[] };
  const status = { version: "0.1.0", workspace: "/tmp/ws", provider: "none", facts: {} };

  it("saves a key, tests the model and never shows the key again", async () => {
    let saved = settings;
    const calls = mockApi({
      "GET /settings": settings,
      "GET /status": status,
      "GET /models": { mistral: ["mistral-large"], openai: ["gpt"] },
      "PUT /settings": (body: unknown) => {
        const { api_key, ...rest } = body as typeof settings & { api_key?: string };
        saved = { ...rest, saved_keys: api_key ? ["mistral"] : [] };
        return saved;
      },
      "POST /settings/test": { answer: "ready" },
    });
    renderAt("/settings");
    await userEvent.selectOptions(await screen.findByLabelText("How to run the model"), "api");
    await userEvent.click(screen.getByRole("button", { name: "Mistral" }));
    await userEvent.type(screen.getByLabelText("Model name"), "mistral-large");
    await userEvent.type(screen.getByLabelText("API key"), "sk-secret");
    await userEvent.click(screen.getByRole("button", { name: "Save and test" }));
    expect(await screen.findByText("The model answered: ready")).toBeInTheDocument();
    expect(calls.find((c) => c.key === "PUT /settings")!.body).toEqual({
      provider: "api",
      base_url: "",
      model: "mistral/mistral-large",
      api_key: "sk-secret",
    });
    expect(screen.getByLabelText("API key")).toHaveValue("");

    await userEvent.click(screen.getByRole("button", { name: "Remove the saved key" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Remove the saved key" })).not.toBeInTheDocument());
    expect(calls.at(-1)!.body).toMatchObject({ api_key: "" });
  });

  it("fills in the address of a local model", async () => {
    mockApi({
      "GET /settings": { ...settings, provider: "api", model: "openai/gpt" },
      "GET /status": status,
      "GET /models": {},
    });
    renderAt("/settings");
    expect(await screen.findByLabelText("Model name")).toHaveValue("gpt");
    await userEvent.click(screen.getByRole("button", { name: "Ollama" }));
    expect(screen.getByLabelText(/Base URL/)).toHaveValue("http://localhost:11434");
    expect(screen.getByLabelText("Model name")).toHaveValue("");
  });

  it("keeps keys apart by host, like the backend", () => {
    expect(keyOwner("openai", "")).toBe("openai");
    expect(keyOwner("openai", "https://llm.example/v1")).toBe("openai@llm.example");
  });

  it("switches language and theme at once and remembers them", async () => {
    mockApi({
      "GET /settings": settings,
      "GET /status": status,
      "PUT /settings": failure("Unknown provider: x", 502),
    });
    renderAt("/settings");
    await userEvent.selectOptions(await screen.findByLabelText("Theme"), "dark");
    await userEvent.selectOptions(screen.getByLabelText("Language"), "it");
    expect(screen.getByRole("heading", { name: "Impostazioni" })).toBeInTheDocument();
    expect(document.documentElement).toHaveAttribute("lang", "it");
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    expect(JSON.parse(localStorage.getItem("bulletproof-preferences")!)).toEqual({ language: "it", theme: "dark" });
    await userEvent.click(await screen.findByRole("button", { name: "Salva impostazioni" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Fornitore sconosciuto: x");
  });
});
