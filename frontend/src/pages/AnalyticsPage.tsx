import { useQuery } from "@tanstack/react-query";
import { Building2, Mail, MapPin, Phone } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { PageLoader } from "@/components/ui/spinner";
import { StatCard } from "@/components/ui/stat-card";
import { dashboardApi } from "@/services";
import { formatNumber } from "@/utils/cn";

export function AnalyticsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: dashboardApi.stats,
  });

  if (isLoading || !data) return <PageLoader />;
  const s = data.stats;

  const coverage = [
    { label: "Email coverage", value: s.total_institutions ? Math.round((s.total_emails / s.total_institutions) * 100) : 0 },
    { label: "Phone coverage", value: s.total_institutions ? Math.round((s.total_phone_numbers / s.total_institutions) * 100) : 0 },
    { label: "State coverage", value: Math.min(100, Math.round((s.total_states_covered / 36) * 100)) },
  ];

  return (
    <div>
      <PageHeader
        title="Analytics"
        description="Lead quality, geographic coverage, and discovery throughput"
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Institutions" value={s.total_institutions} icon={Building2} />
        <StatCard title="Emails Captured" value={s.total_emails} icon={Mail} accent="success" />
        <StatCard title="Phones Captured" value={s.total_phone_numbers} icon={Phone} accent="accent" />
        <StatCard title="States Covered" value={s.total_states_covered} icon={MapPin} accent="warning" />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Data Completeness</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {coverage.map((item) => (
              <div key={item.label}>
                <div className="mb-1 flex justify-between text-sm">
                  <span>{item.label}</span>
                  <span className="text-muted-foreground">{item.value}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-primary"
                    style={{ width: `${item.value}%` }}
                  />
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Discovery Throughput</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-3 gap-4 text-center">
            <Metric label="Today" value={s.todays_discoveries} />
            <Metric label="This Week" value={s.weekly_discoveries} />
            <Metric label="This Month" value={s.monthly_discoveries} />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg border border-border bg-muted/30 p-4">
      <p className="font-display text-2xl font-semibold">{formatNumber(value)}</p>
      <p className="mt-1 text-xs text-muted-foreground">{label}</p>
    </div>
  );
}
