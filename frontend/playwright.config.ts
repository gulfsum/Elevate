import { defineConfig, devices } from "@playwright/test";

// Requires the API on :8000 (LLM_PROVIDER=mock PAYMENTS_PROVIDER=mock) and the web app on :3000.
// PW_CHROME_PATH lets CI or sandboxed machines use an installed Chrome instead of downloading one.
const launchOptions = process.env.PW_CHROME_PATH ? { executablePath: process.env.PW_CHROME_PATH } : {};

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  use: { baseURL: process.env.E2E_BASE_URL || "http://localhost:3000", screenshot: "only-on-failure", launchOptions },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], launchOptions } },
    { name: "mobile", use: { ...devices["Pixel 7"], launchOptions } },
  ],
});
