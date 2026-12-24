import { useSyncExternalStore } from "react";

export type Language = "en" | "it";
export type Theme = "system" | "light" | "dark";
export interface Preferences {
  language: Language;
  theme: Theme;
}

const KEY = "bulletproof-preferences";
const listeners = new Set<() => void>();

function load(): Preferences {
  let saved: Partial<Preferences> = {};
  try {
    saved = JSON.parse(localStorage.getItem(KEY) ?? "{}") ?? {};
  } catch {
    // Storage is blocked or damaged: use the defaults.
  }
  const { language, theme } = saved;
  return {
    language: language === "it" || language === "en" ? language : navigator.language.startsWith("it") ? "it" : "en",
    theme: theme === "light" || theme === "dark" ? theme : "system",
  };
}

let current = load();

/** Put the preferences on <html>, where the stylesheet and screen readers find them. */
export function applyPreferences() {
  document.documentElement.lang = current.language;
  document.documentElement.dataset.theme = current.theme;
}

export function setPreferences(change: Partial<Preferences>) {
  current = { ...current, ...change };
  try {
    localStorage.setItem(KEY, JSON.stringify(current));
  } catch {
    // The choice still holds until the page is closed.
  }
  applyPreferences();
  listeners.forEach((notify) => notify());
}

export function usePreferences(): Preferences {
  return useSyncExternalStore(
    (notify) => {
      listeners.add(notify);
      return () => listeners.delete(notify);
    },
    () => current,
  );
}
