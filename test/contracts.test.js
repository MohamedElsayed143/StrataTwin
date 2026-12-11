import test from 'node:test';
import assert from 'node:assert/strict';
import {
  normalizeSource,
  normalizeSessions,
  normalizeSamples,
  downsample,
  isStale,
  normalizeCondition,
  normalizeSensorStatus,
  normalizeAnalysisState,
  formatTimestamp,
} from '../src/contracts.js';

test('normalizes only canonical telemetry sources', () => {
  assert.equal(normalizeSource('simulation'), 'simulation');
  assert.equal(normalizeSource('physical'), 'physical');
  assert.equal(normalizeSource(undefined), 'unknown');
  assert.equal(normalizeSource('SIMULATION'), 'unknown');
});

test('accepts a session array and unwraps a legacy backend data envelope', () => {
  const sessions = [{ id: 'A', source: 'simulation' }];
  assert.deepEqual(normalizeSessions(sessions), sessions);
  assert.deepEqual(normalizeSessions({ status: 'ok', data: sessions }), sessions);
  assert.deepEqual(normalizeSessions({ status: 'ok' }), []);
});

test('rejects null and non-finite signal values explicitly', () => {
  assert.deepEqual(normalizeSamples([1, null, undefined, NaN, Infinity, { x: 2 }, { value: null }]), [1, null, null, null, null, 2, null]);
  assert.deepEqual(normalizeSamples(null), []);
});

test('downsampling does not invent missing samples', () => {
  const values = downsample([1, null, 3, 4, 5], 3);
  assert.deepEqual(values, [1, 3, 5]);
  assert.equal(downsample([1, 2], 600).length, 2);
});

test('stale data detection requires a successful update timestamp', () => {
  assert.equal(isStale(null, 100000, 30000), true);
  assert.equal(isStale(80000, 100000, 30000), false);
  assert.equal(isStale(69000, 100000, 30000), true);
});

test('unknown session, sensor, and analysis states are explicit', () => {
  assert.equal(normalizeCondition(null), 'unknown');
  assert.equal(normalizeCondition('changed-stiffness'), 'changed-stiffness');
  assert.equal(normalizeSensorStatus('offline'), 'offline');
  assert.equal(normalizeSensorStatus(undefined), 'unknown');
  assert.equal(normalizeAnalysisState('processing'), 'unknown');
});

test('invalid timestamps are never rendered as dates', () => {
  assert.equal(formatTimestamp(null), 'Unknown');
  assert.equal(formatTimestamp('not-a-date'), 'Unknown');
  assert.match(formatTimestamp('2026-11-02T09:10:00Z'), /\d/);
});
