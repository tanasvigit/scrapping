import { useQuery } from "@tanstack/react-query";
import { formatDistanceToNow } from "date-fns";
import {
  Activity,
  Building2,
  CheckCircle2,
  Globe2,
  Mail,
  Phone,
  Radar,
  XCircle,
  CalendarDays,
  CalendarRange,
  Calendar,
} from "lucide-react";
import { Link } from "@tanstack/react-router";
import { Badge, statusBadgeVariant } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { PageLoader } from "@/components/ui/spinner";
import { StatCard } from "@/components/ui/stat-card";
import { dashboardApi } from "@/services";

export function DashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: dashboardApi.stats,
    refetchInterval: 30_000,
  });

  if (isLoading || !data) return <PageLoader />;

  const { stats, latest_activity, recent_jobs } = data;

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description="Enterprise overview of institutional lead discovery across India"
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Total Institutions" value={stats.total_institutions} icon={Building2} accent="primary" delay={0} />
        <StatCard title="Total Emails" value={stats.total_emails} icon={Mail} accent="success" delay={0.05} />
        <StatCard title="Total Phone Numbers" value={stats.total_phone_numbers} icon={Phone} accent="accent" delay={0.1} />
        <StatCard title="States Covered" value={stats.total_states_covered} icon={Globe2} accent="warning" delay={0.15} />
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <StatCard title="Active Scraping Jobs" value={stats.active_scraping_jobs} icon={Radar} accent="primary" delay={0.05} />
        <StatCard title="Completed Jobs" value={stats.completed_jobs} icon={CheckCircle2} accent="success" delay={0.1} />
        <StatCard title="Failed Jobs" value={stats.failed_jobs} icon={XCircle} accent="danger" delay={0.15} />
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <StatCard title="Today's Discoveries" value={stats.todays_discoveries} icon={CalendarDays} delay={0.05} />
        <StatCard title="Weekly Discoveries" value={stats.weekly_discoveries} icon={CalendarRange} delay={0.1} />
        <StatCard title="Monthly Discoveries" value={stats.monthly_discoveries} icon={Calendar} delay={0.15} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Recent Jobs</CardTitle>
            <Link to="/jobs" className="text-sm text-primary hover:underline">
              View all
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {recent_jobs.length === 0 && (
              <p className="text-sm text-muted-foreground">No jobs yet.</p>
            )}
            {recent_jobs.map((job) => (
              <div
                key={job.id}
                className="flex items-center justify-between rounded-lg border border-border px-4 py-3"
              >
                <div className="min-w-0">
                  <p className="truncate font-medium">{job.name}</p>
                  <p className="text-xs text-muted-foreground">
                    {job.total_found} found · {formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <div className="hidden w-24 sm:block">
                    <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                      <div
                        className="h-full rounded-full bg-primary"
                        style={{ width: `${job.progress}%` }}
                      />
                    </div>
                  </div>
                  <Badge variant={statusBadgeVariant(job.status)}>{job.status}</Badge>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-4 w-4" /> Latest Activity
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {latest_activity.length === 0 && (
                <p className="text-sm text-muted-foreground">No recent activity.</p>
              )}
              {latest_activity.slice(0, 6).map((item) => (
                <div key={item.id} className="border-b border-border pb-3 last:border-0 last:pb-0">
                  <p className="text-sm">{item.message}</p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {item.type} · {formatDistanceToNow(new Date(item.timestamp), { addSuffix: true })}
                  </p>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>System Health</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <HealthRow label="Overall" value={stats.system_health} />
              <HealthRow label="Database" value={stats.database_status} />
              <HealthRow label="Redis" value={stats.redis_status} />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

function HealthRow({ label, value }: { label: string; value: string }) {
  const ok = ["healthy", "connected"].includes(value);
  return (
    <div className="flex items-center justify-between">
      <span className="text-muted-foreground">{label}</span>
      <Badge variant={ok ? "success" : "warning"}>{value}</Badge>
    </div>
  );
}
