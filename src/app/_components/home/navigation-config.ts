/** AIHOT supplies UI patterns; only README's explicit selection supplies Pulse's menu items. */
export type MenuIcon = "bolt" | "list" | "flame" | "doc" | "plug" | "heart" | "history" | "message" | "bookmark";
export type MenuItem = { href: string; label: string; icon: MenuIcon };

export const MENU_SECTIONS: readonly { title: string; items: readonly MenuItem[] }[] = [
  { title: "内容", items: [
    { href: "/", label: "精选", icon: "bolt" },
    { href: "/all", label: "全部动态", icon: "list" },
    { href: "/weekly", label: "AI周报", icon: "doc" },
    { href: "/starred", label: "收藏", icon: "bookmark" },
  ] },
  { title: "更多", items: [
    { href: "/agent", label: "Agent 接入", icon: "plug" },
    { href: "/about", label: "关于", icon: "heart" },
    { href: "/changelog", label: "更新日志", icon: "history" },
    { href: "/feedback", label: "反馈", icon: "message" },
  ] },
];

export const SECTION_PAGES = {
  "/agent": { title: "Agent 接入", description: "通过匿名只读 HTTP 查询公开警务科技资讯。", status: "HTTP 接入说明与 JSON 查询已提供；可用性以实际接口响应为准。" },
  "/about": { title: "关于 Pulse", description: "国内外警务科技情报系统。", status: "" },
  "/changelog": { title: "更新日志", description: "记录 Pulse 的功能改进与更新。", status: "" },
  "/feedback": { title: "反馈", description: "帮助 Pulse 改进内容与阅读体验。", status: "反馈渠道正在建设中。" },
} as const;

export type SectionPath = keyof typeof SECTION_PAGES;
export function isSectionPath(pathname: string): pathname is SectionPath {
  return Object.hasOwn(SECTION_PAGES, pathname);
}

export function isMenuItemActive(href: string, pathname: string): boolean {
  if (href === "/weekly" && (pathname === "/monthly" || pathname.startsWith("/monthly/"))) return true;
  if (href === "/") return pathname === "/";
  if (href === "/all" && pathname === "/articles") return true;
  return pathname === href || pathname.startsWith(`${href}/`);
}
