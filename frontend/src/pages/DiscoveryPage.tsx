import { useState, type ReactNode } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Pause, Play, Radar, Square } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { discoveriesApi } from "@/services";
import { getErrorMessage } from "@/services/api";
import { useAuthStore } from "@/store/auth";
import { INDIAN_STATES } from "@/utils/cn";
import type { DiscoveryFormValues } from "@/types";

const KEYWORD_EXAMPLES = [
  "Schools",
  "Engineering Colleges",
  "Medical Colleges",
  "CBSE Schools",
  "Universities",
  "Government Schools",
  "Private Colleges",
];

const MAX_RESULTS = [100, 500, 1000, 5000, 10000, 25000, 50000, 100000];
const CONCURRENCY = [5, 10, 20, 50, 100];

export function DiscoveryPage() {
  const queryClient = useQueryClient();
  const canOperate = useAuthStore((s) => s.hasRole("operator", "admin"));
  const [lastJobId, setLastJobId] = useState<number | null>(null);
  const [form, setForm] = useState<DiscoveryFormValues>({
    institution_type: "all",
    country: "India",
    state: "",
    district: "",
    city: "",
    keywords: "CBSE Schools",
    max_results: 100,
    concurrency: 10,
  });

  const createMutation = useMutation({
    mutationFn: () => discoveriesApi.create(form),
    onSuccess: (job) => {
      setLastJobId(job.id);
      toast.success("Discovery job started", {
        description: `Job #${job.id} is queued. You will get a success popup when scraping finishes.`,
      });
      queryClient.invalidateQueries({ queryKey: ["discoveries"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action }: { id: number; action: "pause" | "resume" | "stop" }) =>
      discoveriesApi.action(id, action),
    onSuccess: (_, vars) => {
      toast.success(`Job ${vars.action}d`);
      queryClient.invalidateQueries({ queryKey: ["discoveries"] });
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const set = <K extends keyof DiscoveryFormValues>(key: K, value: DiscoveryFormValues[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  return (
    <div>
      <PageHeader
        title="Lead Discovery"
        description="Configure multi-source discovery across Google Maps and public directories"
      />

      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Radar className="h-5 w-5 text-primary" />
              Discovery Configuration
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
              <Field label="Institution Type">
                <Select
                  value={form.institution_type}
                  onChange={(e) => set("institution_type", e.target.value)}
                >
                  <option value="all">All</option>
                  <option value="school">School</option>
                  <option value="college">College</option>
                  <option value="university">University</option>
                </Select>
              </Field>
              <Field label="Country">
                <Input value={form.country} onChange={(e) => set("country", e.target.value)} />
              </Field>
              <Field label="State">
                <Select value={form.state} onChange={(e) => set("state", e.target.value)}>
                  <option value="">All states</option>
                  {INDIAN_STATES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="District">
                <Input
                  placeholder="Optional"
                  value={form.district}
                  onChange={(e) => set("district", e.target.value)}
                />
              </Field>
              <Field label="City">
                <Input
                  placeholder="Optional"
                  value={form.city}
                  onChange={(e) => set("city", e.target.value)}
                />
              </Field>
              <Field label="Search Keywords">
                <Input
                  value={form.keywords}
                  onChange={(e) => set("keywords", e.target.value)}
                  list="keyword-examples"
                />
                <datalist id="keyword-examples">
                  {KEYWORD_EXAMPLES.map((k) => (
                    <option key={k} value={k} />
                  ))}
                </datalist>
              </Field>
              <Field label="Maximum Results">
                <Select
                  value={String(form.max_results)}
                  onChange={(e) => set("max_results", Number(e.target.value))}
                >
                  {MAX_RESULTS.map((n) => (
                    <option key={n} value={n}>
                      {n.toLocaleString("en-IN")}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Concurrency">
                <Select
                  value={String(form.concurrency)}
                  onChange={(e) => set("concurrency", Number(e.target.value))}
                >
                  {CONCURRENCY.map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </Select>
              </Field>
            </div>

            <div className="flex flex-wrap gap-2">
              {KEYWORD_EXAMPLES.map((kw) => (
                <button
                  key={kw}
                  type="button"
                  onClick={() => set("keywords", kw)}
                  className="rounded-full border border-border bg-muted/50 px-3 py-1 text-xs hover:bg-muted"
                >
                  {kw}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap gap-2 border-t border-border pt-4">
              <Button
                disabled={!canOperate || createMutation.isPending || !form.keywords}
                onClick={() => createMutation.mutate()}
              >
                <Play className="h-4 w-4" />
                Start Discovery
              </Button>
              <Button
                variant="outline"
                disabled={!canOperate || !lastJobId}
                onClick={() => lastJobId && actionMutation.mutate({ id: lastJobId, action: "pause" })}
              >
                <Pause className="h-4 w-4" />
                Pause
              </Button>
              <Button
                variant="secondary"
                disabled={!canOperate || !lastJobId}
                onClick={() => lastJobId && actionMutation.mutate({ id: lastJobId, action: "resume" })}
              >
                <Play className="h-4 w-4" />
                Resume
              </Button>
              <Button
                variant="destructive"
                disabled={!canOperate || !lastJobId}
                onClick={() => lastJobId && actionMutation.mutate({ id: lastJobId, action: "stop" })}
              >
                <Square className="h-4 w-4" />
                Stop
              </Button>
            </div>

            <p className="text-xs text-muted-foreground">
              Jobs are queued to Redis workers. While a job is running you will see{" "}
              <span className="font-medium text-foreground">Scraping is in progress</span> at the
              top of every page. Google Maps discovery runs first, then website enrichment.
              Progress checkpoints enable pause, resume, and recovery after interruption.
            </p>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}

function Field({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      {children}
    </div>
  );
}
