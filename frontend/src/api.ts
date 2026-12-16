import type { Incident, Report } from './data';
export async function apiRequest<T>(base: string, token: string, path: string, init: RequestInit = {}): Promise<T> {
  const url = new URL(path, base);
  if (url.origin !== 'http://127.0.0.1:8000' || window.location.origin !== 'http://127.0.0.1:5173') throw new Error('Local API mode only works through the documented Vite proxy. Your bearer token was not sent.');
  const response = await fetch(path, { ...init, headers: { Authorization: `Bearer ${token}`, ...(init.body ? { 'Content-Type': 'application/json' } : {}), ...init.headers } });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === 'string' ? body.detail : typeof body.status === 'string' ? body.status.replaceAll('_', ' ') : Array.isArray(body.detail) ? body.detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join('; ') : response.statusText;
    throw new Error(`${response.status}: ${detail || response.statusText}`);
  }
  return response.json() as Promise<T>;
}
export const createIncident = (base: string, token: string, incident: Omit<Incident, 'id'|'created_at'>) => apiRequest<Incident>(base, token, '/api/v1/incidents', { method: 'POST', body: JSON.stringify(incident) });
export const getIncident = (base: string, token: string, id: string) => apiRequest<Incident>(base, token, `/api/v1/incidents/${encodeURIComponent(id)}`);
export const createReport = (base: string, token: string, id: string, strategy: 'baseline'|'rag') => apiRequest<Report>(base, token, `/api/v1/incidents/${encodeURIComponent(id)}/reports`, { method: 'POST', body: JSON.stringify({ strategy }) });
