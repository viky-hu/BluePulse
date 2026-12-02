"use client";
// AIHOT report loaders adapted to Pulse's shared-shell lifecycle (MIT).
// Copyright (c) 2026 数字生命卡兹克. See THIRD_PARTY_NOTICES.md.
import { useEffect, useRef, useState } from "react";
import { RouteReady, useMainShell } from "../_components/home/MainShell";
import { emptyReportData, getCachedReportPage, invalidateReportPage, loadReportPage } from "./_cache";
import { reportRoute } from "./_route";
import { reportOutline } from "./_paper";
import { ReportLayout } from "./ReportLayout";
import { ReportPaper } from "./ReportPaper";
import { KIND_LABEL } from "./format";
import styles from "./reports.module.css";

export function ReportPage() {
  const shell = useMainShell();
  const [loaded, setLoaded] = useState(() => getCachedReportPage(shell.routeKey, shell.mock) ?? emptyReportData(shell.routeKey));
  const [retry, setRetry] = useState(0);
  const previous = useRef({ key: shell.routeKey, refresh: shell.refreshRevision, retry: 0 });
  useEffect(() => {
    if (shell.activation.key !== shell.routeKey) return;
    const key = shell.routeKey, last = previous.current;
    const force = last.key === key && (last.refresh !== shell.refreshRevision || last.retry !== retry);
    previous.current = { key, refresh: shell.refreshRevision, retry };
    let live = true;
    queueMicrotask(() => {
      if (!live) return;
      if (force) setLoaded(emptyReportData(key));
      void loadReportPage(key, shell.mock, force).then(data => { if (live) setLoaded(data); });
    });
    return () => { live = false; };
  }, [shell.activation.key, shell.routeKey, shell.mock, shell.refreshRevision, retry]);
  const route = reportRoute(shell.pathname);
  const data = loaded.key === shell.routeKey ? loaded : getCachedReportPage(shell.routeKey, shell.mock) ?? emptyReportData(shell.routeKey);
  if (!route) return <RouteReady />;
  const label = KIND_LABEL[route.kind], report = data.report;
  const again = () => { invalidateReportPage(shell.routeKey, shell.mock); setLoaded(emptyReportData(shell.routeKey)); setRetry(n => n + 1); };
  const state = data.status === "unavailable" ? `${label}服务尚未接入` : data.status === "not-found" ? `未找到这期${label}` : `${label}暂时无法载入`;
  return <div className={styles.page} data-report-status={data.status}>
    <RouteReady ready={data.status !== "loading"} />
    <ReportLayout key={route.kind} kind={route.kind} index={data.index} current={report?.key ?? null} outline={report ? reportOutline(report) : []}>
      {report && data.status === "ready" ? <ReportPaper key={`${report.kind}:${report.key}:${report.generatedAt}`} report={report} index={data.index} />
        : data.status === "loading" ? <div className={styles.empty} role="status"><h2>正在读取{label}…</h2></div>
        : data.status === "ready" ? <div className={styles.empty}><h2>还没有发布警务科技{label}</h2><p>第一期发布后会出现在这里。</p></div>
        : <div className={styles.empty} role="alert"><h2>{state}</h2><p>{data.error}</p><button type="button" onClick={again}>重试</button></div>}
    </ReportLayout>
  </div>;
}
