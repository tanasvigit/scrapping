import { Outlet } from "@tanstack/react-router";
import { Toaster } from "sonner";
import { ScrapingStatusBanner } from "@/components/ScrapingStatusBanner";
import { Sidebar } from "@/components/layout/Sidebar";
import { useScrapingStatus } from "@/hooks";
import { useAuthStore } from "@/store/auth";
import { cn } from "@/utils/cn";

export function AppLayout() {
  const collapsed = useAuthStore((s) => s.sidebarCollapsed);
  const { activeJobs } = useScrapingStatus();

  return (
    <div className="min-h-screen">
      <Sidebar />
      <main
        className={cn(
          "min-h-screen transition-all duration-300",
          collapsed ? "pl-[72px]" : "pl-64"
        )}
      >
        <div className="mx-auto max-w-[1600px] p-4 md:p-6 lg:p-8">
          <ScrapingStatusBanner jobs={activeJobs} />
          <Outlet />
        </div>
      </main>
      <Toaster richColors position="top-right" closeButton />
    </div>
  );
}
