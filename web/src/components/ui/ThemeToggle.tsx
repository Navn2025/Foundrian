import { useTheme } from "../../lib/theme";
import { IconMoon, IconSun } from "../icons";

export default function ThemeToggle({ className = "" }: { className?: string }) {
  const { resolved, toggle } = useTheme();
  const next = resolved === "dark" ? "light" : "dark";

  return (
    <button
      type="button"
      onClick={toggle}
      title={`Switch to ${next} mode`}
      aria-label={`Switch to ${next} mode`}
      className={`group relative inline-flex h-9 w-16 shrink-0 items-center rounded-full border border-border bg-surface-2 p-1 transition-colors hover:border-border-soft ${className}`}
    >
      <span
        aria-hidden="true"
        className="absolute left-1 flex h-7 w-7 items-center justify-center rounded-full bg-accent text-ink shadow-card transition-transform duration-300 ease-out"
        style={{ transform: resolved === "dark" ? "translateX(1.75rem)" : "translateX(0)" }}
      >
        {resolved === "dark" ? <IconMoon className="h-3.5 w-3.5" /> : <IconSun className="h-3.5 w-3.5" />}
      </span>
      <span aria-hidden="true" className="flex w-full justify-between px-1.5 text-text-faint">
        <IconSun className="h-3.5 w-3.5" />
        <IconMoon className="h-3.5 w-3.5" />
      </span>
    </button>
  );
}
