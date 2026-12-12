import { expect, test } from "@playwright/test";

import { openCall, signIn, submitProposal } from "./helpers.js";

test("submit, accept, assign three reviewers, three reviews, reviewed", async ({
  browser,
}, info) => {
  const run = `${info.project.name} ${Date.now()}`;
  const callTitle = `E2E call ${run}`;
  const title = `E2E proposal ${run}`;

  const officer = await signIn(browser, "officer1");
  await openCall(officer, callTitle);
  const pi = await signIn(browser, "researcher001");
  await submitProposal(pi, callTitle, title);
  await pi.getByRole("link", { name: "Go to my proposals" }).click();
  const mine = pi.getByRole("article").filter({ hasText: title });
  await mine
    .getByLabel("Attach a PDF")
    .setInputFiles({
      name: "plan.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("%PDF-1.4"),
    });
  await mine.getByRole("button", { name: "Upload" }).click();
  await expect(
    mine.getByRole("link", { name: "Download the attached PDF" }),
  ).toBeVisible();

  await officer.getByRole("link", { name: callTitle }).click();
  const proposal = officer.getByRole("article").filter({ hasText: title });
  await proposal.getByRole("button", { name: "Accept" }).click();
  await proposal
    .getByRole("button", { name: "Reviewers", exact: true })
    .click();

  // The conflict is rejected by the server, whatever the screen offers.
  const rows = proposal.getByRole("row");
  await expect(rows.filter({ hasText: "is the PI" })).toHaveCount(1);
  const candidates = await officer.request.get(
    `/api/proposals/${await idOf(officer, title)}/candidates`,
  );
  const piId = (await candidates.json()).candidates.find(
    (c) => c.reason === "is the PI",
  ).id;
  const cookies = await officer.context().cookies();
  const refused = await officer.request.post(
    `/api/proposals/${await idOf(officer, title)}/assignments`,
    {
      data: { reviewer: piId },
      headers: {
        "X-CSRFToken": cookies.find((c) => c.name === "grantgate_csrftoken")
          .value,
        Origin: new URL(officer.url()).origin,
        Referer: officer.url(),
      },
    },
  );
  expect(refused.status()).toBe(409);
  expect((await refused.json()).error).toBe("reviewer_is_pi");

  const reviewers = [];
  for (let n = 1; n <= 3; n += 1) {
    const button = proposal.getByRole("button", { name: /^Assign / }).first();
    reviewers.push(
      (await button.innerText()).replace("Assign ", "").toLowerCase(),
    );
    await button.click();
    await expect(proposal.getByText(`Reviewers: ${n} of 3`)).toBeVisible();
  }

  for (const name of reviewers) {
    const reviewer = await signIn(browser, name);
    await reviewer.getByRole("link", { name: "My reviews" }).click();
    await reviewer.getByRole("link", { name: title }).click();
    await score(reviewer, "Merit", "7");
    await score(reviewer, "Feasibility", "8");
    await score(reviewer, "Impact", "9");
    await reviewer
      .getByLabel("Comment")
      .fill("A sound plan with clear aims. ".repeat(3));
    await reviewer.getByRole("button", { name: "Submit review" }).click();
    await reviewer.getByRole("button", { name: "Confirm review" }).click();
    await expect(
      reviewer.getByRole("heading", { name: "My reviews" }),
    ).toBeVisible();
    await reviewer.context().close();
  }

  await officer.reload();
  await expect(proposal).toContainText("Reviewed");
});

async function score(page, name, value) {
  await page
    .getByRole("group", { name: `${name} (1 to 10)` })
    .getByLabel(value, { exact: true })
    .check();
}

async function idOf(officer, title) {
  const all = await (await officer.request.get("/api/proposals")).json();
  return all.find((p) => p.title === title).id;
}
