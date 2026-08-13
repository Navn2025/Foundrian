export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
export type ButtonSize = "sm" | "md" | "lg";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-full font-label uppercase tracking-[0.1em] " +
  "transition-[transform,background-color,border-color,color,box-shadow] duration-200 " +
  "disabled:cursor-not-allowed disabled:opacity-45 disabled:hover:translate-y-0 " +
  "active:translate-y-px";

const VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "bg-accent text-ink shadow-card hover:bg-accent-deep hover:-translate-y-px " +
    "disabled:hover:bg-accent disabled:shadow-none",
  secondary:
    "border border-border bg-surface text-text hover:border-border-soft hover:bg-surface-2 " +
    "hover:-translate-y-px disabled:hover:bg-surface",
  ghost: "text-text-dim hover:bg-surface-2 hover:text-text",
  danger: "border border-err/40 bg-err/10 text-err hover:bg-err/20",
};

const SIZES: Record<ButtonSize, string> = {
  sm: "px-3 py-1.5 text-[0.68rem]",
  md: "px-5 py-2.5 text-xs",
  lg: "px-7 py-3.5 text-sm",
};

/** Shared button styling, so anchors can look identical to <Button>. */
export function buttonClass(variant: ButtonVariant = "secondary", size: ButtonSize = "md", extra = ""): string {
  return `${BASE} ${VARIANTS[variant]} ${SIZES[size]} ${extra}`;
}
