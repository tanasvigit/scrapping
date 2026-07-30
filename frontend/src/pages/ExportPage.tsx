import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { exportApi } from "@/services";
import { getErrorMessage } from "@/services/api";
import { useAuthStore } from "@/store/auth";
import { INDIAN_STATES } from "@/utils/cn";

export function ExportPage() {
  const canOperate = useAuthStore((s) => s.hasRole("operator", "admin"));
  const [format, setFormat] = useState("csv");
  const [state, setState] = useState("");
  const [institutionType, setInstitutionType] = useState("");
  const [status, setStatus] = useState("");
  const [lastExport, setLastExport] = useState<{
    id: number;
    row_count: number;
    file_path?: string | null;
  } | null>(null);

  const mutation = useMutation({
    mutationFn: () =>
      exportApi.create({
        format,
        filters: {
          ...(state ? { state } : {}),
          ...(institutionType ? { institution_type: institutionType } : {}),
          ...(status ? { status } : {}),
        },
      }),
    onSuccess: (job) => {
      setLastExport(job);
      toast.success(`Export ready · ${job.row_count} rows`);
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  return (
    <div>
      <PageHeader
        title="Export"
        description="Export verified institutional leads to CSV, JSON, or spreadsheet formats"
      />
      <Card className="max-w-2xl">
        <CardHeader>
          <CardTitle>Export Configuration</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>Format</Label>
            <Select value={format} onChange={(e) => setFormat(e.target.value)}>
              <option value="csv">CSV</option>
              <option value="json">JSON</option>
              <option value="xlsx">XLSX (CSV-compatible foundation)</option>
            </Select>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-2">
              <Label>State</Label>
              <Select value={state} onChange={(e) => setState(e.target.value)}>
                <option value="">All</option>
                {INDIAN_STATES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Type</Label>
              <Select value={institutionType} onChange={(e) => setInstitutionType(e.target.value)}>
                <option value="">All</option>
                <option value="school">School</option>
                <option value="college">College</option>
                <option value="university">University</option>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Status</Label>
              <Select value={status} onChange={(e) => setStatus(e.target.value)}>
                <option value="">All</option>
                <option value="new">New</option>
                <option value="enriched">Enriched</option>
                <option value="verified">Verified</option>
              </Select>
            </div>
          </div>
          <Button
            disabled={!canOperate || mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            <Download className="h-4 w-4" />
            {mutation.isPending ? "Exporting…" : "Generate Export"}
          </Button>
          {lastExport && (
            <div className="rounded-lg border border-border bg-muted/40 p-4 text-sm">
              <p>
                Export #{lastExport.id} completed with{" "}
                <strong>{lastExport.row_count}</strong> rows.
              </p>
              {lastExport.file_path && (
                <p className="mt-1 break-all text-muted-foreground">
                  Saved to: {lastExport.file_path}
                </p>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
