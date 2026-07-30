import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, Database, HardDrive, Server } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PageLoader } from "@/components/ui/spinner";
import { backupsApi, monitoringApi, schedulesApi } from "@/services";
import { getErrorMessage } from "@/services/api";
import { useAuthStore } from "@/store/auth";
import { useState } from "react";

export function MonitoringPage() {
  const canManage = useAuthStore((s) => s.hasRole("admin", "manager"));
  const queryClient = useQueryClient();
  const [cronName, setCronName] = useState("Nightly Delhi Schools");
  const [cronExpr, setCronExpr] = useState("0 2 * * *");

  const mon = useQuery({
    queryKey: ["monitoring"],
    queryFn: monitoringApi.snapshot,
    refetchInterval: 10_000,
    enabled: canManage,
  });
  const schedules = useQuery({
    queryKey: ["schedules"],
    queryFn: schedulesApi.list,
    enabled: canManage,
  });
  const backups = useQuery({
    queryKey: ["backups"],
    queryFn: backupsApi.list,
    enabled: canManage,
  });

  const createSchedule = useMutation({
    mutationFn: () =>
      schedulesApi.create({
        name: cronName,
        job_type: "discovery",
        cron: cronExpr,
        payload: { keywords: "Schools", state: "Delhi", max_results: 200, concurrency: 5 },
      }),
    onSuccess: () => {
      toast.success("Schedule created");
      queryClient.invalidateQueries({ queryKey: ["schedules"] });
    },
    onError: (e) => toast.error(getErrorMessage(e)),
  });

  const createBackup = useMutation({
    mutationFn: backupsApi.create,
    onSuccess: () => {
      toast.success("Backup started");
      queryClient.invalidateQueries({ queryKey: ["backups"] });
    },
    onError: (e) => toast.error(getErrorMessage(e)),
  });

  if (!canManage) {
    return (
      <div>
        <PageHeader title="Monitoring" description="Manager or Admin access required" />
      </div>
    );
  }

  if (mon.isLoading || !mon.data) return <PageLoader />;
  const m = mon.data;

  return (
    <div>
      <PageHeader
        title="System Monitoring"
        description="Infrastructure health, schedules, and backups"
        actions={
          <Button onClick={() => createBackup.mutate()} disabled={createBackup.isPending}>
            Run Backup
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <HealthCard icon={Activity} label="CPU" value={`${m.cpu_usage_pct}%`} />
        <HealthCard icon={Server} label="RAM" value={`${m.ram_usage_pct}%`} />
        <HealthCard icon={HardDrive} label="Disk" value={`${m.disk_usage_pct}%`} />
        <HealthCard icon={Database} label="Health" value={String(m.system_health)} />
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-3 text-sm">
        <Info label="Redis" value={String(m.redis_status)} />
        <Info label="Database" value={String(m.database_status)} />
        <Info label="Queue depth" value={String(m.queue_depth)} />
        <Info label="Worker status" value={String(m.worker_status)} />
        <Info label="Active connections" value={String(m.active_connections)} />
        <Info label="Updated" value={String(m.timestamp)} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Scheduler</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="space-y-1">
                <Label>Name</Label>
                <Input value={cronName} onChange={(e) => setCronName(e.target.value)} />
              </div>
              <div className="space-y-1">
                <Label>Cron</Label>
                <Input value={cronExpr} onChange={(e) => setCronExpr(e.target.value)} />
              </div>
            </div>
            <Button onClick={() => createSchedule.mutate()}>Add Daily/Cron Job</Button>
            <div className="space-y-2">
              {(schedules.data?.items ?? []).map((s) => (
                <div key={String(s.id)} className="flex items-center justify-between rounded border border-border px-3 py-2 text-sm">
                  <div>
                    <p className="font-medium">{String(s.name)}</p>
                    <p className="text-xs text-muted-foreground">
                      {String(s.job_type)} · {String(s.cron)}
                    </p>
                  </div>
                  <Badge variant={s.is_enabled ? "success" : "muted"}>
                    {s.is_enabled ? "enabled" : "disabled"}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Backups</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {(backups.data?.items ?? []).map((b) => (
              <div key={String(b.id)} className="rounded border border-border px-3 py-2 text-sm">
                <div className="flex justify-between">
                  <span>#{String(b.id)} · {String(b.backup_type)}</span>
                  <Badge variant={b.status === "completed" ? "success" : "warning"}>
                    {String(b.status)}
                  </Badge>
                </div>
                <p className="mt-1 break-all text-xs text-muted-foreground">{String(b.file_path || "")}</p>
              </div>
            ))}
            {!backups.data?.items?.length && (
              <p className="text-sm text-muted-foreground">No backups yet.</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function HealthCard({
  icon: Icon,
  label,
  value,
}: {
  icon: typeof Activity;
  label: string;
  value: string;
}) {
  return (
    <Card>
      <CardContent className="flex items-center gap-3 p-5">
        <div className="rounded-lg bg-primary/10 p-2 text-primary">
          <Icon className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="font-display text-xl font-semibold">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 font-medium break-all">{value}</p>
    </div>
  );
}
