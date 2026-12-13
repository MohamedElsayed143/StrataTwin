// Single place that talks to the REST API.
import { mock } from './mock.js';

export class ApiError extends Error {
  constructor(message, kind = 'network', status = null) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = status;
  }
}

export const state = { live: false, lastError: null, lastSuccess: null };
export const getBase = () => {
  const configured = localStorage.getItem('strata_api') || import.meta.env.VITE_API_BASE || '/api';
  const normalized = configured.trim().replace(/\/+$/, '');
  return normalized === '/' ? '' : normalized;
};
export const setBase = (v) => localStorage.setItem('strata_api', v.trim().replace(/\/+$/, '') || '/api');
const forceMock = import.meta.env.VITE_USE_MOCK === 'true';
export const mockMode = forceMock;
export async function api(path, options = {}) {
  if (forceMock) return mock(path);
  try {
    const r = await fetch(getBase() + path, {
      headers: { Accept: 'application/json' },
      ...options,
    });
    if (!r.ok) {
      const error = new ApiError(`Backend returned HTTP ${r.status}`, 'http', r.status);
      state.live = false;
      state.lastError = error;
      throw error;
    }
    let body;
    try {
      body = await r.json();
    } catch {
      const error = new ApiError('Backend returned invalid JSON', 'contract');
      state.live = false;
      state.lastError = error;
      throw error;
    }
    state.live = true;
    state.lastError = null;
    state.lastSuccess = Date.now();
    return body;
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    if (error instanceof ApiError) throw error;
    const networkError = new ApiError('Unable to reach the backend', 'network');
    state.live = false;
    state.lastError = networkError;
    throw networkError;
  }
}
export const paths = {
  sessions: '/sessions',
  sensors: (id) => `/sessions/${id}/sensors`,
  vibration: (id, s) => `/sessions/${id}/vibration?sensor=${s}`,
  analysis: (id) => `/sessions/${id}/analysis`,
  alerts: (id) => `/sessions/${id}/alerts`,
};
