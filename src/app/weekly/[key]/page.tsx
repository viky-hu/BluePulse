import { notFound } from "next/navigation";
import { isReportKey } from "../../_reports/_route";
export default async function Page({ params }: PageProps<"/weekly/[key]">) {
  if (!isReportKey("weekly", (await params).key)) notFound();
  return null;
}
