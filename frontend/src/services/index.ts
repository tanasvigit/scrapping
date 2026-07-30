import { api } from "./api";
import type {
  AppLog,
  AppSettings,
  AuthTokens,
  DashboardResponse,
  DiscoveryFormValues,
  DiscoveryJob,
  EducationLead,
  ExportJob,
  Paginated,
  TokenPayload,
  User,
} from "@/types";

export const authApi = {
  login: (email: string, password: string) =>
    api.post<AuthTokens>("/auth/login", { email, password }).then((r) => r.data),
  me: () => api.get<TokenPayload>("/auth/me").then((r) => r.data),
  logout: () => api.post("/auth/logout").then((r) => r.data),
};

export const dashboardApi = {
  stats: () =>
    api.get<DashboardResponse>("/dashboard/stats").then((r) => r.data),
};

export const analyticsApi = {
  overview: () => api.get<Record<string, number | string>>("/analytics/overview").then((r) => r.data),
  byState: () =>
    api.get<{ items: { label: string; value: number }[] }>("/analytics/charts/by-state").then((r) => r.data),
  byType: () =>
    api.get<{ items: { label: string; value: number }[] }>("/analytics/charts/by-type").then((r) => r.data),
  trend: (days = 30) =>
    api
      .get<{ items: { date: string; value: number }[] }>("/analytics/charts/discovery-trend", {
        params: { days },
      })
      .then((r) => r.data),
  jobSuccess: () =>
    api.get<{ items: { label: string; value: number }[] }>("/analytics/charts/job-success").then((r) => r.data),
  coverage: () =>
    api
      .get<{
        email: { label: string; value: number }[];
        phone: { label: string; value: number }[];
        website: { label: string; value: number }[];
      }>("/analytics/charts/coverage")
      .then((r) => r.data),
};

export const discoveriesApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<Paginated<DiscoveryJob>>("/discoveries", { params }).then((r) => r.data),
  get: (id: number) => api.get<DiscoveryJob>(`/discoveries/${id}`).then((r) => r.data),
  create: (data: DiscoveryFormValues) =>
    api.post<DiscoveryJob>("/discoveries", data).then((r) => r.data),
  action: (id: number, action: "pause" | "resume" | "stop") =>
    api.post<DiscoveryJob>(`/discoveries/${id}/actions`, { action }).then((r) => r.data),
  remove: (id: number) => api.delete(`/discoveries/${id}`).then((r) => r.data),
};

export const resultsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<Paginated<EducationLead>>("/results", { params }).then((r) => r.data),
  get: (id: number) => api.get<EducationLead>(`/results/${id}`).then((r) => r.data),
  update: (id: number, data: Partial<EducationLead>) =>
    api.put<EducationLead>(`/results/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/results/${id}`).then((r) => r.data),
  bulkDelete: (ids: number[]) =>
    api.post("/results/bulk-delete", { ids }).then((r) => r.data),
  bulkUpdate: (ids: number[], fields: Record<string, unknown>) =>
    api.post("/results/bulk-update", { ids, fields }).then((r) => r.data),
  bulkRevalidate: (ids: number[], mode = "full") =>
    api.post("/results/bulk-revalidate", { ids, mode }).then((r) => r.data),
  bulkCrawl: (ids: number[]) =>
    api.post("/results/bulk-crawl", { ids }).then((r) => r.data),
  revalidate: (id: number, mode = "full") =>
    api.post(`/results/${id}/revalidate`, null, { params: { mode } }).then((r) => r.data),
};

export const exportApi = {
  create: (payload: {
    format: string;
    filters?: Record<string, unknown>;
    columns?: string[];
    ids?: number[];
  }) => api.post<ExportJob & { download_url?: string }>("/export", payload).then((r) => r.data),
  list: () =>
    api.get<{ items: Array<ExportJob & { download_url?: string }> }>("/export").then((r) => r.data),
  download: async (id: number, format = "csv") => {
    const response = await api.get(`/export/${id}/download`, { responseType: "blob" });
    const blob = new Blob([response.data]);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `export_${id}.${format === "xlsx" ? "xlsx" : format}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};

export const importApi = {
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api
      .post<{ created: number; merged: number; skipped: number; total: number }>("/import", form, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },
};

export const monitoringApi = {
  snapshot: () => api.get<Record<string, unknown>>("/monitoring").then((r) => r.data),
};

export const notificationsApi = {
  list: (unreadOnly = false) =>
    api
      .get<{
        items: Array<{
          id: number;
          type: string;
          title: string;
          message: string;
          severity: string;
          is_read: boolean;
          created_at: string;
        }>;
      }>("/notifications", { params: { unread_only: unreadOnly } })
      .then((r) => r.data),
  markRead: (id: number) => api.post(`/notifications/${id}/read`).then((r) => r.data),
};

export const schedulesApi = {
  list: () => api.get<{ items: Array<Record<string, unknown>> }>("/schedules").then((r) => r.data),
  create: (data: Record<string, unknown>) =>
    api.post("/schedules", data).then((r) => r.data),
  update: (id: number, data: Record<string, unknown>) =>
    api.put(`/schedules/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/schedules/${id}`).then((r) => r.data),
};

export const backupsApi = {
  list: () => api.get<{ items: Array<Record<string, unknown>> }>("/backups").then((r) => r.data),
  create: () => api.post("/backups").then((r) => r.data),
};

export const settingsApi = {
  get: () => api.get<AppSettings>("/settings").then((r) => r.data),
  update: (data: Partial<AppSettings>) =>
    api.put<AppSettings>("/settings", data).then((r) => r.data),
};

export const logsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<Paginated<AppLog>>("/logs", { params }).then((r) => r.data),
};

export const usersApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<Paginated<User>>("/users", { params }).then((r) => r.data),
  create: (data: {
    email: string;
    password: string;
    full_name: string;
    role: string;
  }) => api.post<User>("/users", data).then((r) => r.data),
  update: (id: number, data: Partial<User> & { password?: string }) =>
    api.put<User>(`/users/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/users/${id}`).then((r) => r.data),
};
