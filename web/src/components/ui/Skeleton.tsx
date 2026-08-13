export default function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return <div aria-hidden="true" className={`animate-shimmer rounded-md bg-surface-2 ${className}`} />;
}
