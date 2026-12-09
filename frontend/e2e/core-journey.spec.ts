import { expect, test } from "@playwright/test";

const PASSWORD = "Calm-Waters-2026";

test("register, onboard, check in, complete GAD-7, see safety resources", async ({ page }, info) => {
  const email = `e2e-${info.project.name}-${Date.now()}@example.com`;

  await page.goto("/register");
  await page.getByLabel("What should we call you?").fill("Sam");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("checkbox").nth(0).check();
  await page.getByRole("checkbox").nth(1).check();
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page).toHaveURL(/onboarding/);
  const next = page.getByRole("button", { name: /^Continue/ });
  await expect(next).toBeDisabled();
  await page.getByLabel(/not an emergency service/).check();
  await next.click();
  await page.getByLabel("Age range").selectOption("25-34");
  await next.click();
  await page.getByRole("button", { name: /stress/i }).first().click();
  for (let i = 0; i < 5; i++) await next.click();
  await page.getByRole("button", { name: "Finish" }).click();

  await expect(page).toHaveURL(/dashboard/);

  await page.goto("/check-in");
  for (const m of ["Mood", "Stress", "Energy", "Sleep quality", "Motivation", "Anxiety"]) {
    await page.getByLabel(`${m} 6 of 10`).check({ force: true });
  }
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.getByText("Saved. Thank you.")).toBeVisible();

  await page.goto("/assessments/take?key=gad7");
  for (let i = 0; i < 7; i++) {
    await page.getByRole("radio", { name: "Several days" }).click();
  }
  await page.getByRole("button", { name: "See my results" }).click();
  await expect(page).toHaveURL(/assessments\/result/);
  await expect(page.getByText(/not a diagnosis/i).first()).toBeVisible();

  await page.goto("/help");
  await expect(page.getByRole("link", { name: "999" }).first()).toBeVisible();
});

test("crisis resources are public without an account", async ({ page }) => {
  await page.goto("/help");
  await expect(page.getByText(/Emergency/).first()).toBeVisible();
});
