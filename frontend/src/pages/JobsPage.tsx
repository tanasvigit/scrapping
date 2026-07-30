import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { formatDistanceToNow } from "date-fns";
import { Pause, Play, Square, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Badge, statusBadgeVariant } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState, PageLoader } from "@/components/ui/spinner";
import { discoveriesApi } from "@/services";
import { getErrorMessage } from "@/services/api";
import { useAuthStore } from "@/store/auth";

export function JobsPage() {
  const [status, setStatus] = useState("");
  const queryClient = useQueryClient();
  const canOperate = useAuthStore((s) => s.hasRole("operator", "admin"));

  const { data, isLoading } = useQuery({
    queryKey: ["discoveries", status],
    queryFn: () =>
      discoveriesApi.list({
        page: 1,
        page_size: 50,
        ...(status ? { status } : {}),
      }),
    refetchInterval: 10_000,
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action }: { id: number; action: "pause" | "resume" | "stop" }) =>
      discoveriesApi.action(id, action),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["discoveries"] });
      toast.success("Job updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => discoveriesApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["discoveries"] });
      toast.success("Job deleted");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  return (
    <div>
      <PageHeader
        title="Scraping Jobs"
        description="Monitor discovery job lifecycle, progress, and outcomes"
        actions={
          <Select
            className="w-44"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            <option value="pending">Pending</option>
            <option value="running">Running</option>
            <option value="paused">Paused</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
            <option value="stopped">Stopped</option>
          </Select>
        }
      />

      {isLoading && <PageLoader />}
      {!isLoading && (!data || data.items.length === 0) && (
        <EmptyState
          title="No scraping jobs"
          description="Start a discovery run from Lead Discovery to create jobs."
        />
      )}

      <div className="space-y-3">
        {data?.items.map((job) => (
          <Card key={job.id}>
            <CardContent className="flex flex-col gap-4 p-5 md:flex-row md:items-center md:justify-between">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-display font-semibold">{job.name}</h3>
                  <Badge variant={statusBadgeVariant(job.status)}>{job.status}</Badge>
                  {(job.status === "running" || job.status === "pending") && (
                    <Badge variant="info" className="gap-1.5">
                      <span className="relative flex h-1.5 w-1.5">
                        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-sky-400 opacity-75" />
                        <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-sky-500" />
                      </span>
                      Scraping in progress
                    </Badge>
                  )}
                </div>
                <p className="mt-1 text-sm text-muted-foreground">
                  {job.keywords} · {job.state || job.country} · max {job.max_results} · concurrency{" "}
                  {job.concurrency}
                </p>
                {(job.current_query || job.current_city || job.current_state) && (
                  <p className="mt-1 text-xs text-muted-foreground">
                    Location: {[job.current_city, job.current_district, job.current_state]
                      .filter(Boolean)
                      .join(", ") || "—"}
                    {job.current_query ? ` · Query: ${job.current_query}` : ""}
                    {job.current_institution ? ` · At: ${job.current_institution}` : ""}
                  </p>
                )}
                <div className="mt-3 max-w-md">
                  <div className="mb-1 flex justify-between text-xs text-muted-foreground">
                    <span>Progress</span>
                    <span>
                      {job.progress}% · {job.total_found} found · {job.total_saved ?? 0} saved ·{" "}
                      {job.total_enriched} enriched
                      {job.remaining ? ` · ${job.remaining} queries left` : ""}
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-primary transition-all"
                      style={{ width: `${job.progress}%` }}
                    />
                  </div>
                </div>
                <p className="mt-2 text-xs text-muted-foreground">
                  Created {formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}
                </p>
              </div>
              {canOperate && (
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => actionMutation.mutate({ id: job.id, action: "pause" })}
                  >
                    <Pause className="h-3.5 w-3.5" /> Pause
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => actionMutation.mutate({ id: job.id, action: "resume" })}
                  >
                    <Play className="h-3.5 w-3.5" /> Resume
                  </Button>
                  <Button
                    size="sm"
                    variant="destructive"
                    onClick={() => actionMutation.mutate({ id: job.id, action: "stop" })}
                  >
                    <Square className="h-3.5 w-3.5" /> Stop
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => deleteMutation.mutate(job.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
