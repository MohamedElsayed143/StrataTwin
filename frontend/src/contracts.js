export function normalizeSource(source) {
  if (source === 'simulation' || source === 'physical') return source;
  return 'unknown';
}

export function normalizeCondition(condition) {
  if (condition === 'healthy') return 'healthy';
  if (condition === 'changed-stiffness') return 'changed-stiffness';
  return 'unknown';
}

export function normalizeSensorStatus(status) {
  if (status === 'online' || status === 'offline' || status === 'fault') return status;
  return 'unknown';
}

export function normalizeAnalysisState(state) {
  if (state === 'normal' || state === 'potential' || state === 'insufficient') return state;
  return 'unknown';
}

export function isValidTimestamp(value) {
  if (typeof value !== 'string' && typeof value !== 'number') return false;
  const parsed = typeof value === 'number' ? new Date(value) : new Date(value);
  return Number.isFinite(parsed.getTime());
}

export function formatTimestamp(value) {
  if (!isValidTimestamp(value)) return 'Unknown';
  try {
    return new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
  } catch {
    return 'Unknown';
  }
}

export function normalizeSessions(value) {
  if (Array.isArray(value)) return value;
  if (value && Array.isArray(value.data)) return value.data;
  return [];
}

export function normalizeSamples(samples) {
  if (!Array.isArray(samples)) return [];
  return samples.map((sample) => {
    if (typeof sample === 'number' && Number.isFinite(sample)) return sample;
    if (typeof sample === 'object' && sample !== null) {
      const value = sample.value ?? sample.x;
      return typeof value === 'number' && Number.isFinite(value) ? value : null;
    }
    return null;
  });
}

export function downsample(samples, limit = 600) {
  const values = normalizeSamples(samples);
  if (values.length <= limit) return values;
  const step = (values.length - 1) / (limit - 1);
  return Array.from({ length: limit }, (_, index) => {
    const position = Math.round(index * step);
    return values[position];
  });
}

export function isStale(lastSuccessMs, nowMs = Date.now(), staleAfterMs = 30000) {
  if (!Number.isFinite(lastSuccessMs)) return true;
  return nowMs - lastSuccessMs > staleAfterMs;
}
