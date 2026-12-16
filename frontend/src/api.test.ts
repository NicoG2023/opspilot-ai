import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiRequest } from './api';

describe('local API request boundary', () => {
  afterEach(() => vi.restoreAllMocks());
  it('never sends the bearer token from a non-loopback dashboard origin', async () => {
    const original = window.location;
    Object.defineProperty(window, 'location', { configurable: true, value: { hostname: 'portfolio.example' } });
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    await expect(apiRequest('http://127.0.0.1:8000', 'secret', '/api/v1/incidents')).rejects.toThrow(/token was not sent/i);
    expect(fetchSpy).not.toHaveBeenCalled();
    Object.defineProperty(window, 'location', { configurable: true, value: original });
  });
  it('never sends the bearer token from a different loopback port', async () => {
    const original = window.location;
    Object.defineProperty(window, 'location', { configurable: true, value: { hostname: '127.0.0.1', port: '4173', protocol: 'http:' } });
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}'));
    await expect(apiRequest('http://127.0.0.1:8000', 'secret', '/api/v1/incidents')).rejects.toThrow(/token was not sent/i);
    expect(fetchSpy).not.toHaveBeenCalled();
    Object.defineProperty(window, 'location', { configurable: true, value: original });
  });
  it('turns readiness failures into a readable error', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ status: 'not_ready' }), { status: 503 }));
    await expect(apiRequest('http://127.0.0.1:8000', '', '/health/ready')).rejects.toThrow('503: not ready');
  });
  it('formats FastAPI validation detail arrays into readable errors', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ detail: [{ msg: 'title must not be blank' }, { msg: 'service is required' }] }), { status: 422 }));
    await expect(apiRequest('http://127.0.0.1:8000', '', '/api/v1/incidents')).rejects.toThrow('422: title must not be blank; service is required');
  });
});
