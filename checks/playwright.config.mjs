import { defineConfig, devices } from "@playwright/test";

const PORT = 8317, python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
export default defineConfig({
  testDir: "browser", timeout: 90_000, expect: { timeout: 20_000 }, retries: 0, workers: process.env.CI ? 2 : 1, forbidOnly: true,
  reporter: [["list"]], use: { baseURL: `http://127.0.0.1:${PORT}/` },
  webServer: { command: `${python} ../scripts/observatory/serve.py --port ${PORT} --no-browser`, url: `http://127.0.0.1:${PORT}/index.html`, reuseExistingServer: false, stderr: "ignore", timeout: 60_000 },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1366, height: 768 } } },
    { name: "firefox", use: { ...devices["Desktop Firefox"], viewport: { width: 1366, height: 768 } } },
    { name: "phone", use: { ...devices["Pixel 7"], viewport: { width: 390, height: 844 } } },
  ],
});
