import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';

describe('dashboard demo and live gate', () => {
  beforeEach(() => vi.restoreAllMocks());
  afterEach(() => cleanup());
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
    expect(await screen.findByText('Report generated.')).toHaveAttribute('aria-live', 'polite');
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
  it('creates and generates a synthetic report without any network requests', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getAllByRole('button', { name: 'New incident' })[0]);
    await user.type(screen.getByPlaceholderText('e.g. Payment API returns 503'), 'Demo created incident');
    await user.type(screen.getByPlaceholderText('What happened? Include observed symptoms.'), 'Synthetic test description');
    await user.type(screen.getByPlaceholderText('payments-api'), 'test-service');
    await user.type(screen.getByPlaceholderText('staging'), 'demo');
    await user.click(screen.getByRole('button', { name: 'Create incident' }));
    await waitFor(() => expect(screen.getAllByText('Demo created incident').length).toBeGreaterThan(0));
    expect(screen.getByText('No report yet')).toBeInTheDocument();
    fireEvent.click(document.querySelector('.generate')!);
    expect(screen.getByText(/likely connection-pool saturation/)).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });
  it('returns focus to the New incident trigger when Escape closes the modal', async () => {
    render(<App />);
    const trigger = screen.getAllByRole('button', { name: 'New incident' })[0];
    fireEvent.click(trigger);
    await waitFor(() => expect(screen.getByPlaceholderText('e.g. Payment API returns 503')).toHaveFocus());
    await userEvent.tab({ shift: true });
    expect(screen.getByRole('button', { name: 'Close' })).toHaveFocus();
    await userEvent.tab();
    expect(screen.getByPlaceholderText('e.g. Payment API returns 503')).toHaveFocus();
    fireEvent.keyDown(document, { key: 'Escape' });
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(trigger).toHaveFocus();
  });
  it('exposes the current section, selected incident, and changing API status to assistive technology', async () => {
    render(<App />);
    expect(screen.getByRole('navigation', { name: 'Workspace' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Incidents/ })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('button', { name: /Payment API elevated 503s/i })).toHaveAttribute('aria-pressed', 'true');
    await userEvent.click(screen.getByRole('button', { name: /Local API/ }));
    expect(screen.getAllByRole('status')[0]).toHaveTextContent('Not checked');
  });
  it('shows incident creation failures inside the create dialog', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ detail: 'Invalid or missing bearer token' }), { status: 401 }));
    render(<App />);
    fireEvent.click(screen.getAllByRole('button', { name: /Local API/ })[0]);
    fireEvent.change(screen.getByLabelText('Bearer token'), { target: { value: 'bad-token' } });
    fireEvent.click(screen.getAllByRole('button', { name: 'New incident' })[0]);
    fireEvent.change(screen.getByPlaceholderText('e.g. Payment API returns 503'), { target: { value: 'API failure' } });
    fireEvent.change(screen.getByPlaceholderText('What happened? Include observed symptoms.'), { target: { value: 'Test' } });
    fireEvent.change(screen.getByPlaceholderText('payments-api'), { target: { value: 'service' } });
    fireEvent.change(screen.getByPlaceholderText('staging'), { target: { value: 'local' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create incident' }));
    await waitFor(() => expect(screen.getByRole('dialog')).toHaveTextContent('401: Invalid or missing bearer token'));
  });
  it('clears a previous API report when a second incident is created', async () => {
    const user = userEvent.setup();
    const report = { summary: 'Previous report', hypotheses: [], abstained: true, missing_information: [], recommended_steps: [], limitations: [] };
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const path = String(input);
      if (init?.method === 'POST' && path === '/api/v1/incidents') return new Response(JSON.stringify({ id: 'new-id', title: 'Second incident', description: 'New', service: 'payments', environment: 'staging', severity: 'medium', created_at: '2026-12-15T00:00:00Z' }), { status: 201 });
      if (path.endsWith('/reports')) return new Response(JSON.stringify(report), { status: 200 });
      return new Response(JSON.stringify({ id: 'first-id', title: 'First incident', description: 'Old', service: 'payments', environment: 'staging', severity: 'high', created_at: '2026-12-15T00:00:00Z' }), { status: 200 });
    });
    render(<App />);
    await user.click(screen.getAllByRole('button', { name: /Local API/ })[0]);
    await user.type(screen.getByLabelText('Bearer token'), 'local-token');
    await user.type(screen.getByPlaceholderText('Paste incident UUID'), 'first-id');
    await user.click(screen.getByRole('button', { name: 'Load incident' }));
    await waitFor(() => expect(screen.getAllByText('First incident').length).toBeGreaterThan(0));
    await user.click(document.querySelector('.generate')!);
    await user.click(screen.getByRole('button', { name: /Continue/ }));
    await waitFor(() => expect(screen.getByText('Previous report')).toBeInTheDocument());
    await user.click(screen.getAllByRole('button', { name: 'New incident' })[0]);
    await user.type(screen.getByPlaceholderText('e.g. Payment API returns 503'), 'Second incident');
    await user.type(screen.getByPlaceholderText('What happened? Include observed symptoms.'), 'New');
    await user.type(screen.getByPlaceholderText('payments-api'), 'payments');
    await user.type(screen.getByPlaceholderText('staging'), 'staging');
    await user.click(screen.getByRole('button', { name: 'Create incident' }));
    await waitFor(() => expect(screen.getAllByText('Second incident').length).toBeGreaterThan(0));
    expect(screen.queryByText('Previous report')).not.toBeInTheDocument();
    expect(screen.getByText('No report yet')).toBeInTheDocument();
  });
});
