// Single place that talks to Pair 4's REST API. Change endpoint paths here only.
import { mock } from './mock.js';
export const state = { live: false };
export const getBase = () => localStorage.getItem('strata_api') || import.meta.env.VITE_API_BASE || '/api';
export const setBase = (v) => localStorage.setItem('strata_api', v);
const forceMock = import.meta.env.VITE_USE_MOCK === 'true';
export async function api(path) {
  if (!forceMock) {
    try {
      const r = await fetch(getBase() + path, { headers: { Accept: 'application/json' } });
      if (!r.ok) throw new Error(String(r.status));
      state.live = true;
      return await r.json();
    } catch (e) { state.live = false; }
  }
  return mock(path); // placeholder data, clearly flagged in the UI
}
export const paths = {
  sessions: '/sessions',
  sensors: (id) => `/sessions/${id}/sensors`,
  vibration: (id, s) => `/sessions/${id}/vibration?sensor=${s}`,
  analysis: (id) => `/sessions/${id}/analysis`,
  alerts: (id) => `/sessions/${id}/alerts`,
};
