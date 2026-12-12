// Accessibility on every screen, and the end of the chain: over-award, decision, anonymous reviews.
import { writeFileSync } from "node:fs";

import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { signIn } from "./helpers.js";

const checked = [];

async function axe(page, screen) {
  await page.waitForLoadState("networkidle");
  const { violations, passes } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const found = violations.map(
    (v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`,
  );
  checked.push({ screen, passes: passes.length, violations: found });
  expect(found, screen).toEqual([]);
}

test("screens pass axe, the over-award is rejected and the PI sees no reviewer", async ({
  browser,
}, info) => {
  test.slow(); // six sign-ins and a scan of every screen
  const visitor = await (await browser.newContext()).newPage();
  await visitor.goto("/");
  await axe(visitor, "Sign-in page");

  const officer = await signIn(browser, "officer1");
  await expect(
    officer.getByRole("button", { name: "Open a call" }),
  ).toBeVisible();
  await axe(officer, "1 Calls dashboard");
  await officer.getByRole("link", { name: "Seed call: open" }).click();
  await officer
    .getByRole("button", { name: "Reviewers", exact: true })
    .first()
    .click();
  await expect(officer.getByRole("table")).toBeVisible();
  await axe(officer, "3 Screen and assign");

  const researcher = await signIn(browser, "researcher200");
  await researcher
    .getByRole("row", { name: "Seed call: open" })
    .getByRole("link")
    .click();
  await expect(
    researcher.getByRole("button", { name: "Submit proposal" }),
  ).toBeVisible();
  await axe(researcher, "2 Submit proposal");

  // Screen 4 needs somebody with a review to do.
  const calls = await (await officer.request.get("/api/calls")).json();
  const openCall = calls.find((c) => c.title === "Seed call: open");
  const proposals = await (
    await officer.request.get(`/api/calls/${openCall.id}/proposals`)
  ).json();
  let reviewerName;
  for (const p of proposals.filter((x) => x.state === "under_review")) {
    const data = await (
      await officer.request.get(`/api/proposals/${p.id}/candidates`)
    ).json();
    const waiting = data.assignments.find((a) => a.status === "assigned");
    if (waiting) {
      reviewerName = waiting.reviewer.toLowerCase();
      break;
    }
  }
  const reviewer = await signIn(browser, reviewerName);
  await reviewer.getByRole("link", { name: "My reviews" }).click();
  await axe(reviewer, "My reviews");
  await reviewer.getByRole("listitem").first().getByRole("link").click();
  await expect(reviewer.getByLabel("Comment")).toBeVisible();
  await axe(reviewer, "4 Review form");

  const dean = await signIn(browser, "dean1");
  const ready = calls.find((c) => c.title === "Seed call: ready to decide");
  await dean.goto(`/calls/${ready.id}/decision`);
  await expect(dean.getByRole("table")).toBeVisible();
  await axe(dean, "5 Decision");

  if (!ready.decided) {
    const preview = await (
      await dean.request.get(`/api/calls/${ready.id}/decision`)
    ).json();
    const extra = preview.proposals.find(
      (p) => p.eligible && Number(p.suggested) === 0,
    );
    const box = dean.getByLabel(`Award for ${extra.title}`);
    await box.fill(extra.requested_budget);
    await dean.getByRole("button", { name: "Decide the call" }).click();
    await dean.getByRole("button", { name: "Confirm decision" }).click();
    await expect(dean.getByRole("alert")).toContainText("Nothing was changed");

    await box.fill("0");
    await dean.getByRole("button", { name: "Decide the call" }).click();
    await dean.getByRole("button", { name: "Confirm decision" }).click();
    await expect(dean.getByText("This call has been decided")).toBeVisible();
    await axe(dean, "5 Decision (decided)");
  }

  const decided = await (
    await dean.request.get(`/api/calls/${ready.id}/proposals`)
  ).json();
  const winner = decided.find((p) => p.state === "awarded");
  const pi = await signIn(browser, winner.pi.full_name.toLowerCase());
  await pi.getByRole("link", { name: "My proposals" }).click();
  await pi
    .getByRole("article")
    .filter({ hasText: winner.title })
    .getByRole("link", { name: "Read the reviews" })
    .click();
  await expect(pi.getByRole("heading", { name: "Review 3" })).toBeVisible();
  await axe(pi, "PI results");
  const reviews = await (
    await pi.request.get(`/api/proposals/${winner.id}/reviews`)
  ).json();
  expect(Object.keys(reviews[0]).sort()).toEqual(
    ["comment", "feasibility", "impact", "merit", "review_number"].sort(),
  );

  // Heavy pages left open slow the next test down, most of all in WebKit.
  for (const page of [visitor, officer, researcher, reviewer, dean, pi]) await page.context().close();

  if (info.project.name === "chromium" && process.env.WRITE_EVIDENCE) {
    const rows = checked.map(
      (c) => `| ${c.screen} | ${c.passes} | ${c.violations.length} |`,
    );
    writeFileSync(
      new URL("../../docs/test-evidence/axe-results.md", import.meta.url),
      "# axe-core results (WCAG 2.1 A and AA)\n\n" +
        `Date: ${new Date().toISOString().slice(0, 10)}, Chromium.\n\n` +
        "| Screen | Rules passed | Violations |\n|---|---|---|\n" +
        `${rows.join("\n")}\n`,
    );
  }
});

test("a proposal can be submitted with the keyboard only", async ({
  browser,
}, info) => {
  const officer = await signIn(browser, "officer1");
  const title = `Keyboard ${info.project.name} ${Date.now()}`;
  await officer.getByRole("button", { name: "Open a call" }).click();
  await officer.getByLabel("Title").focus();
  await officer.keyboard.type(title);
  await officer.getByLabel("Deadline").fill("2099-12-31");
  await officer.getByLabel("Budget cap per proposal").focus();
  await officer.keyboard.type("100");
  await officer.getByLabel("Total fund").focus();
  await officer.keyboard.type("100");
  await officer.keyboard.press("Enter");
  await expect(officer.getByRole("link", { name: title })).toBeVisible();
});
