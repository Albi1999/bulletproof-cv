import { expect, test } from "@playwright/test";
import { join } from "node:path";

// Uses the facts that journey.spec.ts confirmed.
test.describe.configure({ mode: "serial" });
const image = (name: string) => join(import.meta.dirname, `../../docs/images/${name}.png`);

test("an Italian CV needs confirmed translations", async ({ page }) => {
  await page.goto("/facts");
  await page.getByRole("tab", { name: /confirmed/ }).click();
  await page.getByRole("button", { name: "Translate into Italian" }).click();
  const confirm = page.getByRole("button", { name: "Confirm translation" });
  await expect(page.getByText("Contribuito al passaggio dalle macchine virtuali a Kubernetes.")).toBeVisible();
  for (let left = await confirm.count(); left > 0; left--) {
    await confirm.first().click();
    await expect(confirm).toHaveCount(left - 1);
  }

  await page.goto("/bases");
  await page.getByLabel("Name of a new base CV").fill("italiano");
  await page.getByLabel("Language of the CV").first().selectOption("it");
  await page.getByRole("button", { name: "Create from confirmed facts" }).click();
  await expect(page.getByRole("heading", { name: "italiano" })).toBeVisible();
  await page.getByLabel("Template").selectOption("moderner");
  await page.getByLabel(/Summary/).fill("Sviluppo API in Python e servizi di ricerca su PostgreSQL.");
  await page.getByRole("button", { name: "Save base CV" }).click();
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("an application comes out in Italian with a public template", async ({ page }) => {
  await page.goto("/applications");
  await page.getByLabel("Company and role").fill("Azienda");
  await page.getByLabel("Language of the CV").selectOption("it");
  await page.getByLabel("Job ad").fill("Sviluppatore backend: Python, FastAPI, Kafka, Terraform, Redis.");
  await page.getByRole("button", { name: "Tailor my CV" }).click();
  await expect(page).toHaveURL(/azienda$/);
  await expect(page.getByText("Every check passed.")).toBeVisible();
  await expect(page.getByLabel("Template")).toHaveValue("moderner");
  await expect(page.getByRole("img", { name: "Page 1" })).toBeVisible();
  if (process.env.SCREENSHOTS) await page.screenshot({ path: image("italian-cv") });
});

test("the gallery shows every template, and refuses one that adds text", async ({ page }) => {
  await page.setViewportSize({ width: 1360, height: 860 });
  await page.goto("/templates");
  await expect(page.getByRole("img", { name: /Sample of/ })).toHaveCount(4, { timeout: 15_000 });
  if (process.env.SCREENSHOTS) await page.screenshot({ path: image("templates") });
  await page.getByLabel("Upload a .typ file").setInputFiles({
    name: "mine.typ",
    mimeType: "text/plain",
    buffer: Buffer.from('#import "@local/bulletproof:1.0.0": *\n#show: marked\nExcellent communicator'),
  });
  await expect(page.getByRole("alert")).toContainText("The template does not work");
});
