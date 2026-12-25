import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import test, { afterEach } from "node:test";

import { completeOpponents, validateDeal } from "../src/lib/deal.js";
import { detectLanguage, getLanguage, setLanguage, t, translateMessage } from "../src/lib/i18n.js";
import { MESSAGES, UI } from "../src/lib/zh.js";

const SOURCE_ROOT = new URL("../src/", import.meta.url);
const placeholders = (text) => (text.match(/\{\w+\}/g) || []).sort();

afterEach(() => setLanguage("en"));

test("a saved choice wins, then the browser language, then English", () => {
  assert.equal(detectLanguage("en", "zh-CN"), "en");
  assert.equal(detectLanguage("zh", "en-US"), "zh");
  assert.equal(detectLanguage(null, "zh-CN"), "zh");
  assert.equal(detectLanguage(null, "zh"), "zh");
  assert.equal(detectLanguage("fr", "de-DE"), "en");
  assert.equal(detectLanguage(null, undefined), "en");
});

test("unknown languages are ignored", () => {
  setLanguage("zh");
  setLanguage("fr");
  assert.equal(getLanguage(), "zh");
});

test("t fills placeholders in both languages and falls back to English", () => {
  setLanguage("en");
  assert.equal(t("{count} cards", { count: 13 }), "13 cards");
  setLanguage("zh");
  assert.equal(t("{count} cards", { count: 13 }), "13 张");
  assert.equal(t("Not in the catalogue {count}", { count: 2 }), "Not in the catalogue 2");
  assert.equal(t("constructor"), "constructor");
});

test("every literal passed to t has a Chinese entry", () => {
  const missing = [];
  const files = readdirSync(SOURCE_ROOT, { recursive: true }).filter((name) => name.endsWith(".js"));
  let found = 0;
  for (const file of files) {
    const source = readFileSync(new URL(file.replaceAll("\\", "/"), SOURCE_ROOT), "utf8");
    for (const [, literal] of source.matchAll(/\bt\(\s*("(?:[^"\\]|\\.)*")/g)) {
      found += 1;
      const key = JSON.parse(literal);
      if (!Object.hasOwn(UI, key)) missing.push(`${file}: ${key}`);
    }
  }
  assert.ok(found > 250, `expected the scan to see the interface text, saw ${found}`);
  assert.deepEqual(missing, []);
});

test("translations keep exactly the placeholders of their source", () => {
  for (const [source, target] of [...Object.entries(UI), ...Object.entries(MESSAGES)]) {
    assert.deepEqual(placeholders(target), placeholders(source), source);
  }
});

test("finished messages translate, including nested errors", () => {
  const nested = "Backend unavailable: Backend is not running. Start gible.cmd (or python gible.py) and keep that window open.";
  assert.equal(translateMessage(nested), nested);
  setLanguage("zh");
  assert.match(translateMessage(nested), /^后端不可用：后端没有运行。/);
  assert.equal(translateMessage("TD · North. Review the auction diagnostics."), "TD · 北。请查看叫牌诊断。");
  assert.equal(translateMessage("Loaded gadgets/a.b/gadget.bsl.py"), "已载入 gadgets/a.b/gadget.bsl.py");
  assert.equal(translateMessage("Something new from the engine"), "Something new from the engine");
  assert.equal(translateMessage(undefined), undefined);
});

test("deal validation stays English internally and is translated for display", () => {
  setLanguage("zh");
  const hand = { S: "AKQJT98765432", H: "", D: "", C: "" };
  const deal = { n: hand, s: { ...hand, S: "AZ" }, e: hand, w: hand };
  const result = validateDeal(deal);
  assert.throws(() => completeOpponents(deal), /Invalid rank/);
  const shown = result.hands.s.errors.map((message) => translateMessage(message));
  assert.ok(shown.includes("应有 13 张，目前 1 张。"));
  assert.ok(shown.includes("♠A 也出现在北、东、西家。"));
  assert.ok(shown.every((message) => /[\u4e00-\u9fff]/.test(message)), shown.join("\n"));
});
