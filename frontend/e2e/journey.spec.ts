import { expect, test, type Page } from "@playwright/test";
import { join } from "node:path";

// One journey through the whole app. The tests share one demo workspace and run in order.
test.describe.configure({ mode: "serial" });

const AD = `Backend Engineer. Python and FastAPI on PostgreSQL, deployed with Docker and Kubernetes.
You know Kafka and Terraform.`;

async function shot(page: Page, name: string) {
  if (!process.env.SCREENSHOTS) return;
  await page.screenshot({ path: join(import.meta.dirname, `../../docs/images/${name}.png`) });
}

test("the demo profile is loaded", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByLabel("Name", { exact: true })).toHaveValue("Robin Vale");
});

test("documents become proposals, and an invented claim is dropped", async ({ page }) => {
  await page.goto("/context");
  await page.getByLabel("Upload documents").setInputFiles({
    name: "side-project.md",
    mimeType: "text/markdown",
    buffer: Buffer.from("- Built a small command line tool in Rust.\n"),
  });
  await expect(page.getByRole("list", { name: "Documents" })).toContainText("side-project.md");
  await page.getByRole("button", { name: "Find facts" }).click();
  await expect(page.getByRole("status")).toContainText("New facts proposed: 7.");
  await expect(page.getByText("Increased revenue by 300%.").first()).toBeVisible();
  await shot(page, "documents");
});

test("nothing can be used before a person confirms it", async ({ page }) => {
  await page.goto("/bases");
  await page.getByRole("button", { name: "Create from confirmed facts" }).click();
  await expect(page.getByRole("alert")).toContainText("Confirm some facts first");
});

test("the person reviews every proposal", async ({ page }) => {
  await page.goto("/facts");
  const runbooks = page.getByRole("listitem", { name: /runbooks/ });
  await expect(runbooks).toContainText("Did you lead this, build it, or contribute to it?");
  await shot(page, "facts");
  await runbooks.getByRole("button", { name: "Reject" }).click();
  for (let left = 6; left > 0; left--) {
    await expect(page.getByRole("tab", { name: `proposed (${left})` })).toBeVisible();
    await page.getByRole("button", { name: "It is true" }).first().click();
  }
  await expect(page.getByRole("tab", { name: "confirmed (6)" })).toBeVisible();
});

test("a summary cannot claim what no fact backs", async ({ page }) => {
  await page.goto("/bases");
  await page.getByRole("button", { name: "Create from confirmed facts" }).click();
  const summary = page.getByLabel(/Summary/);
  await summary.fill("Kafka expert.");
  await page.getByRole("button", { name: "Save base CV" }).click();
  await expect(page.getByRole("alert")).toContainText("no fact backs: Kafka");
  await summary.fill("Backend engineer building APIs in Python and retrieval services on PostgreSQL.");
  await page.getByRole("button", { name: "Save base CV" }).click();
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("a job ad becomes a checked, approved PDF", async ({ page, request }) => {
  await page.goto("/applications");
  await page.getByLabel("Company and role").fill("Acme Backend");
  await page.getByLabel("Job ad").fill(AD);
  await page.getByRole("button", { name: "Tailor my CV" }).click();
  await expect(page).toHaveURL(/\/applications\/acme-backend$/);
  await expect(page.getByRole("list", { name: "Gaps" })).toContainText("Terraform");
  // The demo ad matches the demo person closely, so the app warns about it.
  await expect(page.getByRole("list", { name: "Checks" })).toContainText("71% keyword overlap");
  await expect(page.getByRole("img", { name: "Page 1" })).toBeVisible();
  await page.setViewportSize({ width: 1360, height: 860 });
  await shot(page, "application");

  await page.getByRole("button", { name: "I checked it: approve" }).click();
  await expect(page.getByRole("link", { name: "Download final PDF" })).toBeVisible();
  const pdf = await request.get("/api/applications/acme-backend/pdf");
  expect((await pdf.body()).subarray(0, 4).toString()).toBe("%PDF");

  // Any edit sends the CV back to draft.
  await page.getByRole("checkbox", { name: /Rust/ }).uncheck();
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("button", { name: "I checked it: approve" })).toBeVisible();
});
