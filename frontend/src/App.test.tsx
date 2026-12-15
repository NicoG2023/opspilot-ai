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
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ summary: 'ok', hypotheses: [], abstained: true, missing_information: [], recommended_steps: [], limitations: [] }), { status: 200 }));
    render(<App />);
    fireEvent.click(screen.getAllByRole('button', { name: /Local API/ })[0]);
    fireEvent.change(screen.getByLabelText('Bearer token'), { target: { value: 'local-token' } });
    fireEvent.click(document.querySelector('.generate')!);
    expect(screen.getByRole('alertdialog')).toHaveTextContent(/may call a paid model provider/i);
    expect(fetchSpy).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: /Continue/ }));
    await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(1));
  });
  it('shows sanitized API errors in the live report panel', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ detail: 'Report generation unavailable' }), { status: 503 }));
    render(<App />);
    fireEvent.click(screen.getAllByRole('button', { name: /Local API/ })[0]);
    fireEvent.change(screen.getByLabelText('Bearer token'), { target: { value: 'local-token' } });
    fireEvent.click(document.querySelector('.generate')!);
    fireEvent.click(screen.getByRole('button', { name: /Continue/ }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('503: Report generation unavailable'));
  });
});
