import { MESSAGES, UI } from "./zh.js";

// English source text doubles as the lookup key, so English needs no catalogue
// and a missing Chinese entry falls back to readable English.
export const LANGUAGES = [
  { id: "en", label: "English", short: "EN" },
  { id: "zh", label: "中文", short: "中" },
];
const STORAGE_KEY = "gible.language";
const MAX_NESTING = 3;

const hasEntry = (catalogue, key) => Object.hasOwn(catalogue, key);
const patterns = Object.entries(MESSAGES)
  .filter(([source]) => source.includes("{"))
  .map(([source, target]) => compilePattern(source, target))
  .sort((left, right) => right.weight - left.weight);

let language = initialLanguage();

export function getLanguage() {
  return language;
}

export function setLanguage(next) {
  if (!LANGUAGES.some((item) => item.id === next)) return;
  language = next;
  try {
    globalThis.localStorage?.setItem(STORAGE_KEY, next);
  } catch {
    // Private browsing can refuse storage; the choice still holds for this visit.
  }
}

export function detectLanguage(saved, preferred) {
  if (LANGUAGES.some((item) => item.id === saved)) return saved;
  return /^zh\b/i.test(String(preferred || "")) ? "zh" : "en";
}

/** Translate interface text written in the source, filling {name} placeholders. */
export function t(source, values = {}) {
  const template = language === "zh" && hasEntry(UI, source) ? UI[source] : source;
  return fill(template, values);
}

/**
 * Translate a finished English sentence, such as a backend error, a validation
 * message or a stored status. Unknown text is returned unchanged.
 */
export function translateMessage(text, depth = 0) {
  if (language !== "zh" || typeof text !== "string") return text;
  if (hasEntry(MESSAGES, text)) return MESSAGES[text];
  if (hasEntry(UI, text)) return UI[text];
  if (depth >= MAX_NESTING) return text;
  for (const { regex, names, target } of patterns) {
    const match = regex.exec(text);
    if (!match) continue;
    const values = Object.fromEntries(names.map(
      (name, index) => [name, translateMessage(match[index + 1], depth + 1)]));
    return fill(target, values);
  }
  return text;
}

function initialLanguage() {
  let saved = null;
  try {
    saved = globalThis.localStorage?.getItem(STORAGE_KEY);
  } catch {
    // Fall back to the browser language.
  }
  return detectLanguage(saved, globalThis.navigator?.language);
}

function fill(template, values) {
  return template.replace(/\{(\w+)\}/g, (placeholder, name) => (
    Object.hasOwn(values, name) ? String(values[name]) : placeholder));
}

function compilePattern(source, target) {
  const names = [];
  const body = source.split(/(\{\w+\})/).map((part) => {
    const placeholder = /^\{(\w+)\}$/.exec(part);
    if (!placeholder) return part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    names.push(placeholder[1]);
    return "(.+?)";
  }).join("");
  return {
    names, target, regex: new RegExp(`^${body}$`, "s"),
    weight: source.replace(/\{\w+\}/g, "").length,
  };
}
