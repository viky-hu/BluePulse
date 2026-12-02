import { isoWeekRange, monthRange } from "./_time.ts";
import type { ReportKind } from "./_types";

export function isReportKey(kind: ReportKind, value: unknown): value is string {
  return typeof value === "string" && (kind === "weekly" ? isoWeekRange(value) !== null : monthRange(value) !== null);
}
export type ReportRoute = { kind: ReportKind; page: "latest" } | { kind: ReportKind; page: "detail"; key: string };
export function reportRoute(pathname: string): ReportRoute | null {
  const match = /^\/(weekly|monthly)(?:\/([^/]+))?$/.exec(pathname);
  if (!match) return null;
  const kind = match[1] as ReportKind, key = match[2];
  if (!key) return { kind, page: "latest" };
  return isReportKey(kind, key) ? { kind, page: "detail", key } : null;
}
