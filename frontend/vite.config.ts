import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import { loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const target = loadEnv(mode, process.cwd(), 'OPSPILOT_').OPSPILOT_API_PROXY_TARGET || 'http://127.0.0.1:8000';
  if (!['localhost', '127.0.0.1', '[::1]'].includes(new URL(target).hostname)) throw new Error('The dashboard API proxy must target loopback.');
  return { plugins: [react()], server: { proxy: { '/api': target, '/health': target } }, test: { environment: 'jsdom', setupFiles: './src/test-setup.ts' } };
});
