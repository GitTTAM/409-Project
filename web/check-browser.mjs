// Runs against the real Python server and an installed Edge browser.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const server = spawn(process.env.PYTHON || "python3.14", ["-B", "main.py", "--web", "--no-browser", "--port", "0"], {
  cwd: root, stdio: ["ignore", "pipe", "pipe"],
});
let serverOutput = "";
server.stderr.on("data", chunk => { serverOutput += chunk; });
const results = [];
let browser;

try {
  const address = await new Promise((resolveAddress, reject) => {
    const timer = setTimeout(() => reject(new Error("Server did not start: " + serverOutput)), 15000);
    let output = "";
    server.stdout.on("data", chunk => {
      output += chunk;
      const match = output.match(/http:\/\/127\.0\.0\.1:\d+\//);
      if (match) { clearTimeout(timer); resolveAddress(match[0]); }
    });
    server.once("error", error => { clearTimeout(timer); reject(error); });
    server.once("exit", code => {
      clearTimeout(timer);
      reject(new Error(`Server exited (${code}): ${serverOutput}`));
    });
  });
  browser = await chromium.launch({
    headless: true,
    ...(process.env.CFG_BROWSER ? { executablePath: process.env.CFG_BROWSER } : { channel: "msedge" }),
  });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, acceptDownloads: true });
  const errors = [];
  const dialogs = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("dialog", async dialog => { dialogs.push(dialog.message()); await dialog.dismiss(); });
  const input = page.locator("#grammar-input");
  const run = page.locator("#run");

  async function check(name, action) {
    await action();
    results.push("PASS: " + name);
    console.log(results.at(-1));
  }

  async function convert() {
    const response = page.waitForResponse(response => response.url().endsWith("/api/convert"));
    await run.click();
    const data = await (await response).json();
    await page.waitForFunction(() => !document.querySelector("#run").disabled);
    return data;
  }

  async function download(button) {
    const pending = page.waitForEvent("download");
    await page.locator(button).click();
    const file = await pending;
    return { filename: file.suggestedFilename(), text: await readFile(await file.path(), "utf8") };
  }

  await page.goto(address);
  await check("Initial state waits for conversion", async () => {
    assert.equal(await page.locator(".step").count(), 8);
    assert.equal(await page.locator(".step:disabled").count(), 8);
    assert.equal(await page.locator("#step-view").isVisible(), false);
  });

  let matching;
  await check("Three examples convert through the real Python API", async () => {
    for (const key of ["nullable", "tokens", "matching"]) {
      await page.selectOption("#example", key);
      await page.locator("#load-example").click();
      const data = await convert();
      assert.equal(data.complete, true);
      assert.equal(data.snapshots.length, 8);
      assert.equal(await page.locator("#status").innerText(), "CNF checks passed");
      if (key === "matching") matching = data;
    }
  });

  await check("Every step displays the actual rule count", async () => {
    for (let index = 0; index < 8; index++) {
      await page.locator(`.step[data-step="${index}"]`).click();
      assert.equal(await page.locator("#rule-count").innerText(), String(matching.snapshots[index].grammar.rules.length));
      assert.equal(await page.locator("#step-number").innerText(), `STEP ${index + 1} OF 8`);
    }
  });

  await check("Added and removed rules are visible", async () => {
    await page.locator('.step[data-step="1"]').click();
    assert.equal(await page.locator(".rule-row.is-added").count(), 1);
    assert.match(await page.locator("#rules").innerText(), /S_0/);
    await page.locator('.step[data-step="7"]').click();
    assert.ok(await page.locator(".rule-row.is-added").count() > 0);
    await page.locator("#removed-summary").click();
    assert.ok((await page.locator("#removed-rules").innerText()).includes("S → ε"));
  });

  await check("Save CNF always downloads final, even while viewing an earlier step", async () => {
    await page.locator('.step[data-step="1"]').click();
    const file = await download("#save-result");
    assert.equal(file.filename, "final_cnf.cfg");
    assert.equal(file.text, matching.snapshots.at(-1).grammar.text);
  });

  await check("Save input preserves editor text", async () => {
    const file = await download("#save-input");
    assert.equal(file.filename, "my_grammar.cfg");
    assert.equal(file.text, await input.inputValue());
  });

  await page.locator('.step[data-step="7"]').click();
  await page.waitForTimeout(180);
  await page.screenshot({ path: join(root, "sample_runs/browser_workspace.png"), fullPage: true });

  await check("Editing clears results and disables final saving", async () => {
    await input.fill("S -> b");
    assert.equal(await page.locator("#step-view").isVisible(), false);
    assert.equal(await page.locator("#save-result").isDisabled(), true);
    assert.equal(await page.locator(".step:disabled").count(), 8);
  });

  await check("Bad input shows the real line and spacing hint", async () => {
    await input.fill(await readFile(join(root, "examples/practice/ambiguous.cfg"), "utf8"));
    const data = await convert();
    assert.ok(data.error.line > 0);
    assert.match(await page.locator("#input-error").innerText(), /Add spaces/);
    assert.equal(await page.locator("#save-result").isDisabled(), true);
  });

  await check("Markup inside terminal names stays plain text", async () => {
    const token = "<script>alert(1)</script>";
    await input.fill(`V={S}\nSigma={"${token}"}\nStart=S\nS -> "${token}"`);
    const data = await convert();
    assert.equal(data.complete, true);
    assert.ok((await page.locator("#rules").innerText()).includes(token));
    assert.equal(await page.locator("#rules script").count(), 0);
    assert.equal(dialogs.length, 0);
  });

  await check("A late response cannot restore results after an edit", async () => {
    await page.route("**/api/convert", async route => {
      await new Promise(resolveDelay => setTimeout(resolveDelay, 250));
      await route.fulfill({ json: matching }).catch(() => {});
    });
    const pending = page.waitForRequest("**/api/convert");
    await run.click();
    await pending;
    await input.fill("S -> c");
    await page.waitForTimeout(400);
    assert.equal(await page.locator("#step-view").isVisible(), false);
    assert.equal(await page.locator("#save-result").isDisabled(), true);
    await page.unroute("**/api/convert");
  });

  await check("Keyboard shortcut converts and Clear resets", async () => {
    await input.focus();
    const pending = page.waitForResponse("**/api/convert");
    await page.keyboard.press("Control+Enter");
    await pending;
    await page.waitForFunction(() => !document.querySelector("#save-result").disabled);
    await page.locator("#clear").click();
    assert.equal(await input.inputValue(), "");
    assert.equal(await page.locator("#step-view").isVisible(), false);
  });

  await check("Mobile layout fits without page-wide overflow", async () => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.locator("#load-example").click();
    await convert();
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    const selected = await page.locator('[aria-current="step"]').boundingBox();
    assert.ok(selected.x >= 0 && selected.x + selected.width <= 390);
    await page.waitForTimeout(180);
    await page.screenshot({ path: join(root, "sample_runs/browser_mobile.png"), fullPage: true });
  });

  assert.deepEqual(errors, []);
  const report = ["Command: npm --prefix web run test:browser", `Node: ${process.version}`, `Browser: Microsoft Edge ${browser.version()}`, "", ...results, "", `${results.length} browser checks passed.`, "The test used the real local Python converter, with one delayed-response case for stale-state handling.", ""].join("\n");
  await writeFile(join(root, "sample_runs/browser_tests.txt"), report);
  console.log(`${results.length} browser checks passed.`);
} finally {
  if (browser) await browser.close();
  server.kill();
}
