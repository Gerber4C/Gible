import { t, translateMessage } from "./i18n.js";

export function parseAuction(text) {
  const value = String(text || "").toUpperCase().replace(/\s+/g, "");
  const calls = [];
  for (let index = 0; index < value.length;) {
    const char = value[index];
    if (char === "P" || char === "X" || char === "R") {
      calls.push(char);
      index += 1;
      continue;
    }
    if ("1234567".includes(char) && index + 1 < value.length) {
      calls.push(`${char}${value[index + 1]}`);
      index += 2;
      continue;
    }
    index += 1;
  }
  return calls;
}

export function parseHand(text) {
  const result = { S: "", H: "", D: "", C: "" };
  let suit = null;
  const value = String(text || "").toUpperCase();
  for (let index = 0; index < value.length; index += 1) {
    const raw = value[index];
    if (raw in result) {
      suit = raw;
      continue;
    }
    if (!suit || /\s/.test(raw)) continue;
    if (raw === "1" && value[index + 1] === "0") {
      result[suit] += "T";
      index += 1;
      continue;
    }
    if ("AKQJT98765432X".includes(raw)) result[suit] += raw;
  }
  return result;
}

export function suitSymbol(suit) {
  return { S: "\u2660", H: "\u2665", D: "\u2666", C: "\u2663" }[suit] || suit;
}

export function suitClass(suit) {
  return {
    S: "suit-spades",
    H: "suit-hearts",
    D: "suit-diamonds",
    C: "suit-clubs",
    N: "strain-notrump",
  }[String(suit || "").toUpperCase()] || "";
}

export function callLabel(call) {
  const normalized = String(call || "").toUpperCase();
  if (normalized === "P") return "Pass";
  if (normalized === "X") return "X";
  if (normalized === "R" || normalized === "XX") return "XX";
  const match = normalized.match(/^([1-7])([CDHSN])$/);
  if (!match) return normalized;
  if (match[2] === "N") return `${match[1]}NT`;
  return `${match[1]}${suitSymbol(match[2])}`;
}

export function callClass(call) {
  const normalized = String(call || "").toUpperCase();
  if (normalized === "P") return "call-pass";
  if (normalized === "X") return "call-double";
  if (normalized === "R" || normalized === "XX") return "call-redouble";
  const match = normalized.match(/^([1-7])([CDHSN])$/);
  return match ? suitClass(match[2]) : "";
}

export function auctionFromRecords(records) {
  return (records || []).map((record) => callLabel(record.call)).join(" ");
}

export function seatName(seat) {
  return { n: "North", e: "East", s: "South", w: "West" }[String(seat || "").toLowerCase()] || seat;
}

export function handSummary(text) {
  const hand = parseHand(text);
  const shape = ["S", "H", "D", "C"].map((suit) => hand[suit].length).join("-");
  const hcp = estimateHcp(hand);
  return `${hcp} HCP / ${shape}`;
}

export function rankLabel(rank) {
  return String(rank || "").toUpperCase() === "T" ? "10" : rank;
}

export function meaningText(result) {
  const meaning = result?.public_meaning?.meaning ?? {};
  const parts = [meaning.action_type, meaning.target_suit].filter(Boolean);
  return parts.length ? parts.join(" / ") : t("No public meaning");
}

export function logicHint(record) {
  const seat = t(seatName(record?.seat));
  const call = callLabel(record?.call);
  const explanation = record?.explanation;
  if (!explanation) return `${seat}: ${call}\n${t("Automatic opponent call in the local simulator.")}`;

  const meaning = explanation.public_meaning?.meaning ?? {};
  const origin = explanation.public_meaning?.origin ?? {};
  const internal = explanation.internal_origin ?? {};
  const policy = internal.selection_policy ?? {};
  const compared = (internal.compared_candidates ?? []).map((candidate) => callLabel(candidate.call));
  const diagnostics = explanation.diagnostics ?? [];
  const lines = [`${seat}: ${call}`];

  const action = meaning.action_type || meaning.action || "";
  if (action) lines.push(t("Meaning: {meaning}", {
    meaning: [t(humanize(action)), meaning.target_suit && t(suitWord(meaning.target_suit))].filter(Boolean).join(", ") }));
  if (meaning.alertable) lines.push(t("Alert: yes"));
  if (origin.gadget_id || origin.object_id) {
    lines.push(t("Origin: {origin}", { origin: [origin.gadget_id, origin.object_id].filter(Boolean).join(" / ") }));
  }
  if (policy.object_id) lines.push(t("Policy: {policy}", { policy: policy.object_id }));
  if (compared.length > 1) lines.push(t("Compared: {calls}", { calls: compared.join(", ") }));
  lines.push(...axiomSummary(explanation.axioms));
  if (diagnostics.length) lines.push(t("Diagnostics: {text}", {
    text: diagnostics.map((line) => translateMessage(line)).join("; ") }));
  return lines.join("\n");
}

export function axiomSummary(axioms) {
  if (!axioms) return [];
  const lines = [];
  const obligations = (axioms.obligations ?? []).map((item) => t(humanize(item.kind))).filter(Boolean);
  lines.push(t("Axioms: {obligations}", {
    obligations: obligations.length ? obligations.join(", ") : t("no active obligations") }));
  for (const error of axioms.errors ?? []) {
    lines.push(t("Axiom error: {error}", {
      error: [error.code, translateMessage(error.message)].filter(Boolean).join(" — ") }));
    if (error.origin?.qualified_id) lines.push(t("Rule: {rule}", { rule: error.origin.qualified_id }));
    if (error.origin?.source_paths?.length) lines.push(t("Source: {paths}", { paths: error.origin.source_paths.join(", ") }));
  }
  if (axioms.quality) {
    const quality = axioms.quality;
    const details = [typeof quality.good === "boolean" ? (quality.good ? t("good") : t("needs review")) : "",
      typeof quality.kr_points === "number" ? `K–R ${quality.kr_points}` : "",
      typeof quality.hcp === "number" ? `HCP ${quality.hcp}` : "",
      typeof quality.score === "number" ? t("quality difference {score}", { score: quality.score }) : ""].filter(Boolean);
    if (details.length) lines.push(t("Axiom quality: {details}", { details: details.join(", ") }));
  }
  if (axioms.rejected?.length) lines.push(t("Axioms rejected {count} candidate(s).", { count: axioms.rejected.length }));
  return lines;
}

function estimateHcp(hand) {
  const values = { A: 4, K: 3, Q: 2, J: 1 };
  return Object.values(hand).join("").split("").reduce((sum, rank) => sum + (values[rank] || 0), 0);
}

function suitWord(suit) {
  return { S: "spades", H: "hearts", D: "diamonds", C: "clubs", N: "notrump" }[String(suit || "").toUpperCase()] || suit;
}

function humanize(value) {
  return String(value || "").replaceAll("_", " ");
}
