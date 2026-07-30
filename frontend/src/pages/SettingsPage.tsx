import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PageLoader } from "@/components/ui/spinner";
import { settingsApi, usersApi } from "@/services";
import { getErrorMessage } from "@/services/api";
import { useAuthStore } from "@/store/auth";
import type { AppSettings } from "@/types";

export function SettingsPage() {
  const isAdmin = useAuthStore((s) => s.hasRole("admin"));
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState<AppSettings | null>(null);
  const [newUser, setNewUser] = useState({
    email: "",
    password: "",
    full_name: "",
    role: "viewer",
  });

  const { data, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: settingsApi.get,
  });

  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: () => usersApi.list({ page: 1, page_size: 50 }),
    enabled: isAdmin,
  });

  useEffect(() => {
    if (data) setDraft(data);
  }, [data]);

  const saveMutation = useMutation({
    mutationFn: () => settingsApi.update(draft!),
    onSuccess: () => {
      toast.success("Settings saved");
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const createUser = useMutation({
    mutationFn: () => usersApi.create(newUser),
    onSuccess: () => {
      toast.success("User created");
      setNewUser({ email: "", password: "", full_name: "", role: "viewer" });
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  if (isLoading || !draft) return <PageLoader />;

  const updateSection = (
    section: keyof AppSettings,
    key: string,
    value: string | number | boolean
  ) => {
    setDraft((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        [section]: { ...prev[section], [key]: value },
      };
    });
  };

  return (
    <div>
      <PageHeader
        title="Settings"
        description="Database, workers, scraping, exports, API keys, and users"
        actions={
          isAdmin ? (
            <Button onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
              Save Changes
            </Button>
          ) : undefined
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <SettingsSection
          title="Database Settings"
          section="database"
          draft={draft}
          onChange={updateSection}
          readOnly={!isAdmin}
        />
        <SettingsSection
          title="Worker Settings"
          section="worker"
          draft={draft}
          onChange={updateSection}
          readOnly={!isAdmin}
        />
        <SettingsSection
          title="Scraping Settings"
          section="scraping"
          draft={draft}
          onChange={updateSection}
          readOnly={!isAdmin}
        />
        <SettingsSection
          title="Export Settings"
          section="export"
          draft={draft}
          onChange={updateSection}
          readOnly={!isAdmin}
        />
        <SettingsSection
          title="API Keys"
          section="api_keys"
          draft={draft}
          onChange={updateSection}
          readOnly={!isAdmin}
          secret
        />

        {isAdmin && (
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>User Management</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 md:grid-cols-5">
                <Input
                  placeholder="Full name"
                  value={newUser.full_name}
                  onChange={(e) => setNewUser((u) => ({ ...u, full_name: e.target.value }))}
                />
                <Input
                  placeholder="Email"
                  value={newUser.email}
                  onChange={(e) => setNewUser((u) => ({ ...u, email: e.target.value }))}
                />
                <Input
                  placeholder="Password"
                  type="password"
                  value={newUser.password}
                  onChange={(e) => setNewUser((u) => ({ ...u, password: e.target.value }))}
                />
                <Select
                  value={newUser.role}
                  onChange={(e) => setNewUser((u) => ({ ...u, role: e.target.value }))}
                >
                  <option value="admin">Admin</option>
                  <option value="manager">Manager</option>
                  <option value="operator">Operator</option>
                  <option value="viewer">Viewer</option>
                </Select>
                <Button onClick={() => createUser.mutate()} disabled={createUser.isPending}>
                  Add User
                </Button>
              </div>
              <div className="overflow-x-auto rounded-lg border border-border">
                <table className="w-full text-sm">
                  <thead className="bg-muted/40 text-left">
                    <tr>
                      <th className="px-3 py-2">Name</th>
                      <th className="px-3 py-2">Email</th>
                      <th className="px-3 py-2">Role</th>
                      <th className="px-3 py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {usersQuery.data?.items.map((user) => (
                      <tr key={user.id} className="border-t border-border">
                        <td className="px-3 py-2">{user.full_name}</td>
                        <td className="px-3 py-2">{user.email}</td>
                        <td className="px-3 py-2 capitalize">{user.role}</td>
                        <td className="px-3 py-2">{user.is_active ? "Active" : "Inactive"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}

function SettingsSection({
  title,
  section,
  draft,
  onChange,
  readOnly,
  secret,
}: {
  title: string;
  section: keyof AppSettings;
  draft: AppSettings;
  onChange: (section: keyof AppSettings, key: string, value: string | number | boolean) => void;
  readOnly?: boolean;
  secret?: boolean;
}) {
  const entries = Object.entries(draft[section] ?? {});
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {entries.map(([key, value]) => (
          <div key={key} className="space-y-1.5">
            <Label className="capitalize">{key.replaceAll("_", " ")}</Label>
            <Input
              type={secret ? "password" : typeof value === "number" ? "number" : "text"}
              value={String(value ?? "")}
              disabled={readOnly}
              onChange={(e) => {
                const raw = e.target.value;
                const next =
                  typeof value === "number"
                    ? Number(raw)
                    : typeof value === "boolean"
                      ? raw === "true"
                      : raw;
                onChange(section, key, next);
              }}
            />
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
