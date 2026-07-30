import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";
import { cn, formatNumber } from "@/utils/cn";
import { Card, CardContent } from "./card";

export function StatCard({
  title,
  value,
  icon: Icon,
  trend,
  accent = "primary",
  delay = 0,
}: {
  title: string;
  value: number | string;
  icon: LucideIcon;
  trend?: string;
  accent?: "primary" | "accent" | "success" | "warning" | "danger";
  delay?: number;
}) {
  const accents = {
    primary: "from-teal-500/15 to-transparent text-primary",
    accent: "from-orange-500/15 to-transparent text-accent",
    success: "from-emerald-500/15 to-transparent text-success",
    warning: "from-amber-500/15 to-transparent text-warning",
    danger: "from-red-500/15 to-transparent text-destructive",
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay }}
    >
      <Card className="overflow-hidden">
        <CardContent className="relative p-5">
          <div
            className={cn(
              "pointer-events-none absolute inset-0 bg-gradient-to-br",
              accents[accent]
            )}
          />
          <div className="relative flex items-start justify-between">
            <div>
              <p className="text-sm text-muted-foreground">{title}</p>
              <p className="mt-2 font-display text-2xl font-semibold tracking-tight">
                {typeof value === "number" ? formatNumber(value) : value}
              </p>
              {trend && (
                <p className="mt-1 text-xs text-muted-foreground">{trend}</p>
              )}
            </div>
            <div
              className={cn(
                "rounded-lg bg-card/80 p-2.5 shadow-sm ring-1 ring-border",
                accents[accent].split(" ").pop()
              )}
            >
              <Icon className="h-5 w-5" />
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
