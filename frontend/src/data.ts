export type Incident = { id: string; title: string; description: string; service: string; environment: string; severity: string; created_at: string };
export type Report = { summary: string; hypotheses: { statement: string; evidence: { source_id: string; version: string; locator: string }[] }[]; abstained: boolean; missing_information: string[]; recommended_steps: string[]; limitations: string[] };
export const incidents: Incident[] = [
  { id: 'INC-2401', title: 'Payment API elevated 503s', description: 'Checkout requests began failing shortly after the 14:32 UTC deployment. Error rate is 18%; database health appears normal.', service: 'payments-api', environment: 'production · synthetic', severity: 'high', created_at: '2026-12-15T14:38:00Z' },
  { id: 'INC-2398', title: 'Queue consumer lag increasing', description: 'Order processing is delayed. Consumer lag has grown steadily over the last 20 minutes.', service: 'order-worker', environment: 'staging · synthetic', severity: 'medium', created_at: '2026-12-15T13:54:00Z' },
  { id: 'INC-2387', title: 'Elevated checkout latency', description: 'P95 latency is above the usual range for checkout requests.', service: 'checkout', environment: 'staging · synthetic', severity: 'low', created_at: '2026-12-15T12:14:00Z' },
];
export const report: Report = {
  summary: 'The synthetic signals point to a likely connection-pool saturation after the deployment. The available runbook supports checking pool utilization and recent configuration changes before drawing a conclusion.',
  hypotheses: [
    { statement: 'The deployment may have increased connection demand beyond the configured pool capacity.', evidence: [{ source_id: 'payments-runbook', version: 'v3', locator: 'sections/connection-pool#capacity' }, { source_id: 'deploy-notes', version: '2026-12-15', locator: 'lines:18-24' }] },
    { statement: 'Database health is reported as normal, so a database outage is not supported by the current evidence.', evidence: [{ source_id: 'payments-runbook', version: 'v3', locator: 'sections/connection-pool#signals' }] },
  ],
  abstained: false,
  missing_information: ['Connection pool usage at the time errors began', 'Whether the deployment changed connection settings'],
  recommended_steps: ['Compare pool utilization before and after the deployment.', 'Inspect the deployment diff for connection configuration changes.', 'Check application logs for connection timeout patterns.'],
  limitations: ['Synthetic portfolio demonstration; not an operational diagnosis.', 'Evidence is a fixed fixture and has not been retrieved live.'],
};
