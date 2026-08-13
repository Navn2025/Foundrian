import type { ReactNode } from "react";

/**
 * The standard raised surface. `tone="paper"` is the document treatment used
 * for generated deliverables — it reads as a printed artifact rather than as
 * console chrome.
 */
export default function Card({
  children,
  className = "",
  tone = "surface",
  padded = true,
}: {
  children: ReactNode;
  className?: string;
  tone?: "surface" | "paper" | "bare";
  padded?: boolean;
}) {
  const tones = {
    surface: "border-border bg-surface shadow-card",
    paper: "border-border bg-surface-2 shadow-card",
    bare: "border-border bg-transparent",
  } as const;

  return (
    <div className={`relative rounded-2xl border ${tones[tone]} ${padded ? "p-5" : ""} ${className}`}>{children}</div>
  );
}

export function CardTitle({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <h3 className={`font-eyebrow text-[0.7rem] text-text-dim ${className}`}>{children}</h3>;
}
