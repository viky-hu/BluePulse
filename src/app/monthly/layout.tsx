import type { Metadata } from "next";
import { ReportPage } from "../_reports/ReportPage";
export const metadata: Metadata = { title: "AI月报 · Pulse", description: "按月集中回顾国内外警务科技与实战进展。" };
export default function Layout({ children }: LayoutProps<"/monthly">) { return <><ReportPage />{children}</>; }
