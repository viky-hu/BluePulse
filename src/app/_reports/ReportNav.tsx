"use client";
// AIHOT ReportNav (MIT). Copyright (c) 2026 数字生命卡兹克.
import { PillTabs } from "../_components/feed/PillTabs";
import { IconChevronRight } from "../_components/feed/icons";
import { useMainShell } from "../_components/home/MainShell";
import type { ReportKind, ReportNavigationEntry } from "./_types";
import { archiveGroups, archiveMark, chipLabel, KIND_LABEL, reportPath } from "./format";
import { ReportLink } from "./ReportLayout";
import styles from "./reports.module.css";

export function KindSwitch({ kind, phone = false }: { kind: ReportKind; phone?: boolean }) {
  const { href } = useMainShell();
  return <div className={phone ? styles.phoneKind : undefined}><PillTabs label="切换周报、月报" active={kind} size={phone ? "sm" : "md"} fill={!phone} items={[
    { key: "weekly", label: "周报", to: href("/weekly"), prefetch: "intent", resetScroll: true },
    { key: "monthly", label: "月报", to: href("/monthly"), prefetch: "intent", resetScroll: true },
  ]} /></div>;
}
export function ReportArchive({ kind, index, current }: { kind: ReportKind; index: ReportNavigationEntry[]; current: string | null }) {
  const groups = archiveGroups(kind, index);
  return <aside className={styles.archive}>
    <div className="pb-4 pt-8"><KindSwitch kind={kind} /></div>
    <div className="border-b border-line-strong pb-2 pl-1 text-[11.5px] font-semibold tracking-[0.3em] text-ink">往期</div>
    <nav aria-label={`${KIND_LABEL[kind]}历史`} className={styles.archiveList}>{groups.map(g => <details key={g.id} open className="disclosure group/month border-b border-line">
      <summary className="flex h-11 items-center gap-1.5 pl-1 pr-1.5 text-[13px] text-ink transition-colors hover:text-accent"><IconChevronRight size={14} className="text-ink-4 transition-transform duration-200 group-open/month:rotate-90" /><span className="flex-1 font-semibold">{g.label}</span><span className="num text-[11.5px] text-ink-4">{g.entries.length}</span></summary>
      <ul className="space-y-0.5 pb-3">{g.entries.map(e => {
        const on = e.key === current, mark = archiveMark(kind, e.key);
        return <li key={e.key}><ReportLink to={reportPath(kind, e.key)} aria-current={on ? "page" : undefined} title={e.title ?? undefined} className={`group flex gap-3 rounded-tile py-2.5 pl-2.5 pr-2 transition-colors ${on ? "bg-accent-soft" : "hover:bg-bg-sunk"}`}>
          <span className="flex w-8 shrink-0 flex-col items-center"><span className={`num text-[19px] font-black leading-none tracking-[-0.03em] ${on ? "text-accent" : "text-ink"}`}>{mark.big}</span>{mark.small && <span className="mt-1 whitespace-nowrap text-[10px] leading-none text-ink-4">{mark.small}</span>}</span>
          <span className={`line-clamp-2 min-w-0 text-[12.5px] leading-[18px] ${on ? "font-semibold text-ink" : "text-ink-2"}`}>{e.title ?? `${KIND_LABEL[kind]} ${e.key}`}</span>
        </ReportLink></li>;
      })}</ul>
    </details>)}</nav>
  </aside>;
}
export function ReportPhoneNav({ kind, index, current }: { kind: ReportKind; index: ReportNavigationEntry[]; current: string | null }) {
  if (!index.length) return null;
  const chip = "inline-flex h-11 shrink-0 items-center rounded-full border px-4 text-[13px] transition-colors";
  return <nav aria-label={`最近的${KIND_LABEL[kind]}`} className={styles.recent}>
    {index.slice(0, 3).map(e => <ReportLink key={e.key} to={reportPath(kind, e.key)} aria-current={e.key === current ? "page" : undefined} className={`${chip} ${e.key === current ? "border-ink bg-ink font-semibold text-bg" : "border-line-strong bg-surface text-ink-2"}`}>{chipLabel(kind, e.key, index)}</ReportLink>)}
    {index.length > 3 && <ReportLink to="#report-history" className={`${chip} border-line-strong bg-surface text-ink-2`}>更早</ReportLink>}
  </nav>;
}
