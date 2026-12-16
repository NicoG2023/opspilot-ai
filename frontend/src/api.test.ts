import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiRequest } from './api';

describe('local API request boundary', () => {
  afterEach(() => vi.restoreAllMocks());
  it('never sends the bearer token when the dashboard origin is not loopback', async () => {
    const original = window.location;
    Object.defineProperty(window, 'location', { configurable: true, value: { hostname: 'portfolio.example' } });
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    await expect(apiRequest('http://127.0.0.1:8000', 'secret', '/api/v1/incidents')).rejects.toThrow(/token was not sent/i);
    expect(fetchSpy).not.toHaveBeenCalled();
    Object.defineProperty(window, 'location', { configurable: true, value: original });
  });
  it('turns readiness failures into a readable error', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ status: 'not_ready' }), { status: 503 }));
    await expect(apiRequest('http://127.0.0.1:8000', '', '/health/ready')).rejects.toThrow('503: not ready');
  });
});
