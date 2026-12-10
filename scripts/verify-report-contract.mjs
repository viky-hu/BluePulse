import fs from 'node:fs';
import { parseReportLatest, parseReportDetail, parseReportNavigation } from '../src/app/_reports/_data.ts';

const evidence = JSON.parse(fs.readFileSync(new URL('../backend/data/demo-api-verification.json', import.meta.url), 'utf8'));
for (const kind of ['weekly', 'monthly']) {
  parseReportLatest(evidence[kind].latest, kind);
  for (const report of evidence[kind].details) parseReportDetail(report, kind);
  for (const navigation of evidence[kind].navigation) parseReportNavigation(navigation, kind);
  console.log(`${kind}: actual frontend DTO validators passed for ${evidence[kind].details.length} issues`);
}
