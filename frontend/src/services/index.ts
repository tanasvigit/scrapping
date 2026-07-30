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

export const discoveriesApi = {
  list: (params?: Record<string, unknown>) =>
    api
      .get<Paginated<DiscoveryJob>>("/discoveries", { params })
      .then((r) => r.data),
  get: (id: number) =>
    api.get<DiscoveryJob>(`/discoveries/${id}`).then((r) => r.data),
  create: (data: DiscoveryFormValues) =>
    api.post<DiscoveryJob>("/discoveries", data).then((r) => r.data),
  action: (id: number, action: "pause" | "resume" | "stop") =>
    api
      .post<DiscoveryJob>(`/discoveries/${id}/actions`, { action })
      .then((r) => r.data),
  remove: (id: number) =>
    api.delete(`/discoveries/${id}`).then((r) => r.data),
};

export const resultsApi = {
  list: (params?: Record<string, unknown>) =>
    api
      .get<Paginated<EducationLead>>("/results", { params })
      .then((r) => r.data),
  get: (id: number) =>
    api.get<EducationLead>(`/results/${id}`).then((r) => r.data),
  update: (id: number, data: Partial<EducationLead>) =>
    api.put<EducationLead>(`/results/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/results/${id}`).then((r) => r.data),
  bulkDelete: (ids: number[]) =>
    api.post("/results/bulk-delete", { ids }).then((r) => r.data),
};

export const exportApi = {
  create: (payload: {
    format: string;
    filters?: Record<string, unknown>;
    columns?: string[];
  }) => api.post<ExportJob>("/export", payload).then((r) => r.data),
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
