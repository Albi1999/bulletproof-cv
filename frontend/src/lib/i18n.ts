import { it, serverIt } from "./it";
import { usePreferences, type Language } from "./preferences";

export type Key = keyof typeof it;
type Params = Record<string, string | number>;

const fill = (text: string, params: Params) => text.replace(/\{(\w+)\}/g, (all, name) => String(params[name] ?? all));

/** Interface text. The English text is the key, so a missing translation does not compile. */
export const translate = (language: Language, key: Key, params: Params = {}) =>
  fill(language === "it" ? it[key] : key, params);

const patterns = Object.entries(serverIt).map(([english, italian]) => {
  const names: string[] = [];
  const source = english
    .replace(/[.*+?^$()|[\]\\]/g, "\\$&")
    .replace(/\{(\w+)\}/g, (_, name) => {
      names.push(name);
      return "([\\s\\S]+?)";
    });
  return { regex: new RegExp(`^${source}$`), names, italian };
});

const PREFIXES = Object.keys(serverIt)
  .filter((message) => message.endsWith("{rest}"))
  .map((message) => message.replace("{rest}", ""));

function match(language: Language, message: string): string | undefined {
  for (const { regex, names, italian } of patterns) {
    const found = regex.exec(message);
    if (!found) continue;
    const params = Object.fromEntries(names.map((name, i) => [name, found[i + 1]]));
    if (params.rest) params.rest = translateServer(language, params.rest);
    return fill(italian, params);
  }
}

/** Messages from the backend, which speaks English. Unknown ones stay as they are. */
export function translateServer(language: Language, message: string): string {
  if (language === "en") return message;
  if (!PREFIXES.some((prefix) => message.startsWith(prefix))) {
    // Several problems arrive as one line.
    const parts = message.split("; ").map((part) => match(language, part));
    if (parts.length > 1 && parts.every((part) => part !== undefined)) return parts.join("; ");
  }
  return match(language, message) ?? message;
}

export function useI18n() {
  const { language } = usePreferences();
  return {
    t: (key: Key, params?: Params) => translate(language, key, params),
    server: (message: string) => translateServer(language, message),
  };
}
