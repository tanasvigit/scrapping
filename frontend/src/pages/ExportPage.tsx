import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Upload } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { exportApi, importApi } from "@/services";
import { getErrorMessage } from "@/services/api";
import { useAuthStore } from "@/store/auth";
import { INDIAN_STATES } from "@/utils/cn";

export function ExportPage() {
  const canOperate = useAuthStore((s) => s.hasRole("operator", "admin", "manager"));
  const queryClient = useQueryClient();
  const [format, setFormat] = useState("csv");
  const [state, setState] = useState("");
  const [institutionType, setInstitutionType] = useState("");
  const [status, setStatus] = useState("");
  const [file, setFile] = useState<File | null>(null);

  const exports = useQuery({
    queryKey: ["exports"],
    queryFn: exportApi.list,
  });

  const exportMutation = useMutation({
    mutationFn: () =>
      exportApi.create({
        format,
        filters: {
          ...(state ? { state } : {}),
          ...(institutionType ? { institution_type: institutionType } : {}),
          ...(status ? { status } : {}),
        },
      }),
    onSuccess: async (job) => {
      toast.success(`Export ready · ${job.row_count} rows`);
      queryClient.invalidateQueries({ queryKey: ["exports"] });
      try {
        await exportApi.download(job.id, job.format);
      } catch (err) {
        toast.error(getErrorMessage(err));
      }
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const importMutation = useMutation({
    mutationFn: () => {
      if (!file) throw new Error("Choose a file");
      return importApi.upload(file);
    },
    onSuccess: (r) => {
      toast.success(`Import done · created ${r.created}, merged ${r.merged}`);
      setFile(null);
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  return (
    <div>
      <PageHeader
        title="Export & Import"
        description="Move 100,000+ records with CSV, Excel, or JSON — duplicates merge automatically"
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Download className="h-4 w-4" /> Export
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Format</Label>
              <Select value={format} onChange={(e) => setFormat(e.target.value)}>
                <option value="csv">CSV</option>
                <option value="json">JSON</option>
                <option value="xlsx">Excel (.xlsx)</option>
              </Select>
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              <Select value={state} onChange={(e) => setState(e.target.value)}>
                <option value="">All states</option>
                {INDIAN_STATES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </Select>
              <Select value={institutionType} onChange={(e) => setInstitutionType(e.target.value)}>
                <option value="">All types</option>
                <option value="school">School</option>
                <option value="college">College</option>
                <option value="university">University</option>
              </Select>
              <Select value={status} onChange={(e) => setStatus(e.target.value)}>
                <option value="">All statuses</option>
                <option value="new">New</option>
                <option value="enriched">Enriched</option>
                <option value="verified">Verified</option>
              </Select>
            </div>
            <Button
              disabled={!canOperate || exportMutation.isPending}
              onClick={() => exportMutation.mutate()}
            >
              Generate Export
            </Button>
            <div className="space-y-2 text-sm">
              {(exports.data?.items ?? []).slice(0, 5).map((e) => (
                <div key={e.id} className="flex justify-between rounded border border-border px-3 py-2">
                  <span>
                    #{e.id} · {e.format} · {e.row_count} rows
                  </span>
                  <button
                    type="button"
                    className="text-primary hover:underline"
                    onClick={() =>
                      exportApi.download(e.id, e.format).catch((err) => toast.error(getErrorMessage(err)))
                    }
                  >
                    Download
                  </button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="h-4 w-4" /> Import
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground">
              Upload CSV, XLSX, or JSON. Matching website / maps URL / email / phone merges into
              existing records instead of creating duplicates.
            </p>
            <input
              type="file"
              accept=".csv,.json,.xlsx,.xls"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
            <Button
              disabled={!canOperate || !file || importMutation.isPending}
              onClick={() => importMutation.mutate()}
            >
              {importMutation.isPending ? "Importing…" : "Import File"}
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
