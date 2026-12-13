import { test, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const proof = path.resolve(__dirname, "../../../docs/vnext/evidence/phase-e");
const capture = process.env.YESCUE_CAPTURE === "fixture";

test("14b — fresh actions issue new keys", async ({ page }) => {
  const keys: string[] = [];
  await page.addInitScript(() => window.top === window && localStorage.setItem("yescue.locale", "en"));
  await page.route("**/v1/github/account", (route) =>
    route.fulfill({ json: { login: "sample", provider_subject: "42", scope: ["public_repositories"] } }),
  );
  await page.route("**/v1/imports/github**", (route) => {
    if (route.request().method() === "POST") keys.push(route.request().postDataJSON().idempotency_key);
    return route.fulfill({ json: { run_id: String(keys.length), status: "succeeded", counts: { seen: 1, created: 1 } } });
  });
  await page.goto("/");
  await page.getByTestId("pairing-code").fill(fs.readFileSync(path.join(__dirname, "../.e2e/pairing.txt"), "utf8").trim());
  await page.getByTestId("pair-submit").click();
  await expect(page.getByTestId("pairing-code")).toHaveCount(0);
  await page.goto("/integrations");
  await page.getByTestId("gh-preview").click();
  for (let i = 0; i < 2; i++) {
    await page.getByTestId("gh-import").click();
    await expect.poll(() => keys.length).toBe(i + 1);
    await expect(page.getByTestId("gh-import")).toBeEnabled();
  }
  expect(new Set(keys).size).toBe(2);
});

test("offline sample, no API, no persistent state", async ({ page, context }) => {
  const network: string[] = [];
  page.on("request", (r) => {
    if (/^https?:/.test(r.url())) network.push(r.method());
  });
  await context.setOffline(true);
  await page.goto(pathToFileURL(path.resolve(__dirname, "../public/demo.html")).href);
  await expect(page.locator("#why")).toContainText("Rust");
  await page.locator("#yes").click();
  await expect(page.locator("#status")).toContainText("needle");
  await page.locator("#yes").click();
  await expect(page.locator("#status")).toContainText("Empty");
  await page.locator("#yes").click();
  await page.reload();
  await expect(page.locator("#status")).toContainText("Empty");
  expect(network).toEqual([]);
});

test("local journey with 500 synthetic Stars, keyboard, recovery and export", async ({ page }) => {
  const shot = async (name: string) => {
    if (capture) await page.screenshot({ path: path.join(proof, name + ".png") });
  };
  const id = (name: string) => page.getByTestId(name);
  const nav = (url: string) => page.locator('nav a[href="' + url + '"]').click();
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.addInitScript(() => window.top === window && localStorage.setItem("yescue.locale", "en"));
  await page.goto("/");
  await expect(id("demo")).toBeVisible();
  await shot("entry");
  await id("demo").click();
  await expect(page.frameLocator("iframe").locator("#sample")).toContainText("Fictional");
  await page.getByRole("button", { name: /Close/ }).click();
  await id("pairing-code").fill(fs.readFileSync(path.join(__dirname, "../.e2e/pairing.txt"), "utf8").trim());
  await id("pair-submit").click();
  await expect(id("likes-empty")).toBeVisible();
  await nav("/integrations");
  await page.route(
    "**/v1/github/account",
    (route) => route.fulfill({ status: 424, json: { error: { code: "GITHUB_AUTH_REQUIRED", message: "Token missing" } } }),
    { times: 1 },
  );
  await id("gh-preview").click();
  await expect(page.locator("main [role=alert]")).toContainText("research list");
  await id("gh-preview").click();
  await id("gh-import").click();
  await expect(id("run")).toContainText("succeeded", { timeout: 30000 });
  await expect(id("run")).toContainText("500");
  await shot("import");
  await nav("/discover");
  await id("discover-refresh").click();
  await expect(id("candidate")).toContainText("sample/demo-800");
  for (const width of [1440, 720, 390]) {
    await page.setViewportSize({ width, height: width === 390 ? 844 : width === 720 ? 480 : 960 });
    for (const lang of ["en", "zh"]) {
      await page.locator('[data-testid="locale-' + lang + '"]:visible').click();
      await page.evaluate(() => window.scrollTo(0, 0));
      const box = await id("discover-endorse").boundingBox();
      console.log("viewport", width, lang, "button", box?.y);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await expect(id("discover-endorse")).toBeInViewport();
      if (width !== 720) await shot("discover-" + width + "-" + lang);
    }
  }
  await id("discover-endorse").focus();
  await page.keyboard.press("j");
  await expect(id("candidate")).toContainText("demo-801");
  await page.keyboard.press("k");
  await expect(id("candidate")).toContainText("demo-800");
  await page.keyboard.press("Enter");
  await expect(id("undo")).toBeVisible();
  await id("undo").press("Enter");
  await expect(id("undo")).toHaveCount(0);
  await id("mark-later").click();
  await expect(id("candidate")).toContainText("demo-801");
  await page.locator("summary").last().click();
  await id("restore").click();
  await expect(id("candidate")).toContainText("demo-800");
  await id("discover-endorse").click();
  await expect(id("undo")).toBeVisible();
  await page.setViewportSize({ width: 1440, height: 960 });
  await nav("/likes");
  await id("filter-q").fill("demo-800");
  await expect(id("likes-list")).toContainText("demo-800");
  await expect(id("likes-list").locator("li")).toHaveCount(1);
  await shot("research");
  await nav("/mcp");
  await expect(page.getByRole("checkbox")).not.toBeChecked();
  await shot("mcp");
  await nav("/integrations");
  await id("preview").click();
  const event = page.waitForEvent("download");
  await id("download").click();
  const download = await event;
  const snapshot = JSON.parse(fs.readFileSync(await download.path(), "utf8"));
  expect(snapshot.endorsements).toHaveLength(501);
  expect(snapshot.credentials).toBeUndefined();
  await download.delete();
  await page.context().clearCookies();
  await nav("/likes");
  await expect(id("pairing-code")).toBeVisible();
});
