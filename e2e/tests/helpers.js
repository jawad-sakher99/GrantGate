import { existsSync, readFileSync } from "node:fs";

import { expect } from "@playwright/test";

const file = new URL("../../.env", import.meta.url);
const fromFile = existsSync(file)
  ? Object.fromEntries(
      readFileSync(file, "utf8")
        .split(/\r?\n/)
        .filter((line) => line.includes("=") && !line.startsWith("#"))
        .map((line) => [
          line.slice(0, line.indexOf("=")),
          line.slice(line.indexOf("=") + 1),
        ]),
    )
  : {};

export const env = {
  SEED_PASSWORD: process.env.SEED_PASSWORD ?? fromFile.SEED_PASSWORD,
  BASE_URL:
    process.env.BASE_URL ?? `http://localhost:${fromFile.WEB_PORT ?? 15173}`,
};

// A new browser context per person, so sessions never mix.
export async function signIn(browser, username) {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto("/");
  await page.getByRole("link", { name: "Sign in" }).click();
  await page.locator("#username").fill(username);
  await page.locator("#password").fill(env.SEED_PASSWORD);
  await page.locator("#kc-login").click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
  return page;
}

export async function openCall(
  officer,
  title,
  { cap = "1000", fund = "5000" } = {},
) {
  await officer.getByRole("button", { name: "Open a call" }).click();
  await officer.getByLabel("Title").fill(title);
  await officer.getByLabel("Deadline").fill("2099-12-31");
  await officer.getByLabel("Budget cap per proposal").fill(cap);
  await officer.getByLabel("Total fund").fill(fund);
  await officer.getByRole("button", { name: "Open call" }).click();
  await expect(officer.getByRole("link", { name: title })).toBeVisible();
}

export async function submitProposal(pi, callTitle, title, budget = "900") {
  await pi.goto("/");
  await pi.getByRole("row", { name: callTitle }).getByRole("link").click();
  await pi.getByLabel("Title").fill(title);
  await pi
    .getByLabel("Abstract")
    .fill("An invented abstract for the end-to-end test.");
  await pi.getByLabel("Requested budget").fill(budget);
  await pi.getByRole("button", { name: "Submit proposal" }).click();
  await expect(pi.getByRole("heading", { name: title })).toBeVisible();
}
