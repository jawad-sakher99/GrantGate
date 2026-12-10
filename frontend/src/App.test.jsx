// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, test, vi } from "vitest";

import App from "./App.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const renderApp = () =>
  render(
    <MemoryRouter>
      <App />
    </MemoryRouter>,
  );

test("shows the sign-in link without a session", async () => {
  vi.stubGlobal("fetch", async () => ({ status: 401, ok: false }));
  renderApp();
  const link = await screen.findByRole("link", { name: "Sign in" });
  expect(link.getAttribute("href")).toBe("/oidc/authenticate/");
});

test("shows the role and department of the signed-in user", async () => {
  const me = { full_name: "Officer1", role: "officer", department: { name: "Department 01" } };
  vi.stubGlobal("fetch", async (url) => ({
    status: 200,
    ok: true,
    json: async () => (url === "/api/me" ? me : []),
  }));
  renderApp();
  expect(await screen.findByText(/officer · Department 01/)).toBeTruthy();
});
