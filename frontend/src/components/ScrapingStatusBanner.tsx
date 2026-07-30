import { Loader2, Radar } from "lucide-react";
import { Link } from "@tanstack/react-router";
import type { DiscoveryJob } from "@/types";

type Props = {
  jobs: DiscoveryJob[];
};

export function ScrapingStatusBanner({ jobs }: Props) {
  if (jobs.length === 0) return null;

  const primary = jobs[0];
  const extra = jobs.length - 1;
  const location = [primary.current_city, primary.current_state].filter(Boolean).join(", ");

  return (
    <div
      role="status"
      aria-live="polite"
      className="mb-4 overflow-hidden rounded-xl border border-sky-500/30 bg-sky-500/10 px-4 py-3 text-sky-900 dark:text-sky-100"
    >
      <div className="flex flex-wrap items-center gap-3">
        <span className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-sky-500/20">
          <Radar className="h-4 w-4 text-sky-600 dark:text-sky-300" />
          <Loader2 className="absolute inset-0 m-auto h-9 w-9 animate-spin text-sky-500/40" />
        </span>
        <div className="min-w-0 flex-1">
          <p className="font-display text-sm font-semibold tracking-tight">
            Scraping is in progress
          </p>
          <p className="mt-0.5 truncate text-xs text-sky-800/80 dark:text-sky-200/80">
            <span className="font-medium">{primary.name}</span>
            {" · "}
            {primary.status === "pending" ? "Queued" : `${primary.progress}% complete`}
            {location ? ` · ${location}` : ""}
            {primary.current_query ? ` · ${primary.current_query}` : ""}
            {extra > 0 ? ` · +${extra} more job${extra > 1 ? "s" : ""}` : ""}
          </p>
          <div className="mt-2 h-1.5 max-w-md overflow-hidden rounded-full bg-sky-500/20">
            <div
              className="h-full rounded-full bg-sky-500 transition-all duration-500"
              style={{ width: `${Math.max(primary.status === "pending" ? 4 : primary.progress, 4)}%` }}
            />
          </div>
        </div>
        <Link
          to="/jobs"
          className="shrink-0 rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-sky-700"
        >
          View jobs
        </Link>
      </div>
    </div>
  );
}
