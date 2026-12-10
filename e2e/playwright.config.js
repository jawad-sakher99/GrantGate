import { defineConfig, devices } from "@playwright/test";

import { env } from "./tests/helpers.js";

export default defineConfig({
  testDir: "tests",
  workers: 1, // the tests share one database
  timeout: 120_000,
  // A cold WebKit on a shared CI runner can take more than the default 5 s to show a saved record.
  expect: { timeout: 15_000 },
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: env.BASE_URL,
    ignoreHTTPSErrors: true,
    trace: "retain-on-failure",
  },
  projects: [
    { name: "chromium", use: devices["Desktop Chrome"] },
    { name: "firefox", use: devices["Desktop Firefox"] },
    { name: "webkit", use: devices["Desktop Safari"] },
  ],
});
