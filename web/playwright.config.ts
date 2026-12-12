import { defineConfig } from "@playwright/test";

const BASE_URL = process.env.BASE_URL ?? "http://localhost:3000";

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  use: { baseURL: BASE_URL, locale: "es-PE" },
  projects: [
    { name: "local", testIgnore: /prod\.spec/ },
    { name: "prod", testMatch: /prod\.spec/, timeout: 240_000 },
  ],
  webServer: process.env.BASE_URL
    ? undefined
    : { command: "npm run dev", url: BASE_URL, reuseExistingServer: true, timeout: 120_000 },
});
