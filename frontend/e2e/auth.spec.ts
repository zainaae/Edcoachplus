import { test, expect } from "@playwright/test";

test("wrong password keeps the app on the sign-in form", async ({ page }) => {
  await page.goto("/");

  await page.getByLabel("Email").fill("admin@example.com");
  await page.getByLabel("Password").fill("definitely-wrong");
  const loginResponse = page.waitForResponse(
    (r) => r.url().includes("/api/auth/login") && r.request().method() === "POST"
  );
  await page.getByRole("button", { name: "Login" }).click();
  await loginResponse;

  await expect(page.getByText("Demo Super Admin (super_admin)")).toHaveCount(0);
  await expect(page.getByText("Sign in", { exact: true })).toBeVisible();
});

test("correct super admin credentials open the dashboard", async ({ page }) => {
  await page.goto("/");

  await page.getByLabel("Email").fill("admin@example.com");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", { name: "Login" }).click();

  await expect(page.getByText("Demo Super Admin (super_admin)")).toBeVisible();
  await expect(page.getByText("Schools", { exact: true })).toBeVisible();

  const schoolRow = page.locator("li", { hasText: "Demo Model High School" });
  await expect(schoolRow).toBeVisible();
  await expect(schoolRow).toContainText("active");

  await expect(page.getByText("Next pages (to build)", { exact: true })).toBeVisible();
});
