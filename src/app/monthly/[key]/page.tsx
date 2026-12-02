import { notFound } from "next/navigation";
import { isReportKey } from "../../_reports/_route";
export default async function Page({ params }: PageProps<"/monthly/[key]">) {
  if (!isReportKey("monthly", (await params).key)) notFound();
  return null;
}
