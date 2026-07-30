import type { ReactNode } from "react";
import { useQueries } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PageHeader } from "@/components/ui/page-header";
import { PageLoader } from "@/components/ui/spinner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatCard } from "@/components/ui/stat-card";
import { analyticsApi } from "@/services";
import { Building2, Mail, Phone, Globe2, Radar, CheckCircle2 } from "lucide-react";
import { formatNumber } from "@/utils/cn";

const COLORS = ["#0d6e6e", "#c45c26", "#059669", "#d97706", "#0284c7", "#7c3aed"];

export function AnalyticsPage() {
  const results = useQueries({
    queries: [
      { queryKey: ["analytics", "overview"], queryFn: analyticsApi.overview },
      { queryKey: ["analytics", "by-state"], queryFn: analyticsApi.byState },
      { queryKey: ["analytics", "by-type"], queryFn: analyticsApi.byType },
      { queryKey: ["analytics", "trend"], queryFn: () => analyticsApi.trend(30) },
      { queryKey: ["analytics", "jobs"], queryFn: analyticsApi.jobSuccess },
      { queryKey: ["analytics", "coverage"], queryFn: analyticsApi.coverage },
    ],
  });

  if (results.some((r) => r.isLoading) || !results[0].data) return <PageLoader />;

  const o = results[0].data as Record<string, number | string>;
  const byState = results[1].data?.items ?? [];
  const byType = results[2].data?.items ?? [];
  const trend = results[3].data?.items ?? [];
  const jobs = results[4].data?.items ?? [];
  const coverage = results[5].data;

  return (
    <div>
      <PageHeader
        title="Analytics"
        description="Coverage, growth, and operational performance across India"
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Total Institutions" value={Number(o.total_institutions || 0)} icon={Building2} />
        <StatCard title="Schools" value={Number(o.total_schools || 0)} icon={Building2} accent="success" />
        <StatCard title="Colleges" value={Number(o.total_colleges || 0)} icon={Building2} accent="accent" />
        <StatCard title="Universities" value={Number(o.total_universities || 0)} icon={Building2} accent="warning" />
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Emails" value={Number(o.total_emails || 0)} icon={Mail} accent="success" />
        <StatCard title="Phones" value={Number(o.total_phone_numbers || 0)} icon={Phone} accent="accent" />
        <StatCard title="With Website" value={Number(o.with_website || 0)} icon={Globe2} />
        <StatCard title="States Covered" value={Number(o.total_states_covered || 0)} icon={Globe2} accent="warning" />
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Today" value={Number(o.todays_discoveries || 0)} icon={Radar} />
        <StatCard title="This Week" value={Number(o.weekly_discoveries || 0)} icon={Radar} />
        <StatCard title="This Month" value={Number(o.monthly_discoveries || 0)} icon={Radar} />
        <StatCard
          title="Success Rate"
          value={`${o.success_rate ?? 0}%`}
          icon={CheckCircle2}
          accent="success"
        />
      </div>

      <div className="mt-4 grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Cities" value={o.total_cities_covered} />
        <Metric label="Districts (proxy)" value={o.total_districts_covered} />
        <Metric label="Avg records/min" value={o.average_records_per_minute} />
        <Metric label="Queue depth" value={o.queue_depth} />
        <Metric label="Running jobs" value={o.running_jobs} />
        <Metric label="Failed jobs" value={o.failed_jobs} />
        <Metric label="Email coverage" value={`${o.email_coverage_pct}%`} />
        <Metric label="DB size" value={formatBytes(Number(o.database_size_bytes || 0))} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <ChartCard title="Institutions by State">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={byState}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
              <XAxis dataKey="label" hide />
              <YAxis />
              <Tooltip />
              <Bar dataKey="value" fill="#0d6e6e" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Institutions by Type">
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={byType} dataKey="value" nameKey="label" outerRadius={100} label>
                {byType.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Daily Discovery Trend (30d)">
          <ResponsiveContainer width="100%" height={280}>
            <AreaChart data={trend}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
              <XAxis dataKey="date" hide />
              <YAxis />
              <Tooltip />
              <Area type="monotone" dataKey="value" stroke="#0d6e6e" fill="#0d6e6e33" />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Job Success Rate">
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={jobs} dataKey="value" nameKey="label" outerRadius={100} label>
                {jobs.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Email Coverage">
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={coverage?.email ?? []} dataKey="value" nameKey="label" outerRadius={100} label>
                {(coverage?.email ?? []).map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Phone Coverage">
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={coverage?.phone ?? []} dataKey="value" nameKey="label" outerRadius={100} label>
                {(coverage?.phone ?? []).map((_, i) => (
                  <Cell key={i} fill={COLORS[(i + 2) % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </div>
  );
}

function ChartCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

function Metric({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 font-display text-xl font-semibold">
        {typeof value === "number" ? formatNumber(value) : String(value ?? "—")}
      </p>
    </div>
  );
}

function formatBytes(n: number) {
  if (!n) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let i = 0;
  let v = n;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i++;
  }
  return `${v.toFixed(1)} ${units[i]}`;
}
