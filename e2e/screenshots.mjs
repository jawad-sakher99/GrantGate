// Usage: node screenshots.mjs <output folder>   (the stack must be running and seeded)
import { mkdirSync } from "node:fs";

import { chromium } from "@playwright/test";

import { env } from "./tests/helpers.js";

const out = process.argv[2];
if (!out) throw new Error("Give an output folder.");
mkdirSync(out, { recursive: true });

const browser = await chromium.launch();

async function session(username) {
  const context = await browser.newContext({
    baseURL: env.BASE_URL,
    viewport: { width: 1280, height: 800 },
  });
  const page = await context.newPage();
  await page.goto("/");
  if (username) {
    await page.getByRole("link", { name: "Sign in" }).click();
    await page.locator("#username").fill(username);
    await page.locator("#password").fill(env.SEED_PASSWORD);
    await page.locator("#kc-login").click();
    await page.getByRole("button", { name: "Sign out" }).waitFor();
  }
  return page;
}

async function shot(page, name) {
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(400);
  // A viewport as tall as the page, so the sticky sidebar fills the whole picture.
  const height = await page.evaluate(() => document.documentElement.scrollHeight);
  await page.setViewportSize({ width: 1280, height: Math.min(Math.max(height, 800), 6000) });
  await page.screenshot({ path: `${out}/${name}.png`, fullPage: true });
  console.log("saved", name);
}

const json = async (page, path) => (await page.request.get(`/api/${path}`)).json();

await shot(await session(null), "01-sign-in");

const officer = await session("officer1");
await shot(officer, "02-officer-calls");
const calls = await json(officer, "calls");
const open = calls.find((c) => c.title === "Seed call: open");
await officer.goto(`/calls/${open.id}`);
await officer.getByRole("article").first().waitFor();
await shot(officer, "03-officer-call-proposals");
const proposals = await json(officer, `calls/${open.id}/proposals`);
const review = proposals.find((p) => p.state === "under_review");
const card = officer.getByRole("article").filter({ hasText: review.title }).first();
await card.getByRole("button", { name: "Reviewers", exact: true }).click();
await card.getByRole("table").waitFor();
await card.scrollIntoViewIfNeeded();
await shot(officer, "04-officer-assign-reviewers");

const researcher = await session("researcher200");
await shot(researcher, "05-researcher-calls");
await researcher.goto(`/calls/${open.id}/submit`);
await researcher.getByRole("button", { name: "Submit proposal" }).waitFor();
await shot(researcher, "06-submit-proposal");
await researcher.goto("/proposals");
await shot(researcher, "07-my-proposals");

let reviewerName;
for (const p of proposals.filter((x) => x.state === "under_review")) {
  const data = await json(officer, `proposals/${p.id}/candidates`);
  const waiting = data.assignments.find((a) => a.status === "assigned");
  if (waiting) {
    reviewerName = waiting.reviewer.toLowerCase();
    break;
  }
}
const reviewer = await session(reviewerName);
await reviewer.goto("/reviews");
await reviewer.getByRole("listitem").first().waitFor();
await shot(reviewer, "08-my-reviews");
await reviewer.getByRole("listitem").first().getByRole("link").click();
await reviewer.getByLabel("Comment").waitFor();
await shot(reviewer, "09-review-form");

const dean = await session("dean1");
const ready = calls.find((c) => c.title === "Seed call: ready to decide");
await dean.goto("/");
await shot(dean, "10-dean-calls");
await dean.goto(`/calls/${ready.id}/decision`);
await dean.getByRole("heading", { level: 1 }).waitFor();
await dean.waitForTimeout(500);
const state = await json(dean, `calls/${ready.id}/decision`);
await shot(dean, state.decided ? "12-decision-decided" : "11-decision");

const awarded = (await json(dean, `calls/${ready.id}/proposals`)).find((p) => p.state === "awarded");
if (awarded) {
  const pi = await session(awarded.pi.full_name.toLowerCase());
  await pi.goto(`/proposals/${awarded.id}/reviews`);
  await pi.getByRole("heading", { name: "Review 1" }).waitFor();
  await shot(pi, "13-pi-results");
}

const admin = await session("admin1");
await admin.goto("/departments");
await shot(admin, "14-departments");

await browser.close();
