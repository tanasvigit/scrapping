import { Fragment, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  flexRender,
  getCoreRowModel,
  useReactTable,
  type ColumnDef,
  type RowSelectionState,
} from "@tanstack/react-table";
import { ChevronDown, ChevronRight, ExternalLink, RefreshCw, Search, Trash2, Download } from "lucide-react";
import { toast } from "sonner";
import { Badge, statusBadgeVariant } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PageLoader } from "@/components/ui/spinner";
import { exportApi, resultsApi } from "@/services";
import { getErrorMessage } from "@/services/api";
import { useAuthStore } from "@/store/auth";
import { INDIAN_STATES } from "@/utils/cn";
import type { EducationLead } from "@/types";

export function ResultsPage() {
  const queryClient = useQueryClient();
  const canOperate = useAuthStore((s) => s.hasRole("operator", "admin"));
  const [search, setSearch] = useState("");
  const [debounced, setDebounced] = useState("");
  const [state, setState] = useState("");
  const [institutionType, setInstitutionType] = useState("");
  const [status, setStatus] = useState("");
  const [hasEmail, setHasEmail] = useState("");
  const [hasPhone, setHasPhone] = useState("");
  const [hasWebsite, setHasWebsite] = useState("");
  const [page, setPage] = useState(1);
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [rowSelection, setRowSelection] = useState<RowSelectionState>({});
  const [expanded, setExpanded] = useState<number | null>(null);

  const onSearch = (value: string) => {
    setSearch(value);
    window.clearTimeout((onSearch as { t?: number }).t);
    (onSearch as { t?: number }).t = window.setTimeout(() => {
      setDebounced(value);
      setPage(1);
    }, 300);
  };

  const { data, isLoading } = useQuery({
    queryKey: ["results", debounced, state, institutionType, status, hasEmail, hasPhone, hasWebsite, page, sortBy, sortOrder],
    queryFn: () =>
      resultsApi.list({
        search: debounced || undefined,
        state: state || undefined,
        institution_type: institutionType || undefined,
        status: status || undefined,
        has_email: hasEmail === "" ? undefined : hasEmail === "true",
        has_phone: hasPhone === "" ? undefined : hasPhone === "true",
        has_website: hasWebsite === "" ? undefined : hasWebsite === "true",
        page,
        page_size: 25,
        sort_by: sortBy,
        sort_order: sortOrder,
      }),
  });

  const bulkDelete = useMutation({
    mutationFn: (ids: number[]) => resultsApi.bulkDelete(ids),
    onSuccess: () => {
      toast.success("Selected results deleted");
      setRowSelection({});
      queryClient.invalidateQueries({ queryKey: ["results"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const bulkRevalidate = useMutation({
    mutationFn: (ids: number[]) => resultsApi.bulkRevalidate(ids, "full"),
    onSuccess: () => {
      toast.success("Bulk revalidation finished");
      queryClient.invalidateQueries({ queryKey: ["results"] });
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const bulkExport = useMutation({
    mutationFn: (ids: number[]) => exportApi.create({ format: "xlsx", ids }),
    onSuccess: async (job) => {
      toast.success(`Exported ${job.row_count} selected rows`);
      try {
        await exportApi.download(job.id, job.format);
      } catch (err) {
        toast.error(getErrorMessage(err));
      }
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const bulkCrawl = useMutation({
    mutationFn: (ids: number[]) => resultsApi.bulkCrawl(ids),
    onSuccess: () => toast.success("Website crawls enqueued"),
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const columns = useMemo<ColumnDef<EducationLead>[]>(
    () => [
      {
        id: "select",
        header: ({ table }) => (
          <input
            type="checkbox"
            checked={table.getIsAllPageRowsSelected()}
            onChange={table.getToggleAllPageRowsSelectedHandler()}
          />
        ),
        cell: ({ row }) => (
          <input
            type="checkbox"
            checked={row.getIsSelected()}
            onChange={row.getToggleSelectedHandler()}
          />
        ),
      },
      {
        id: "expand",
        cell: ({ row }) => (
          <button
            type="button"
            onClick={() =>
              setExpanded((id) => (id === row.original.id ? null : row.original.id))
            }
          >
            {expanded === row.original.id ? (
              <ChevronDown className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
          </button>
        ),
      },
      {
        accessorKey: "institution_name",
        header: () => (
          <Sortable label="Institution Name" col="institution_name" sortBy={sortBy} sortOrder={sortOrder} setSortBy={setSortBy} setSortOrder={setSortOrder} />
        ),
      },
      { accessorKey: "institution_type", header: "Type" },
      {
        accessorKey: "website",
        header: "Website",
        cell: ({ getValue }) => {
          const url = getValue<string | null>();
          if (!url) return "—";
          return (
            <a
              href={url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-primary hover:underline"
            >
              Visit <ExternalLink className="h-3 w-3" />
            </a>
          );
        },
      },
      { accessorKey: "primary_email", header: "Primary Email", cell: ({ getValue }) => getValue() || "—" },
      { accessorKey: "primary_phone", header: "Primary Phone", cell: ({ getValue }) => getValue() || "—" },
      { accessorKey: "city", header: "City", cell: ({ getValue }) => getValue() || "—" },
      { accessorKey: "state", header: "State", cell: ({ getValue }) => getValue() || "—" },
      { accessorKey: "country", header: "Country" },
      {
        accessorKey: "status",
        header: "Status",
        cell: ({ getValue }) => {
          const s = String(getValue());
          return <Badge variant={statusBadgeVariant(s)}>{s}</Badge>;
        },
      },
    ],
    [expanded, sortBy, sortOrder]
  );

  const table = useReactTable({
    data: data?.items ?? [],
    columns,
    state: { rowSelection },
    enableRowSelection: true,
    onRowSelectionChange: setRowSelection,
    getCoreRowModel: getCoreRowModel(),
    getRowId: (row) => String(row.id),
  });

  const selectedIds = table.getSelectedRowModel().rows.map((r) => r.original.id);

  return (
    <div>
      <PageHeader
        title="Results"
        description="Search, filter, and manage discovered educational institutions"
        actions={
          canOperate && selectedIds.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="outline" onClick={() => bulkExport.mutate(selectedIds)}>
                <Download className="h-4 w-4" /> Export
              </Button>
              <Button size="sm" variant="secondary" onClick={() => bulkRevalidate.mutate(selectedIds)}>
                <RefreshCw className="h-4 w-4" /> Revalidate
              </Button>
              <Button size="sm" variant="outline" onClick={() => bulkCrawl.mutate(selectedIds)}>
                Crawl Sites
              </Button>
              <Button size="sm" variant="destructive" onClick={() => bulkDelete.mutate(selectedIds)}>
                <Trash2 className="h-4 w-4" /> Delete ({selectedIds.length})
              </Button>
            </div>
          ) : undefined
        }
      />

      <Card className="mb-4">
        <CardContent className="grid gap-3 p-4 md:grid-cols-2 xl:grid-cols-4 2xl:grid-cols-7">
          <div className="relative xl:col-span-2">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              className="pl-9"
              placeholder="Search name, email, phone, city, website…"
              value={search}
              onChange={(e) => onSearch(e.target.value)}
            />
          </div>
          <Select value={institutionType} onChange={(e) => { setInstitutionType(e.target.value); setPage(1); }}>
            <option value="">All types</option>
            <option value="school">School</option>
            <option value="college">College</option>
            <option value="university">University</option>
            <option value="other">Other</option>
          </Select>
          <Select value={state} onChange={(e) => { setState(e.target.value); setPage(1); }}>
            <option value="">All states</option>
            {INDIAN_STATES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </Select>
          <Select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">All statuses</option>
            <option value="new">New</option>
            <option value="enriched">Enriched</option>
            <option value="verified">Verified</option>
            <option value="invalid">Invalid</option>
            <option value="duplicate">Duplicate</option>
          </Select>
          <Select value={hasEmail} onChange={(e) => { setHasEmail(e.target.value); setPage(1); }}>
            <option value="">Email: any</option>
            <option value="true">Has email</option>
            <option value="false">No email</option>
          </Select>
          <Select value={hasPhone} onChange={(e) => { setHasPhone(e.target.value); setPage(1); }}>
            <option value="">Phone: any</option>
            <option value="true">Has phone</option>
            <option value="false">No phone</option>
          </Select>
          <Select value={hasWebsite} onChange={(e) => { setHasWebsite(e.target.value); setPage(1); }}>
            <option value="">Website: any</option>
            <option value="true">Has website</option>
            <option value="false">No website</option>
          </Select>
        </CardContent>
      </Card>

      {isLoading && <PageLoader />}

      {!isLoading && (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[1100px] text-left text-sm">
              <thead className="border-b border-border bg-muted/40">
                {table.getHeaderGroups().map((hg) => (
                  <tr key={hg.id}>
                    {hg.headers.map((h) => (
                      <th key={h.id} className="px-3 py-3 font-medium text-muted-foreground">
                        {h.isPlaceholder ? null : flexRender(h.column.columnDef.header, h.getContext())}
                      </th>
                    ))}
                  </tr>
                ))}
              </thead>
              <tbody>
                {table.getRowModel().rows.map((row) => (
                  <Fragment key={row.id}>
                    <tr className="border-b border-border hover:bg-muted/30">
                      {row.getVisibleCells().map((cell) => (
                        <td key={cell.id} className="px-3 py-3 align-middle">
                          {flexRender(cell.column.columnDef.cell, cell.getContext())}
                        </td>
                      ))}
                    </tr>
                    {expanded === row.original.id && (
                      <tr className="border-b border-border bg-muted/20">
                        <td colSpan={columns.length} className="px-4 py-4">
                          <div className="grid gap-3 text-sm md:grid-cols-3">
                            <Detail label="Address" value={row.original.address} />
                            <Detail label="Postal Code" value={row.original.postal_code} />
                            <Detail label="Google Maps" value={row.original.google_maps_url} link />
                            <Detail
                              label="Additional Emails"
                              value={row.original.additional_emails?.join(", ")}
                            />
                            <Detail
                              label="Additional Phones"
                              value={row.original.additional_phones?.join(", ")}
                            />
                            <Detail label="Source URL" value={row.original.source_url} link />
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between border-t border-border px-4 py-3 text-sm">
            <span className="text-muted-foreground">
              {data?.total ?? 0} total · page {data?.page ?? 1} of {data?.total_pages ?? 1}
            </span>
            <div className="flex gap-2">
              <Button
                size="sm"
                variant="outline"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                Previous
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={!data || page >= (data.total_pages ?? 1)}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}

function Sortable({
  label,
  col,
  sortBy,
  sortOrder,
  setSortBy,
  setSortOrder,
}: {
  label: string;
  col: string;
  sortBy: string;
  sortOrder: string;
  setSortBy: (v: string) => void;
  setSortOrder: (v: "asc" | "desc") => void;
}) {
  return (
    <button
      type="button"
      className="hover:text-foreground"
      onClick={() => {
        if (sortBy === col) setSortOrder(sortOrder === "asc" ? "desc" : "asc");
        else {
          setSortBy(col);
          setSortOrder("asc");
        }
      }}
    >
      {label} {sortBy === col ? (sortOrder === "asc" ? "↑" : "↓") : ""}
    </button>
  );
}

function Detail({
  label,
  value,
  link,
}: {
  label: string;
  value?: string | null;
  link?: boolean;
}) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      {link && value ? (
        <a href={value} target="_blank" rel="noreferrer" className="text-primary hover:underline break-all">
          {value}
        </a>
      ) : (
        <p className="break-all">{value || "—"}</p>
      )}
    </div>
  );
}
