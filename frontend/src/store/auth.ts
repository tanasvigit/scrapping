import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { TokenPayload, UserRole } from "@/types";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: TokenPayload | null;
  theme: "light" | "dark";
  sidebarCollapsed: boolean;
  setTokens: (access: string, refresh: string) => void;
  setUser: (user: TokenPayload | null) => void;
  logout: () => void;
  toggleTheme: () => void;
  setTheme: (theme: "light" | "dark") => void;
  toggleSidebar: () => void;
  hasRole: (...roles: UserRole[]) => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      theme: "light",
      sidebarCollapsed: false,
      setTokens: (access, refresh) =>
        set({ accessToken: access, refreshToken: refresh }),
      setUser: (user) => set({ user }),
      logout: () =>
        set({ accessToken: null, refreshToken: null, user: null }),
      toggleTheme: () =>
        set((s) => {
          const theme = s.theme === "light" ? "dark" : "light";
          document.documentElement.classList.toggle("dark", theme === "dark");
          return { theme };
        }),
      setTheme: (theme) => {
        document.documentElement.classList.toggle("dark", theme === "dark");
        set({ theme });
      },
      toggleSidebar: () =>
        set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      hasRole: (...roles) => {
        const user = get().user;
        if (!user) return false;
        if (user.role === "admin") return true;
        return roles.includes(user.role);
      },
    }),
    { name: "eldp-auth" }
  )
);
