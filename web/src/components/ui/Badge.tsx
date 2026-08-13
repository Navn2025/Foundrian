import type { ReactNode } from "react";

export default function Badge({
  children,
  className = "",
  pulse = false,
}: {
  children: ReactNode;
  /** Pass the full color classes (tint + edge + text) from the caller. */
  className?: string;
  pulse?: boolean;
}) {
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-1 font-label text-[0.62rem] uppercase tracking-[0.12em] ${className}`}
    >
      {pulse && (
        <span className="relative flex h-1.5 w-1.5 shrink-0">
          <span className="absolute inline-flex h-full w-full animate-halo rounded-full bg-current" />
          <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-current" />
        </span>
      )}
      {children}
    </span>
  );
}
