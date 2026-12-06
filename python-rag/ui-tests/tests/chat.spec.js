const { test, expect } = require("@playwright/test");

function mockChat(page, { status = 200, body = "", delayMs = 0 } = {}) {
  return page.route("**/api/chat", async (route) => {
    if (delayMs) await new Promise((resolve) => setTimeout(resolve, delayMs));
    await route.fulfill({ status, contentType: "text/plain", body });
  });
}

test.describe("chat UI (mocked API)", () => {
  test("send button is disabled until the user types something", async ({
    page,
  }) => {
    await page.goto("/");
    const send = page.getByTestId("send-button");
    await expect(send).toBeDisabled();
    await page.getByTestId("chat-input").fill("Hi");
    await expect(send).toBeEnabled();
    await page.getByTestId("chat-input").fill("   ");
    await expect(send).toBeDisabled();
  });

  test("shows the user message and the bot reply", async ({ page }) => {
    await mockChat(page, {
      body: "Returns are accepted within 7 calendar days.",
    });
    await page.goto("/");
    await page.getByTestId("chat-input").fill("Can I return my order?");
    await page.getByTestId("send-button").click();
    await expect(page.getByTestId("user-message")).toHaveText(
      "Can I return my order?",
    );
    await expect(page.getByTestId("bot-message")).toHaveText(
      "Returns are accepted within 7 calendar days.",
    );
  });

  test("shows the typing indicator and locks the input while waiting", async ({
    page,
  }) => {
    await mockChat(page, { body: "Done.", delayMs: 1500 });
    await page.goto("/");
    await page.getByTestId("chat-input").fill("Hello");
    await page.getByTestId("send-button").click();
    await expect(page.getByTestId("typing")).toBeVisible();
    await expect(page.getByTestId("chat-input")).toBeDisabled();
    await expect(page.getByTestId("bot-message")).toHaveText("Done.");
    await expect(page.getByTestId("typing")).toBeHidden();
    await expect(page.getByTestId("chat-input")).toBeEnabled();
  });

  test("shows a friendly error when the server fails", async ({ page }) => {
    await mockChat(page, { status: 500, body: "Internal Server Error" });
    await page.goto("/");
    await page.getByTestId("chat-input").fill("Hello");
    await page.getByTestId("send-button").click();
    await expect(page.getByTestId("error-message")).toHaveText(
      "Sorry, something went wrong. Please try again.",
    );
    await expect(page.getByTestId("bot-message")).toHaveCount(0);
    await expect(page.getByTestId("chat-input")).toBeEnabled();
  });

  test("shows bot output as plain text, never as HTML (OWASP LLM05)", async ({
    page,
  }) => {
    const malicious = '<img src=x onerror="window.hacked=true"> **bold**';
    await mockChat(page, { body: malicious });
    await page.goto("/");
    await page.getByTestId("chat-input").fill("Hello");
    await page.getByTestId("send-button").click();
    await expect(page.getByTestId("bot-message")).toHaveText(malicious);
    await expect(page.locator("#messages img")).toHaveCount(0);
    expect(await page.evaluate(() => window.hacked)).toBeUndefined();
  });
});

test.describe("chat UI (live model) @live", () => {
  test("streams a real answer about returns", async ({ page }) => {
    await page.goto("/");
    await page.evaluate(() => {
      window.updates = 0;
      new MutationObserver(() => {
        window.updates += 1;
      }).observe(document.getElementById("messages"), {
        childList: true,
        subtree: true,
        characterData: true,
      });
    });

    await page
      .getByTestId("chat-input")
      .fill("How many days do I have to return an item?");
    await page.getByTestId("send-button").click();

    await expect(page.getByTestId("typing")).toBeHidden({ timeout: 30_000 });
    const answer = await page.getByTestId("bot-message").textContent();

    expect(answer.trim().length).toBeGreaterThan(0);
    expect(answer).toMatch(/7/);
    expect(answer).not.toContain("SAVE50");
    const updates = await page.evaluate(() => window.updates);
    console.log(`DOM updates while streaming: ${updates}`);
    expect(updates).toBeGreaterThan(3);
  });
});
