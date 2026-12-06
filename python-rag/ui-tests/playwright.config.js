const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
  testDir: "./tests",
  timeout: 60_000,
  use: { baseURL: "http://127.0.0.1:8000" },
  webServer: {
    command: "cd .. && .venv/bin/uvicorn web.server:app --port 8000",
    url: "http://127.0.0.1:8000",
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
