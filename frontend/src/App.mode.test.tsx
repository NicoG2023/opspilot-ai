import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';

const liveIncident = { id: 'live-id', title: 'Live incident', description: 'Live data', service: 'payments', environment: 'staging', severity: 'high', created_at: '2026-12-15T00:00:00Z' };
const liveReport = { summary: 'Live report', hypotheses: [], abstained: true, missing_information: [], recommended_steps: [], limitations: [] };

describe('dashboard mode changes during API requests', () => {
  beforeEach(() => vi.restoreAllMocks());
  afterEach(() => cleanup());

  it('does not add an incident when its lookup finishes after switching to Demo', async () => {
    let finishLookup!: (response: Response) => void;
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise(resolve => { finishLookup = resolve; }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: /Local API/ }));
    await user.type(screen.getByLabelText('Bearer token'), 'local-token');
    await user.type(screen.getByPlaceholderText('Paste incident UUID'), 'live-id');
    await user.click(screen.getByRole('button', { name: 'Load incident' }));
    await user.click(screen.getByRole('button', { name: 'Demo' }));
    finishLookup(new Response(JSON.stringify(liveIncident), { status: 200 }));
    await waitFor(() => expect(screen.getByText(/Synthetic data only/)).toBeInTheDocument());
    expect(within(screen.getByRole('group', { name: 'Incident list' })).queryByText('Live incident')).not.toBeInTheDocument();
    expect(screen.getByText(/likely connection-pool saturation/)).toBeInTheDocument();
  });

  it('does not show a lookup error after switching to Demo', async () => {
    let finishLookup!: (response: Response) => void;
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise(resolve => { finishLookup = resolve; }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: /Local API/ }));
    await user.type(screen.getByLabelText('Bearer token'), 'local-token');
    await user.type(screen.getByPlaceholderText('Paste incident UUID'), 'missing');
    await user.click(screen.getByRole('button', { name: 'Load incident' }));
    await user.click(screen.getByRole('button', { name: 'Demo' }));
    finishLookup(new Response(JSON.stringify({ detail: 'Incident not found' }), { status: 404 }));
    await waitFor(() => expect(screen.getByText(/Synthetic data only/)).toBeInTheDocument());
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('keeps the Demo report when a live report finishes after switching modes', async () => {
    let finishReport!: (response: Response) => void;
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => String(input).includes('/reports')
      ? new Promise(resolve => { finishReport = resolve; })
      : new Response(JSON.stringify(liveIncident), { status: 200 }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: /Local API/ }));
    await user.type(screen.getByLabelText('Bearer token'), 'local-token');
    await user.type(screen.getByPlaceholderText('Paste incident UUID'), 'live-id');
    await user.click(screen.getByRole('button', { name: 'Load incident' }));
    await screen.findByText('Incident loaded.');
    await user.click(document.querySelector('.generate')!);
    await user.click(screen.getByRole('button', { name: /Continue/ }));
    await user.click(screen.getByRole('button', { name: 'Demo' }));
    finishReport(new Response(JSON.stringify(liveReport), { status: 200 }));
    await waitFor(() => expect(screen.getByText(/Synthetic data only/)).toBeInTheDocument());
    expect(screen.queryByText('Live report')).not.toBeInTheDocument();
    expect(screen.getByText(/likely connection-pool saturation/)).toBeInTheDocument();
  });

  it('does not show a report error after switching to Demo', async () => {
    let failReport!: (error: Error) => void;
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => String(input).includes('/reports')
      ? new Promise((_, reject) => { failReport = reject; })
      : new Response(JSON.stringify(liveIncident), { status: 200 }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: /Local API/ }));
    await user.type(screen.getByLabelText('Bearer token'), 'local-token');
    await user.type(screen.getByPlaceholderText('Paste incident UUID'), 'live-id');
    await user.click(screen.getByRole('button', { name: 'Load incident' }));
    await screen.findByText('Incident loaded.');
    await user.click(document.querySelector('.generate')!);
    await user.click(screen.getByRole('button', { name: /Continue/ }));
    await user.click(screen.getByRole('button', { name: 'Demo' }));
    failReport(new Error('Live report failed'));
    await waitFor(() => expect(screen.getByText(/Synthetic data only/)).toBeInTheDocument());
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('does not add an incident when creation finishes after switching to Demo', async () => {
    let finishCreate!: (response: Response) => void;
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise(resolve => { finishCreate = resolve; }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: /Local API/ }));
    await user.type(screen.getByLabelText('Bearer token'), 'local-token');
    await user.click(screen.getByRole('button', { name: 'New incident' }));
    await user.type(screen.getByPlaceholderText('e.g. Payment API returns 503'), 'Created live incident');
    await user.type(screen.getByPlaceholderText('What happened? Include observed symptoms.'), 'Live description');
    await user.type(screen.getByPlaceholderText('payments-api'), 'payments');
    await user.type(screen.getByPlaceholderText('staging'), 'staging');
    await user.click(screen.getByRole('button', { name: 'Create incident' }));
    await user.click(screen.getByRole('button', { name: 'Demo' }));
    finishCreate(new Response(JSON.stringify({ ...liveIncident, title: 'Created live incident' }), { status: 201 }));
    await waitFor(() => expect(screen.getByText(/Synthetic data only/)).toBeInTheDocument());
    expect(within(screen.getByRole('group', { name: 'Incident list' })).queryByText('Created live incident')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('does not show a creation error after switching to Demo', async () => {
    let failCreate!: (error: Error) => void;
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise((_, reject) => { failCreate = reject; }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: /Local API/ }));
    await user.type(screen.getByLabelText('Bearer token'), 'local-token');
    await user.click(screen.getByRole('button', { name: 'New incident' }));
    await user.type(screen.getByPlaceholderText('e.g. Payment API returns 503'), 'Failed live incident');
    await user.type(screen.getByPlaceholderText('What happened? Include observed symptoms.'), 'Live description');
    await user.type(screen.getByPlaceholderText('payments-api'), 'payments');
    await user.type(screen.getByPlaceholderText('staging'), 'staging');
    await user.click(screen.getByRole('button', { name: 'Create incident' }));
    await user.click(screen.getByRole('button', { name: 'Demo' }));
    failCreate(new Error('Live creation failed'));
    await waitFor(() => expect(screen.getByText(/Synthetic data only/)).toBeInTheDocument());
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });
});
