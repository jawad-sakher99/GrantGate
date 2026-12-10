// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, test, vi } from "vitest";

import { NewProposal } from "./ProposalForm.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("limits the picker and shows the server's rejection", async () => {
  const call = { title: "C", deadline: "2030-01-01", budget_cap: "10.00", max_coinvestigators: 1 };
  const people = [
    { id: 1, full_name: "Ann", department: "D1" },
    { id: 2, full_name: "Bob", department: "D2" },
  ];
  vi.stubGlobal("fetch", async (url, options) => {
    if (options) return { ok: false, json: async () => ({ message: "Over the cap." }) };
    return { ok: true, json: async () => (url === "/api/researchers" ? people : call) };
  });
  render(
    <MemoryRouter initialEntries={["/calls/1/submit"]}>
      <Routes>
        <Route path="/calls/:callId/submit" element={<NewProposal />} />
      </Routes>
    </MemoryRouter>,
  );

  fireEvent.click(await screen.findByRole("checkbox", { name: /Ann/ }));
  expect(screen.getByRole("checkbox", { name: /Bob/ }).disabled).toBe(true);

  fireEvent.submit(screen.getByRole("button", { name: "Submit proposal" }).closest("form"));
  expect((await screen.findByRole("alert")).textContent).toBe("Over the cap.");
});
