// Language switch check. Only the frontend server is required; every API call
// is fulfilled locally.
const { chromium } = require("playwright");
const { expect } = require("playwright/test");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");

const FIXTURE_PATH = path.resolve(__dirname, "fixtures/iv_scanner_grouped_report.json");
const REPORT_ID = "iv-scanner-fixture-pairs.json";
const PROFILE_SOURCE = `class Demo(Profile):
    id = 'demo'
    name = 'Demo'

    def build(self):
        call = self.call('open_1n')
        call.when = ''
        call.bid = '1N'
        call.meaning.action = 'opening'
`;
const EXPLANATION = {
  public_meaning: { meaning: { action_type: "opening", target_suit: "N" }, origin: {} },
  axioms: { obligations: [], errors: [] }, diagnostics: [],
};
const SIMULATION = {
  status: "blocked", auction: "1NP", calls: ["1N", "P"],
  records: [{ seat: "n", call: "1N", explanation: EXPLANATION }, { seat: "e", call: "P", explanation: null }],
  blocked: { seat: "s", axioms: null, diagnostics: [
    "No authored call matches this hand and auction in the current profile. This branch is not implemented or the hand needs an unsupported alternative; no fallback call was made."] },
};

async function openPage(browser, fixture, locale, errors) {
  const context = await browser.newContext({ locale, viewport: { width: 1500, height: 1000 } });
  const page = await context.newPage();
  page.on("pageerror", (error) => errors.push(error.message));
  await page.route("http://127.0.0.1:8765/**", async (route) => {
    const { pathname } = new URL(route.request().url());
    const respond = (json) => route.fulfill({ json });
    if (pathname === "/api/profiles") return respond({ profiles: [{ id: "daqiush_2over1", name: "Daqiush 2Over1" }] });
    if (pathname.endsWith("/files")) return respond({ files: [{ path: "profile.bsl.py", name: "profile.bsl.py" }] });
    if (pathname.endsWith("/file")) return respond({ content: PROFILE_SOURCE });
    if (pathname === "/api/simulate") return respond(SIMULATION);
    if (pathname === "/api/scanner/reports") {
      return respond({ reports: [{ id: REPORT_ID, profile: { id: "daqiush_2over1" }, summary: fixture.summary }] });
    }
    if (pathname === `/api/scanner/reports/${REPORT_ID}`) return respond(fixture);
    if (pathname === "/api/scanner/runs/current") return respond({ run: null });
    return route.fulfill({ status: 404, json: { error: "not_found" } });
  });
  await page.goto("http://127.0.0.1:5173/");
  return page;
}

// Text and labels with two or more consecutive English words are almost always
// untranslated prose; single words are calls, file names and bridge shorthand.
async function untranslated(page) {
  return page.evaluate(() => {
    const found = new Set();
    const prose = /[A-Za-z]{2,}[,;:]? [a-z]{2,}/;
    const inspect = (text) => { if (text && prose.test(text)) found.add(text.trim()); };
    const walker = document.createTreeWalker(document.getElementById("root"),
      NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT,
      (node) => (node.nodeType === Node.ELEMENT_NODE && node.matches(".source-block-editor textarea, .editor-codebox")
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT));
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.nodeType === Node.TEXT_NODE) inspect(node.data);
      else for (const name of ["aria-label", "placeholder", "title"]) inspect(node.getAttribute(name));
    }
    return [...found];
  });
}

(async () => {
  const fixture = JSON.parse(await fs.readFile(FIXTURE_PATH, "utf8"));
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  try {
    const page = await openPage(browser, fixture, "en-US", errors);
    await expect(page.getByRole("button", { name: "Random deal", exact: true })).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("lang", "en");

    const north = page.locator(".north .suit-input").first();
    await north.fill("AQ");
    await expect(page.locator(".north .hand-validation")).toContainText("currently 12");
    await page.getByRole("button", { name: "中文" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "zh-CN");
    await expect(page.locator(".north .hand-validation")).toContainText("目前 12 张");
    await expect(north).toHaveValue("AQ");
    await north.fill("AQ7");
    await expect(page.locator(".deal-health")).toHaveText("52 张 · 牌局有效");
    console.log("PASS: switching keeps the current deal and translates existing validation messages");

    await page.getByRole("button", { name: "显示完整进程" }).click();
    await expect(page.locator(".auction-blocked")).toContainText("当前体系中没有适合这手牌和这条进程的叫品");
    await expect(page.locator(".statusbar")).toHaveText("TD · 南。请查看叫牌诊断。");
    await page.locator(".auction-call-card:not(.empty)").first().click();
    await expect(page.locator(".auction-tooltip")).toContainText("含义：开叫, 无将");
    await page.getByLabel("训练模式").selectOption("response");
    await page.getByRole("button", { name: "显示分析工具" }).click();
    assert.deepEqual(await untranslated(page), []);
    if (process.env.LANGUAGE_SCREENSHOT_DIR) await page.screenshot({ path: path.join(process.env.LANGUAGE_SCREENSHOT_DIR, "table-zh.png") });

    await page.getByRole("button", { name: "IV 扫描器" }).click();
    await expect(page.locator(".iv-category-block > span").first()).toHaveText("01 / 裁 / TD");
    for (const view of ["进程 · 树", "进程 · 发现", "进程 · 总览", "格子 · 发现", "格子 · 总览"]) {
      await page.getByRole("button", { name: view }).click();
      assert.deepEqual(await untranslated(page), [], view);
      if (process.env.LANGUAGE_SCREENSHOT_DIR) await page.screenshot({ path: path.join(process.env.LANGUAGE_SCREENSHOT_DIR, `scanner-${view}.png`) });
    }

    await page.getByRole("button", { name: "体系编辑器" }).click();
    await expect(page.locator(".call-edit-card")).toHaveCount(1);
    await page.locator(".call-summary").click();
    await page.locator(".mini-action").first().click();
    assert.deepEqual(await untranslated(page), []);
    if (process.env.LANGUAGE_SCREENSHOT_DIR) await page.screenshot({ path: path.join(process.env.LANGUAGE_SCREENSHOT_DIR, "editor-zh.png") });
    console.log("PASS: Table, IV Scanner and System Editor have no untranslated prose");

    await page.reload();
    await expect(page.getByRole("button", { name: "随机发牌", exact: true })).toBeVisible();
    await page.getByTitle("收起侧栏").click();
    await page.getByRole("button", { name: "English" }).click();
    await expect(page.getByRole("button", { name: "Random deal", exact: true })).toBeVisible();
    await page.reload();
    await expect(page.getByRole("button", { name: "Random deal", exact: true })).toBeVisible();
    console.log("PASS: the choice survives a reload and the collapsed sidebar can switch back");

    const chinese = await openPage(browser, fixture, "zh-CN", errors);
    await expect(chinese.getByRole("button", { name: "随机发牌", exact: true })).toBeVisible();
    assert.deepEqual(errors, []);
    console.log("PASS: a Chinese browser starts in Chinese");
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
