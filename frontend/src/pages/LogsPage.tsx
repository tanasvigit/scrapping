import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { formatDistanceToNow } from "date-fns";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState, PageLoader } from "@/components/ui/spinner";
import { logsApi } from "@/services";

export function LogsPage() {
  const [level, setLevel] = useState("");
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["logs", level, category, search],
    queryFn: () =>
      logsApi.list({
        page: 1,
        page_size: 100,
        ...(level ? { level } : {}),
        ...(category ? { category } : {}),
        ...(search ? { search } : {}),
      }),
    refetchInterval: 15_000,
  });

  return (
    <div>
      <PageHeader
        title="System Logs"
        description="API, scraping, worker, and system event trail"
      />

      <Card className="mb-4">
        <CardContent className="grid gap-3 p-4 md:grid-cols-3">
          <Input
            placeholder="Search messages…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Select value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="">All levels</option>
            <option value="debug">Debug</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
            <option value="critical">Critical</option>
          </Select>
          <Select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All categories</option>
            <option value="api">API</option>
            <option value="scraping">Scraping</option>
            <option value="worker">Worker</option>
            <option value="system">System</option>
            <option value="auth">Auth</option>
            <option value="export">Export</option>
          </Select>
        </CardContent>
      </Card>

      {isLoading && <PageLoader />}
      {!isLoading && (!data || data.items.length === 0) && (
        <EmptyState title="No logs found" description="Application events will appear here." />
      )}

      <div className="space-y-2">
        {data?.items.map((log) => (
          <Card key={log.id}>
            <CardContent className="flex flex-col gap-2 p-4 sm:flex-row sm:items-start sm:justify-between">
              <div className="min-w-0">
                <div className="mb-1 flex flex-wrap items-center gap-2">
                  <Badge
                    variant={
                      log.level === "error" || log.level === "critical"
                        ? "danger"
                        : log.level === "warning"
                          ? "warning"
                          : "info"
                    }
                  >
                    {log.level}
                  </Badge>
                  <Badge variant="muted">{log.category}</Badge>
                  {log.source && (
                    <span className="text-xs text-muted-foreground">{log.source}</span>
                  )}
                </div>
                <p className="text-sm">{log.message}</p>
              </div>
              <p className="shrink-0 text-xs text-muted-foreground">
                {formatDistanceToNow(new Date(log.created_at), { addSuffix: true })}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
