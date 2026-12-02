// AIHOT report page-reuse adapted to Pulse's shared deadline lifecycle (MIT).
// Copyright (c) 2026 数字生命卡兹克. See THIRD_PARTY_NOTICES.md.
import { createTimedPageCache } from "../_lib/page-cache.ts";
import { responseDeadline } from "../_lib/http-cache.ts";
import { canonicalHref } from "../_components/home/home-routes.ts";
import { reportRoute } from "./_route.ts";
import { parseReportDetail, parseReportLatest, parseReportNavigation } from "./_data.ts";
import { mockReportBundle } from "./_mock.ts";
import type { ReportDetail, ReportNavigationEntry } from "./_types";

export interface ReportData {
  key: string;
  status: "loading" | "ready" | "unavailable" | "error" | "not-found";
  report: ReportDetail | null;
  index: ReportNavigationEntry[];
  expiresAt: number;
  error: string | null;
}
const pages = createTimedPageCache<ReportData>(120_000, 16);
const cacheKey = (key: string, mock: boolean) => `${mock ? "mock" : "live"}:${canonicalHref(key)}`;
export const emptyReportData = (key: string): ReportData => ({ key: canonicalHref(key), status: "loading", report: null, index: [], expiresAt: 0, error: null });
export const getCachedReportPage = (key: string, mock: boolean) => pages.get(cacheKey(key, mock)) ?? null;
export const invalidateReportPage = (key: string, mock: boolean) => pages.invalidate(cacheKey(key, mock));
export function reportDeadline(headers: Headers, capMs: number, now = Date.now()) { return responseDeadline(headers, now, capMs); }
class ReadFailure extends Error {
  status: number;
  endpoint: string;
  constructor(status: number, endpoint: string) { super(`刊期读取失败（${status}）。`); this.status = status; this.endpoint = endpoint; }
}
async function read<T>(base: string, endpoint: string, parse: (value: unknown) => T, capMs: number) {
  const response = await fetch(`${base}${endpoint}`, { cache: "no-store", signal: AbortSignal.timeout(12_000) });
  if (!response.ok) throw new ReadFailure(response.status, endpoint);
  return { value: parse(await response.json()), expiresAt: reportDeadline(response.headers, capMs) };
}
export async function loadReportPage(key: string, mock: boolean, force = false): Promise<ReportData> {
  return pages.load(cacheKey(key, mock), async (): Promise<ReportData> => {
    const data = emptyReportData(key), route = reportRoute(new URL(data.key, "https://pulse.local").pathname);
    if (!route) return { ...data, status: "not-found" };
    const label = route.kind === "weekly" ? "周报" : "月报";
    const base = `/api/bluepulse/site/reports/${route.kind}`;
    try {
      if (mock) {
        const bundle = mockReportBundle(route);
        if (!bundle) return { ...data, status: "not-found", error: `未找到这期${label}。` };
        Object.assign(data, bundle);
        data.expiresAt = Date.now() + (route.page === "detail" ? 120_000 : 60_000);
      } else if (route.page === "latest") {
        const result = await read(base, "/latest-page", v => parseReportLatest(v, route.kind), 60_000);
        Object.assign(data, result.value);
        data.expiresAt = result.expiresAt;
      } else {
        const [reportRead, indexRead] = await Promise.allSettled([
          read(base, `/${route.key}`, v => parseReportDetail(v, route.kind), 120_000),
          read(base, `/navigation/${route.key}`, v => parseReportNavigation(v, route.kind), 60_000),
        ]);
        // Navigation must exist before a detail 404 can mean a missing edition.
        if (indexRead.status === "rejected") throw indexRead.reason;
        if (reportRead.status === "rejected") throw reportRead.reason;
        if (reportRead.value.value.key !== route.key) throw new Error("刊期数据格式异常，请稍后重试。");
        data.report = reportRead.value.value;
        data.index = indexRead.value.value.items;
        data.expiresAt = Math.min(reportRead.value.expiresAt, indexRead.value.expiresAt);
      }
      data.status = "ready";
    } catch (error) {
      data.report = null; data.index = []; data.expiresAt = 0;
      data.status = error instanceof ReadFailure && error.status === 404
        ? (route.page === "detail" && error.endpoint === `/${route.key}` ? "not-found" : "unavailable") : "error";
      data.error = data.status === "unavailable" ? `${label}服务尚未接入。` : data.status === "not-found" ? `这期${label}尚未发布。` : `${label}暂时无法载入，请稍后重试。`;
    }
    return data;
  }, { force, shouldCache: r => r.status === "ready", expiresAt: r => r.expiresAt });
}
