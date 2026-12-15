import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';

describe('dashboard demo and live gate', () => {
  beforeEach(() => vi.restoreAllMocks());
  it('renders the synthetic report and performs no network requests in demo mode', () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    render(<App />);
    expect(screen.getByText(/Synthetic data only/)).toBeInTheDocument();
    expect(screen.getByText(/likely connection-pool saturation/)).toBeInTheDocument();
    expect(screen.getAllByText(/payments-runbook/).length).toBeGreaterThan(0);
    expect(fetchSpy).not.toHaveBeenCalled();
  });
  it('asks for explicit cost confirmation before requesting any live report', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => new Response(JSON.stringify(String(input).includes('/reports') ? { summary: 'ok', hypotheses: [], abstained: true, missing_information: [], recommended_steps: [], limitations: [] } : { id: 'id-123', title: 'Loaded incident', description: 'Synthetic API response', service: 'payments', environment: 'staging', severity: 'high', created_at: '2026-12-15T00:00:00Z' }), { status: 200 }));
    render(<App />);
    fireEvent.click(screen.getAllByRole('button', { name: /Local API/ })[0]);
    fireEvent.change(screen.getByLabelText('Bearer token'), { target: { value: 'local-token' } });
    expect(screen.getByText(/No live incidents loaded/)).toBeInTheDocument();
    fireEvent.change(screen.getByPlaceholderText('Paste incident UUID'), { target: { value: 'id-123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Load incident' }));
    await waitFor(() => expect(screen.getAllByText('Loaded incident').length).toBeGreaterThan(0));
    expect(fetchSpy).toHaveBeenCalledWith('/api/v1/incidents/id-123', expect.anything());
    fireEvent.click(document.querySelector('.generate')!);
    expect(screen.getByRole('alertdialog')).toHaveTextContent(/may call a paid model provider/i);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole('button', { name: /Continue/ }));
    await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(2));
  });
  it('shows sanitized API errors in the live report panel', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async input => String(input).includes('/reports') ? new Response(JSON.stringify({ detail: 'Report generation unavailable' }), { status: 503 }) : new Response(JSON.stringify({ id: 'id-123', title: 'Loaded incident', description: 'Synthetic API response', service: 'payments', environment: 'staging', severity: 'high', created_at: '2026-12-15T00:00:00Z' }), { status: 200 }));
    render(<App />);
    fireEvent.click(screen.getAllByRole('button', { name: /Local API/ })[0]);
    fireEvent.change(screen.getByLabelText('Bearer token'), { target: { value: 'local-token' } });
    fireEvent.change(screen.getByPlaceholderText('Paste incident UUID'), { target: { value: 'id-123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Load incident' }));
    await waitFor(() => expect(screen.getAllByText('Loaded incident').length).toBeGreaterThan(0));
    fireEvent.click(document.querySelector('.generate')!);
    fireEvent.click(screen.getByRole('button', { name: /Continue/ }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('503: Report generation unavailable'));
  });
  it('does not show API-only controls as live in demo mode', () => {
    render(<App />);
    expect(screen.getAllByText(/Fixture citations · not live validated/).length).toBeGreaterThan(0);
    expect(screen.queryByRole('button', { name: /filter/i })).not.toBeInTheDocument();
  });
  it('guards report action after API incident lookup failure', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async input => String(input).includes('/incidents/missing') ? new Response(JSON.stringify({ detail: 'Incident not found' }), { status: 404 }) : new Response('{}', { status: 200 }));
    render(<App />);
    fireEvent.click(screen.getAllByRole('button', { name: /Local API/ })[0]);
    fireEvent.change(screen.getByLabelText('Bearer token'), { target: { value: 'local-token' } });
    fireEvent.change(screen.getByPlaceholderText('Paste incident UUID'), { target: { value: 'missing' } });
    fireEvent.click(screen.getByRole('button', { name: 'Load incident' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('404: Incident not found'));
    expect(document.querySelector('.generate')).toBeDisabled();
  });
});
