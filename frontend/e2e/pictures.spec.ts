import { expect, test } from "@playwright/test";

test("a photo and a badge reach the PDF, and each CV can hide them", async ({ page }) => {
  // Any picture will do: a screenshot of the page.
  await page.goto("/profile");
  const buffer = await page.screenshot();
  for (const label of ["Upload: Photo", "Upload: Cloud Engineer"]) {
    await page.getByLabel(label).setInputFiles({ name: "picture.png", mimeType: "image/png", buffer });
  }
  await expect(page.getByRole("img", { name: "Cloud Engineer" })).toBeVisible();
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByRole("status")).toContainText("Saved");

  await page.goto("/applications/azienda");
  const photo = page.getByRole("checkbox", { name: "Show my photo" });
  await expect(photo).not.toBeChecked();
  await expect(page.getByRole("checkbox", { name: "Show certification badges" })).toBeChecked();
  const preview = page.getByRole("img", { name: "Page 1" });
  const before = await preview.getAttribute("src");
  await photo.check();
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(preview).not.toHaveAttribute("src", before!);
  await expect(page.getByText("Every check passed.")).toBeVisible();
});
