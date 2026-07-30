import { Link, useRouterState } from "@tanstack/react-router";
import { motion } from "framer-motion";
import {
  Activity,
  BarChart3,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  Download,
  GraduationCap,
  LayoutDashboard,
  Moon,
  Radar,
  ScrollText,
  Settings,
  Sun,
  Table2,
  LogOut,
  Bell,
} from "lucide-react";
import { cn } from "@/utils/cn";
import { useAuthStore } from "@/store/auth";
import { Button } from "@/components/ui/button";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { notificationsApi } from "@/services";

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/discovery", label: "Lead Discovery", icon: Radar },
  { to: "/jobs", label: "Scraping Jobs", icon: Briefcase },
  { to: "/results", label: "Results", icon: Table2 },
  { to: "/export", label: "Export / Import", icon: Download },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/monitoring", label: "Monitoring", icon: Activity },
  { to: "/settings", label: "Settings", icon: Settings },
  { to: "/logs", label: "Logs", icon: ScrollText },
];

export function Sidebar() {
  const collapsed = useAuthStore((s) => s.sidebarCollapsed);
  const toggleSidebar = useAuthStore((s) => s.toggleSidebar);
  const theme = useAuthStore((s) => s.theme);
  const toggleTheme = useAuthStore((s) => s.toggleTheme);
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-40 flex flex-col border-r border-white/5 bg-sidebar text-sidebar-foreground transition-all duration-300",
        collapsed ? "w-[72px]" : "w-64"
      )}
    >
      <div className="flex h-16 items-center gap-3 border-b border-white/5 px-4">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-sidebar-accent/20 text-sidebar-accent">
          <GraduationCap className="h-5 w-5" />
        </div>
        {!collapsed && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="min-w-0"
          >
            <p className="truncate font-display text-sm font-semibold tracking-wide">
              Education Leads
            </p>
            <p className="truncate text-[11px] text-sidebar-foreground/60">
              Discovery Platform
            </p>
          </motion.div>
        )}
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        {navItems.map((item) => {
          const active =
            pathname === item.to || pathname.startsWith(`${item.to}/`);
          const Icon = item.icon;
          return (
            <Link
              key={item.to}
              to={item.to}
              className={cn(
                "group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors",
                active
                  ? "bg-sidebar-accent/15 text-sidebar-accent"
                  : "text-sidebar-foreground/70 hover:bg-sidebar-muted hover:text-sidebar-foreground"
              )}
            >
              {active && (
                <motion.span
                  layoutId="nav-active"
                  className="absolute inset-y-1 left-0 w-0.5 rounded-full bg-sidebar-accent"
                />
              )}
              <Icon className="h-4.5 w-4.5 shrink-0" />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      <div className="space-y-2 border-t border-white/5 p-3">
        <NotificationBell collapsed={collapsed} />
        {!collapsed && user && (
          <div className="rounded-lg bg-sidebar-muted px-3 py-2">
            <p className="truncate text-sm font-medium">{user.full_name}</p>
            <p className="truncate text-xs capitalize text-sidebar-foreground/60">
              {user.role}
            </p>
          </div>
        )}
        <div className={cn("flex gap-1", collapsed ? "flex-col" : "flex-row")}>
          <Button
            variant="ghost"
            size="icon"
            className="text-sidebar-foreground/70 hover:bg-sidebar-muted hover:text-sidebar-foreground"
            onClick={toggleTheme}
            title="Toggle theme"
          >
            {theme === "dark" ? (
              <Sun className="h-4 w-4" />
            ) : (
              <Moon className="h-4 w-4" />
            )}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="text-sidebar-foreground/70 hover:bg-sidebar-muted hover:text-sidebar-foreground"
            onClick={toggleSidebar}
            title="Collapse sidebar"
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="text-sidebar-foreground/70 hover:bg-sidebar-muted hover:text-sidebar-foreground"
            onClick={logout}
            title="Logout"
          >
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </aside>
  );
}

function NotificationBell({ collapsed }: { collapsed: boolean }) {
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => notificationsApi.list(true),
    refetchInterval: 20_000,
  });
  const mark = useMutation({
    mutationFn: (id: number) => notificationsApi.markRead(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const items = data?.items ?? [];
  const count = items.length;

  return (
    <div className={cn("rounded-lg", collapsed ? "px-1" : "px-2")}>
      <div className="mb-1 flex items-center gap-2 text-xs text-sidebar-foreground/70">
        <Bell className="h-3.5 w-3.5" />
        {!collapsed && <span>Alerts {count > 0 ? `(${count})` : ""}</span>}
      </div>
      {!collapsed &&
        items.slice(0, 3).map((n) => (
          <button
            key={n.id}
            type="button"
            className="mb-1 w-full rounded bg-sidebar-muted px-2 py-1.5 text-left text-[11px] hover:bg-sidebar-muted/80"
            onClick={() => mark.mutate(n.id)}
          >
            <p className="font-medium text-sidebar-foreground">{n.title}</p>
            <p className="truncate text-sidebar-foreground/60">{n.message}</p>
          </button>
        ))}
    </div>
  );
}
