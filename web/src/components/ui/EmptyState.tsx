import type { ReactNode } from "react";

export default function EmptyState({
  icon,
  title,
  hint,
  className = "",
}: {
  icon?: ReactNode;
  title: string;
  hint?: string;
  className?: string;
}) {
  return (
    <div
      className={`flex flex-col items-center justify-center gap-2 rounded-2xl border border-dashed border-border px-6 py-10 text-center ${className}`}
    >
      {icon && <span className="text-text-faint">{icon}</span>}
      <p className="font-label text-xs uppercase tracking-[0.14em] text-text-dim">{title}</p>
      {hint && <p className="max-w-xs text-sm text-text-faint">{hint}</p>}
    </div>
  );
}
