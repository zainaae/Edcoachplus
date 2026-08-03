import { test, expect } from "@playwright/test";

async function login(page: import("@playwright/test").Page, email: string, password: string) {
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Login" }).click();
}

test("school admin sees only their bound school", async ({ page }) => {
  await page.goto("/");
  await login(page, "school.admin@example.com", "admin");

  await expect(page.getByText("Demo School Admin (school_admin)")).toBeVisible();
  const rows = page.locator("li", { hasText: "Demo Model High School" });
  await expect(rows).toHaveCount(1);
});

test("super admin sees the single seeded school", async ({ page }) => {
  await page.goto("/");
  await login(page, "admin@example.com", "admin");

  await expect(page.getByText("Demo Super Admin (super_admin)")).toBeVisible();
  const rows = page.locator("li", { hasText: "Demo Model High School" });
  await expect(rows).toHaveCount(1);
});
