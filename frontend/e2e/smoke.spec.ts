import { test, expect } from "@playwright/test";

test("app boots with EdCoach+ branding and sign-in form", async ({ page }) => {
  await page.goto("/");

  await expect(page).toHaveTitle("EdCoach+");
  await expect(page.getByText("Sign in", { exact: true })).toBeVisible();
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(page.getByRole("button", { name: "Login" })).toBeVisible();
});
