import type { HTMLAttributes } from "react";
import { cn } from "@/utils/cn";

const variants: Record<string, string> = {
  default: "bg-secondary text-secondary-foreground",
  success: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  warning: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  danger: "bg-red-500/15 text-red-700 dark:text-red-300",
  info: "bg-sky-500/15 text-sky-700 dark:text-sky-300",
  muted: "bg-muted text-muted-foreground",
};

export function Badge({
  className,
  variant = "default",
  ...props
}: HTMLAttributes<HTMLSpanElement> & { variant?: keyof typeof variants }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium",
        variants[variant],
        className
      )}
      {...props}
    />
  );
}

export function statusBadgeVariant(status: string): keyof typeof variants {
  const map: Record<string, keyof typeof variants> = {
    completed: "success",
    verified: "success",
    enriched: "info",
    running: "info",
    pending: "muted",
    new: "muted",
    paused: "warning",
    failed: "danger",
    invalid: "danger",
    stopped: "warning",
    duplicate: "warning",
  };
  return map[status] ?? "default";
}
