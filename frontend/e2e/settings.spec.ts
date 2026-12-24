import { expect, test } from "@playwright/test";
import { join } from "node:path";

test("language and theme change at once and survive a reload", async ({ page }) => {
  await page.goto("/settings");
  await page.getByLabel("Language").selectOption("it");
  await page.getByLabel("Tema").selectOption("dark");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Impostazioni", exact: true })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "it");
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(23, 22, 20)");

  await page.goto("/applications/acme-backend");
  await expect(page.getByText(/71% di parole chiave in comune/)).toBeVisible();
  await expect(page.getByRole("img", { name: "Pagina 1" })).toBeVisible();
  if (process.env.SCREENSHOTS) {
    await page.setViewportSize({ width: 1360, height: 860 });
    await page.screenshot({ path: join(import.meta.dirname, "../../docs/images/dark-italian.png") });
  }
});

test("without a choice, the theme follows the system", async ({ browser }) => {
  const page = await browser.newPage({ colorScheme: "dark" });
  await page.goto("/settings");
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(23, 22, 20)");
  await page.close();
});

test("any provider can be configured, and a saved key is never sent back", async ({ page, request }) => {
  await page.goto("/settings");
  await page.getByRole("button", { name: "Save and test" }).click();
  await expect(page.getByRole("status")).toContainText("The model answered: ready");

  await page.getByLabel("How to run the model").selectOption("api");
  await page.getByRole("button", { name: "Mistral" }).click();
  await expect(page.locator("#models option").first()).toBeAttached({ timeout: 30_000 });
  await page.getByLabel("Model name").fill("some-model");
  await page.getByRole("textbox", { name: "API key" }).fill("sk-secret");
  await page.getByRole("button", { name: "Save settings" }).click();
  await expect(page.getByRole("status")).toContainText("Saved");
  await page.reload();
  await expect(page.getByRole("button", { name: "Remove the saved key" })).toBeVisible();
  const answer = await request.get("/api/settings");
  expect(await answer.text()).not.toContain("sk-secret");
  expect((await answer.json()).model).toBe("mistral/some-model");

  await page.getByLabel("Provider", { exact: true }).fill("nonsense");
  await page.getByRole("button", { name: "Save settings" }).click();
  await expect(page.getByRole("alert")).toContainText("Unknown provider: nonsense");
});
