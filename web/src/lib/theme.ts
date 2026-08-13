import { useCallback, useEffect, useState } from "react";

export type ThemeChoice = "light" | "dark" | "system";
export type ResolvedTheme = "light" | "dark";

export const THEME_KEY = "foundrian-theme";

function systemTheme(): ResolvedTheme {
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function readChoice(): ThemeChoice {
  const stored = localStorage.getItem(THEME_KEY);
  return stored === "light" || stored === "dark" || stored === "system" ? stored : "system";
}

function apply(resolved: ResolvedTheme): void {
  document.documentElement.dataset.theme = resolved;
}

/**
 * Theme state, persisted to localStorage. `system` follows the OS and keeps
 * following it — the inline script in index.html applies the same resolution
 * before first paint, so there is no flash on load.
 */
export function useTheme() {
  const [choice, setChoice] = useState<ThemeChoice>(() => readChoice());
  const [resolved, setResolved] = useState<ResolvedTheme>(
    () => (document.documentElement.dataset.theme as ResolvedTheme) || "light",
  );

  useEffect(() => {
    localStorage.setItem(THEME_KEY, choice);

    const next = choice === "system" ? systemTheme() : choice;
    apply(next);
    setResolved(next);

    if (choice !== "system") return;

    // Only while on "system" does the OS still get a vote.
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => {
      const fromSystem = systemTheme();
      apply(fromSystem);
      setResolved(fromSystem);
    };
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, [choice]);

  // Flips to the opposite of what is currently on screen, which is what a
  // single toggle button should do even when the current choice is "system".
  const toggle = useCallback(() => {
    setChoice(resolved === "dark" ? "light" : "dark");
  }, [resolved]);

  return { choice, resolved, setChoice, toggle };
}
