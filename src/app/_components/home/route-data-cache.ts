import { getCachedAboutStats, invalidateAboutStats, loadAboutStats } from "../../about/_cache";
import { hasCachedHomeFeed, invalidateHomeFeed, prefetchHomeRoute } from "./home-feed-cache";
import { getCachedAllFeed, invalidateAllFeed, loadAllFeed } from "../../all/_cache";
import { getCachedFeaturedFeed, invalidateFeaturedFeed, loadFeaturedFeed } from "../featured/_cache";
import { getCachedReportPage, invalidateReportPage, loadReportPage } from "../../_reports/_cache";
import { reportRoute } from "../../_reports/_route";
import { articleRoute } from "../../articles/_reader/route";
import { getCachedArticle, invalidateArticle, loadArticle } from "../../articles/_reader/cache";

export function hasCachedRouteData(key: string, mock: boolean): boolean {
  if (articleRoute(key)) return getCachedArticle(key, mock) !== null;
  if (reportRoute(new URL(key, "https://pulse.local").pathname)) return getCachedReportPage(key, mock) !== null;
  if (new URL(key, "https://pulse.local").pathname === "/") return getCachedFeaturedFeed(key, mock) !== null;
  if (new URL(key, "https://pulse.local").pathname === "/all") return getCachedAllFeed(key, mock) !== null;
  return new URL(key, "https://pulse.local").pathname === "/about"
    ? getCachedAboutStats(key, mock) !== null : hasCachedHomeFeed(key, mock);
}
export function invalidateRouteData(key: string, mock: boolean) {
  if (articleRoute(key)) invalidateArticle(key, mock);
  invalidateReportPage(key, mock);
  invalidateFeaturedFeed(key, mock);
  invalidateAllFeed(key, mock);
  invalidateHomeFeed(key, mock);
  invalidateAboutStats(key, mock);
}
export function prefetchRouteData(href: string): Promise<void> {
  const url = new URL(href, "https://pulse.local");
  if (articleRoute(url.pathname)) return loadArticle(href, url.searchParams.get("mock") === "1").then(() => undefined);
  if (reportRoute(url.pathname)) return loadReportPage(href, url.searchParams.get("mock") === "1").then(() => undefined);
  if (url.pathname === "/") return loadFeaturedFeed(href, url.searchParams.get("mock") === "1").then(() => undefined);
  if (url.pathname === "/all") return loadAllFeed(href, url.searchParams.get("mock") === "1").then(() => undefined);
  return url.pathname === "/about" ? loadAboutStats(href, url.searchParams.get("mock") === "1").then(() => undefined) : prefetchHomeRoute(href);
}
