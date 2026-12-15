import type { Incident, Report } from './data';
export async function apiRequest<T>(base: string, token: string, path: string, init: RequestInit = {}): Promise<T> {
  const url = new URL(path, base);
  if (!['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) throw new Error('Local API mode only accepts a loopback address.');
  const response = await fetch(path, { ...init, headers: { Authorization: `Bearer ${token}`, ...(init.body ? { 'Content-Type': 'application/json' } : {}), ...init.headers } });
  if (!response.ok) throw new Error(`${response.status}: ${(await response.json().catch(() => ({}))).detail ?? response.statusText}`);
  return response.json() as Promise<T>;
}
export const createIncident = (base: string, token: string, incident: Omit<Incident, 'id'|'created_at'>) => apiRequest<Incident>(base, token, '/api/v1/incidents', { method: 'POST', body: JSON.stringify(incident) });
export const getIncident = (base: string, token: string, id: string) => apiRequest<Incident>(base, token, `/api/v1/incidents/${encodeURIComponent(id)}`);
export const createReport = (base: string, token: string, id: string, strategy: 'baseline'|'rag') => apiRequest<Report>(base, token, `/api/v1/incidents/${encodeURIComponent(id)}/reports`, { method: 'POST', body: JSON.stringify({ strategy }) });
