// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, test, vi } from "vitest";

import { ToastProvider } from "../components";
import { ReviewForm } from "./Reviews.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("a review past its due date cannot be submitted and says why", async () => {
  const task = {
    id: 1,
    proposal: 2,
    proposal_title: "P",
    abstract: "A",
    requested_budget: "10.00",
    due_date: "2020-01-01",
    status: "overdue",
    comment: "",
  };
  vi.stubGlobal("fetch", async () => ({ ok: true, json: async () => task }));
  render(
    <MemoryRouter initialEntries={["/reviews/1"]}>
      <ToastProvider>
        <Routes>
          <Route path="/reviews/:id" element={<ReviewForm />} />
        </Routes>
      </ToastProvider>
    </MemoryRouter>,
  );
  expect((await screen.findByRole("button", { name: "Submit review" })).disabled).toBe(true);
  expect(screen.getByText("The due date has passed")).toBeTruthy();
});
