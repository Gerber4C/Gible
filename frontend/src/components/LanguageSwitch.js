import { e } from "../ui/react.js";
import { LANGUAGES, t } from "../lib/i18n.js";

export function LanguageSwitch({ language, compact, onChange }) {
  return e("div", {
    className: compact ? "language-switch compact" : "language-switch",
    role: "group", "aria-label": t("Language"),
  },
    LANGUAGES.map((item) => e("button", {
      key: item.id, type: "button", lang: item.id === "zh" ? "zh-CN" : "en",
      className: language === item.id ? "active" : "",
      "aria-pressed": language === item.id,
      "aria-label": item.label, title: item.label,
      onClick: () => onChange(item.id),
    }, compact ? item.short : item.label)));
}
