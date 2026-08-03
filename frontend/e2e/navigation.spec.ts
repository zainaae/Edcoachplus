import { test, expect } from "@playwright/test";

test("session persists across reload (tokens in localStorage)", async ({ page }) => {
  await page.goto("/");

  await page.getByLabel("Email").fill("admin@example.com");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", { name: "Login" }).click();

  await expect(page.getByText("Demo Super Admin (super_admin)")).toBeVisible();

  await page.reload();

  await expect(page.getByText("Demo Super Admin (super_admin)")).toBeVisible();
  await expect(page.getByText("Sign in", { exact: true })).toHaveCount(0);
});

test("log out clears session", async ({ page }) => {
  await page.goto("/");

  await page.getByLabel("Email").fill("admin@example.com");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", { name: "Login" }).click();

  await expect(page.getByText("Demo Super Admin (super_admin)")).toBeVisible();
  await page.getByRole("button", { name: "Log out" }).click();

  await expect(page.getByText("Sign in", { exact: true })).toBeVisible();
  await expect(page.getByText("Demo Super Admin (super_admin)")).toHaveCount(0);
});
