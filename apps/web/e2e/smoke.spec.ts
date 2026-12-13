import { expect, test } from "@playwright/test";
import fs from "fs";
import path from "path";

const pairingPath = path.join(__dirname, "../.e2e/pairing.txt");

function sleepSync(ms: number): void {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    /* spin */
  }
}

function readPairing(): string {
  for (let i = 0; i < 80; i++) {
    if (fs.existsSync(pairingPath)) {
      const code = fs.readFileSync(pairingPath, "utf8").trim();
      if (code) return code;
    }
    sleepSync(250);
  }
  throw new Error(`Missing pairing file at ${pairingPath}`);
}

test.describe("UniLike web smoke", () => {
  test("pair, navigate four pages, endorse URL", async ({ page }) => {
    const consoleErrors: string[] = [];
    page.on("pageerror", (err) => consoleErrors.push(String(err)));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    const code = readPairing();
    await page.addInitScript(() => {
      window.localStorage.setItem("unilike.locale", "en");
    });
    await page.goto("/");
    await expect(page.getByTestId("pairing-code")).toBeVisible();
    await page.getByTestId("pairing-code").fill(code);
    await page.getByTestId("pair-submit").click();
    try {
      await expect(page.getByRole("heading", { name: "My Likes" })).toBeVisible({
        timeout: 15_000,
      });
    } catch (err) {
      throw new Error(
        `Pairing navigation failed. URL=${page.url()} console=${consoleErrors.join(" | ")} body=${(await page.locator("body").innerText()).slice(0, 500)}`,
      );
    }

    await page.getByTestId("endorse-url").fill("https://example.org/e2e-item");
    await page.getByTestId("endorse-reason").fill("playwright smoke");
    await page.getByTestId("endorse-submit").click();
    await expect(page.getByTestId("likes-list")).toContainText("e2e-item", {
      timeout: 10_000,
    });

    await page.getByRole("link", { name: "My Profile" }).click();
    await expect(page.getByTestId("profile-view")).toBeVisible();
    await expect(page.getByTestId("profile-view")).toContainText("profile-v1");

    await page.getByRole("link", { name: "Value Graph" }).click();
    await expect(page.getByRole("heading", { name: "Value Graph" })).toBeVisible();

    await page.getByRole("link", { name: "GitHub" }).click();
    await expect(page.getByRole("heading", { name: "Integrations" })).toBeVisible();

    await page.getByRole("link", { name: "MCP Server" }).click();
    await expect(page.getByRole("heading", { name: "MCP Server" })).toBeVisible();
    await page.getByTestId("client-create").click();
    await expect(page.getByTestId("client-secret")).toBeVisible();
    await expect(page.getByTestId("client-list")).toBeAttached();
    await expect(page.getByTestId("approval-list")).toBeAttached();

    await page.getByRole("link", { name: "Discover" }).click();
    await expect(page.getByTestId("discover-mode")).toBeVisible({ timeout: 15_000 });
    await page.getByTestId("discover-mode").selectOption("collaborative");
    await page.getByTestId("peer-add").click();
    await expect(page.getByTestId("discover-peer-list")).toContainText("user-b", {
      timeout: 10_000,
    });
    await page.getByTestId("discover-refresh").click();
    await expect(page.getByTestId("discover-meta")).toBeVisible({ timeout: 15_000 });

    await page.getByRole("link", { name: "My Likes" }).click();
    await page.getByTestId("filter-q").focus();
    await page.keyboard.type("playwright");
    await page.keyboard.press("Enter");
    await expect(page.getByTestId("likes-list")).toContainText("playwright");

    // Narrow viewport coverage without a second pairing cycle.
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(page.getByRole("link", { name: "My Profile" })).toBeVisible();
    await expect(consoleErrors, `console errors: ${consoleErrors.join(" | ")}`).toEqual([]);
  });
});
