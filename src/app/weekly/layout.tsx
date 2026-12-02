import type { Metadata } from "next";
import { ReportPage } from "../_reports/ReportPage";
export const metadata: Metadata = { title: "AI周报 · Pulse", description: "按周集中回顾国内外警务科技与实战进展。" };
export default function Layout({ children }: LayoutProps<"/weekly">) { return <><ReportPage />{children}</>; }
