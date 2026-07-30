import { useEffect, useMemo, useRef } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { discoveriesApi } from "@/services";
import type { DiscoveryJob } from "@/types";

const TOASTED_KEY = "scraping_completion_toasts";
const PRIMED_KEY = "scraping_completion_primed";
const ACTIVE_STATUSES = new Set(["pending", "running"]);

function readToasted(): Set<number> {
  try {
    const raw = sessionStorage.getItem(TOASTED_KEY);
    if (!raw) return new Set();
    return new Set(JSON.parse(raw) as number[]);
  } catch {
    return new Set();
  }
}

function writeToasted(ids: Set<number>) {
  try {
    sessionStorage.setItem(TOASTED_KEY, JSON.stringify([...ids]));
  } catch {
    /* ignore */
  }
}

function isSessionPrimed(): boolean {
  try {
    return sessionStorage.getItem(PRIMED_KEY) === "1";
  } catch {
    return false;
  }
}

function markSessionPrimed() {
  try {
    sessionStorage.setItem(PRIMED_KEY, "1");
  } catch {
    /* ignore */
  }
}

function showScrapingSuccessToast(job: DiscoveryJob) {
  const saved = job.total_saved ?? 0;
  const found = job.total_found ?? 0;
  const enriched = job.total_enriched ?? 0;

  toast.success("Scraping completed successfully", {
    id: `scraping-complete-${job.id}`,
    description: `"${job.name}" finished. Discovered ${found}, saved ${saved}, enriched ${enriched}.`,
    duration: Infinity,
    closeButton: true,
    dismissible: true,
  });
}

function showScrapingInProgressToast(job: DiscoveryJob) {
  const progress = job.progress ?? 0;
  const location = [job.current_city, job.current_state].filter(Boolean).join(", ");

  toast.loading("Scraping is in progress", {
    id: `scraping-progress-${job.id}`,
    description: `"${job.name}" · ${progress}%${location ? ` · ${location}` : ""}${
      job.current_query ? ` · ${job.current_query}` : ""
    }. Please wait — work is ongoing.`,
    duration: Infinity,
    closeButton: false,
  });
}

/**
 * Polls discovery jobs: shows in-progress toast while scraping runs,
 * then a persistent success toast when it finishes (close with X only).
 */
export function useScrapingStatus() {
  const queryClient = useQueryClient();
  const toasted = useRef<Set<number>>(readToasted());
  const progressShown = useRef<Set<number>>(new Set());

  const { data } = useQuery({
    queryKey: ["discoveries", "completion-watch"],
    queryFn: () => discoveriesApi.list({ page: 1, page_size: 50 }),
    refetchInterval: 5_000,
  });

  const activeJobs = useMemo(
    () => (data?.items ?? []).filter((j) => ACTIVE_STATUSES.has(j.status)),
    [data]
  );

  useEffect(() => {
    const items = data?.items;
    if (!items) return;

    const primed = isSessionPrimed();
    let changed = false;
    const activeIds = new Set<number>();

    for (const job of items) {
      if (ACTIVE_STATUSES.has(job.status)) {
        activeIds.add(job.id);
        showScrapingInProgressToast(job);
        progressShown.current.add(job.id);
        continue;
      }

      // Job left active state — dismiss progress toast
      if (progressShown.current.has(job.id)) {
        toast.dismiss(`scraping-progress-${job.id}`);
        progressShown.current.delete(job.id);
      }

      if (job.status !== "completed" || toasted.current.has(job.id)) continue;

      toasted.current.add(job.id);
      changed = true;

      if (!primed) continue;

      showScrapingSuccessToast(job);
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      queryClient.invalidateQueries({ queryKey: ["logs"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["discoveries"] });
    }

    // Dismiss progress toasts for jobs that disappeared from the list
    for (const id of [...progressShown.current]) {
      if (!activeIds.has(id) && !items.some((j) => j.id === id && ACTIVE_STATUSES.has(j.status))) {
        toast.dismiss(`scraping-progress-${id}`);
        progressShown.current.delete(id);
      }
    }

    if (changed) writeToasted(toasted.current);
    markSessionPrimed();
  }, [data, queryClient]);

  return { activeJobs, isScraping: activeJobs.length > 0 };
}

/** @deprecated use useScrapingStatus */
export function useScrapingCompletionToast() {
  useScrapingStatus();
}
