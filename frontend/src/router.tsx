import {
  Outlet,
  createRootRoute,
  createRoute,
  createRouter,
  redirect,
} from "@tanstack/react-router";
import { AppLayout } from "@/layouts/AppLayout";
import { LoginPage } from "@/pages/LoginPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { DiscoveryPage } from "@/pages/DiscoveryPage";
import { JobsPage } from "@/pages/JobsPage";
import { ResultsPage } from "@/pages/ResultsPage";
import { ExportPage } from "@/pages/ExportPage";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { LogsPage } from "@/pages/LogsPage";
import { MonitoringPage } from "@/pages/MonitoringPage";
import { useAuthStore } from "@/store/auth";

function requireAuth() {
  const token = useAuthStore.getState().accessToken;
  if (!token) {
    throw redirect({ to: "/login" });
  }
}

function redirectIfAuth() {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    throw redirect({ to: "/dashboard" });
  }
}

const rootRoute = createRootRoute({
  component: () => <Outlet />,
});

const loginRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/login",
  beforeLoad: redirectIfAuth,
  component: LoginPage,
});

const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  beforeLoad: () => {
    throw redirect({
      to: useAuthStore.getState().accessToken ? "/dashboard" : "/login",
    });
  },
});

const appRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: "app",
  beforeLoad: requireAuth,
  component: AppLayout,
});

const dashboardRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/dashboard",
  component: DashboardPage,
});

const discoveryRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/discovery",
  component: DiscoveryPage,
});

const jobsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/jobs",
  component: JobsPage,
});

const resultsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/results",
  component: ResultsPage,
});

const exportRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/export",
  component: ExportPage,
});

const analyticsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/analytics",
  component: AnalyticsPage,
});

const monitoringRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/monitoring",
  component: MonitoringPage,
});

const settingsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/settings",
  component: SettingsPage,
});

const logsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/logs",
  component: LogsPage,
});

const routeTree = rootRoute.addChildren([
  indexRoute,
  loginRoute,
  appRoute.addChildren([
    dashboardRoute,
    discoveryRoute,
    jobsRoute,
    resultsRoute,
    exportRoute,
    analyticsRoute,
    monitoringRoute,
    settingsRoute,
    logsRoute,
  ]),
]);

export const router = createRouter({
  routeTree,
  defaultPreload: "intent",
});

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}
