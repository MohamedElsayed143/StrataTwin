import React from 'react';
import { normalizeSource, normalizeSamples, downsample, normalizeSensorStatus, normalizeAnalysisState, formatTimestamp } from './contracts.js';

export const STATE = { normal: 'Normal', potential: 'Potential Anomaly', insufficient: 'Insufficient Data', unknown: 'Unknown / Unclassified' };
const fmtT = formatTimestamp;
const cap = (s) => typeof s === 'string' && s ? s[0].toUpperCase() + s.slice(1) : 'Unknown';

export const SrcPill = ({ source }) => {
  const normalized = normalizeSource(source);
  if (normalized === 'simulation') return <span className="pill src-sim">Simulation</span>;
  if (normalized === 'physical') return <span className="pill src-phy">Physical</span>;
  return <span className="pill st-insufficient">Unknown / Unclassified</span>;
};

export function SessionList({ sessions, cur, onPick }) {
  return (
    <ul className="sess">
      {sessions.map((s) => (
        <li key={s.id} tabIndex={0} aria-selected={cur?.id === s.id} onClick={() => onPick(s)}
          onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && onPick(s)}>
          <span><b>{s.id}</b> <span className="small mut">{s.label}</span><br /><span className="small mut">{fmtT(s.started)}</span></span>
          <SrcPill source={s.source} />
        </li>
      ))}
    </ul>
  );
}

export function Analysis({ a, sensors }) {
  if (!a) return <p className="empty">Loading…</p>;
  const on = Array.isArray(sensors) ? sensors.filter((s) => s.status === 'online').length : 0;
  const v = (x, f) => (typeof x === 'number' && Number.isFinite(x) ? f(x) : '—');
  return (
    <>
      <div className="state-big"><span className={`pill st-${normalizeAnalysisState(a.state)}`}>{STATE[normalizeAnalysisState(a.state)]}</span><span className="small mut">Structural status</span></div>
      <p style={{ margin: '0 0 10px' }}>{a.reason}</p>
      <table><tbody>
        <tr><th>Sensor health</th><td className="n">{on} of {sensors.length} online</td></tr>
        <tr><th>Channels used</th><td className="n">{a.channelsUsed} of {a.channelsTotal}</td></tr>
        <tr><th>Dominant frequency</th><td className="n">{v(a.dominantHz, (x) => x.toFixed(1) + ' Hz')}</td></tr>
        <tr><th>Healthy baseline</th><td className="n">{v(a.baselineHz, (x) => x.toFixed(1) + ' Hz')}</td></tr>
        <tr><th>Shift from baseline</th><td className="n">{v(a.shiftPct, (x) => (x > 0 ? '+' : '') + x.toFixed(1) + '%')}</td></tr>
      </tbody></table>
      <p className="small mut" style={{ margin: '10px 0 0' }}>
        {a.localization?.supported ? `Region: ${a.localization.region?.name || ''}` : `Defect location: not shown. ${a.localization?.note || ''}`}
      </p>
    </>
  );
}

export function SensorTable({ sensors, ch, onPick }) {
  if (!Array.isArray(sensors)) return <p className="empty">Sensor data unavailable.</p>;
  return (
    <div style={{ overflowX: 'auto' }}><table>
      <thead><tr><th>Sensor</th><th>Status</th><th className="n">Rate</th><th>Last seen</th></tr></thead>
      <tbody>{sensors.map((s) => (
        <tr key={s.id} className={s.id === ch ? 'sel' : ''} tabIndex={0} onClick={() => onPick(s.id)} onKeyDown={(e) => e.key === 'Enter' && onPick(s.id)}>
          <td><b>{s.id}</b></td>
          <td><span className={`pill s-${normalizeSensorStatus(s.status)}`}>{cap(normalizeSensorStatus(s.status))}</span>{s.statusDetail && <div className="small mut">{s.statusDetail}</div>}</td>
          <td className="n">{typeof s.sampleRateHz === 'number' && Number.isFinite(s.sampleRateHz) ? `${s.sampleRateHz} Hz${s.sampleRateKind === 'target' ? ' configured target' : s.sampleRateKind === 'measured' ? ' measured' : ''}` : 'Unknown'}</td><td className="small">{fmtT(s.lastSeen)}</td>
        </tr>))}</tbody>
    </table></div>
  );
}

export function Alerts({ alerts }) {
  if (!Array.isArray(alerts) || !alerts.length) return <p className="empty">No alerts for this session.</p>;
  return alerts.map((a) => {
    const sens = a.kind === 'sensor';
    const cls = sens ? 's-fault' : a.severity === 'warning' ? 'st-potential' : 'st-insufficient';
    return (
      <div className="al" key={a.id}>
        <span className={sens ? 'ic-fault' : 'ic-warn'} aria-hidden="true">{sens ? '◌' : '▲'}</span>
        <div><b>{a.title}</b> <span className={`pill ${cls}`} style={{ fontSize: 11.5 }}>{sens ? 'Sensor' : 'Structural'}</span>
          <div className="small">{a.detail}</div></div>
      </div>);
  });
}

export function Chart({ vib, base, source, ch }) {
  const W = 640, H = 220, L = 44, R = 10, T = 10, B = 24;
  const rawSamples = normalizeSamples(vib?.samples);
  if (!rawSamples.length) return (<>
    <svg className="chart" viewBox={`0 0 ${W} ${H}`}><text x={W / 2} y={H / 2} textAnchor="middle" fill="var(--mut)" fontSize="14">No valid signal from {ch}</text></svg>
    <p className="small mut">This channel is offline or faulty. A missing signal is not treated as a structural result.</p></>);
  const samples = downsample(rawSamples);
  const baseSamples = downsample(normalizeSamples(base?.samples));
  const n = samples.length;
  const all = samples.concat(baseSamples).filter((value) => value != null);
  const mx = (all.length ? Math.max(...all.map(Math.abs)) : 0) * 1.1 || 1;
  const X = (i) => L + (n === 1 ? 0 : (i / (n - 1)) * (W - L - R));
  const Y = (y) => T + (1 - (y + mx) / (2 * mx)) * (H - T - B);
  const d = (a) => a.map((y, i) => y == null ? '' : `${i === 0 || a[i - 1] == null ? 'M' : 'L'}${X(i).toFixed(1)} ${Y(y).toFixed(1)}`).join(' ');
  const measuredRate = typeof vib.effectiveSamplingRateHz === 'number' && Number.isFinite(vib.effectiveSamplingRateHz) ? vib.effectiveSamplingRateHz : null;
  const configuredRate = typeof vib.sampleRateHz === 'number' && Number.isFinite(vib.sampleRateHz) ? vib.sampleRateHz : null;
  const rate = measuredRate || configuredRate;
  const dur = rate && n > 1 ? n / rate : null;
  return (<>
    <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Vibration time series">
      {[-mx, 0, mx].map((t) => (<g key={t}><line x1={L} x2={W - R} y1={Y(t)} y2={Y(t)} stroke="var(--line)" />
        <text x={L - 6} y={Y(t) + 4} textAnchor="end" fontSize="11" fill="var(--mut)">{t.toFixed(1)}</text></g>))}
      {[0, 0.5, 1].map((f) => <text key={f} x={X((n - 1) * f)} y={H - 6} textAnchor={f === 1 ? 'end' : f === 0 ? 'start' : 'middle'} fontSize="11" fill="var(--mut)">{dur ? (dur * f).toFixed(2) + ' s' : 'Unknown time'}</text>)}
      {baseSamples.length > 0 && <path d={d(baseSamples)} fill="none" stroke="var(--mut)" strokeWidth="1.2" strokeDasharray="4 3" />}
      <path d={d(samples)} fill="none" stroke={normalizeSource(source) === 'simulation' ? 'var(--warn)' : 'var(--steel)'} strokeWidth="1.6" />
    </svg>
    <p className="small mut">{ch}{vib.batchId ? ` · batch ${vib.batchId}` : ''}{typeof vib.axis === 'string' && vib.axis ? ` · axis ${vib.axis}` : ''} · {normalizeSource(source) === 'simulation' ? 'simulated' : normalizeSource(source) === 'physical' ? 'measured' : 'source unknown'} · {vib.unit || 'unit unknown'} · {measuredRate ? `${measuredRate} Hz effective/measured` : configuredRate ? `${configuredRate} Hz configured target` : 'rate unknown'} · received {formatTimestamp(vib.receivedAt)}{baseSamples.length ? ' · dashed = healthy baseline' : ''}</p>
    <p className="small mut">Time labels are batch-relative elapsed time, not evidence of continuous monitoring.</p></>);
}

export function CompareTable({ rows, source }) {
  if (!Array.isArray(rows)) return <p className="empty">Comparison data unavailable.</p>;
  if (rows.length < 2) return <p className="empty">Needs one healthy and one changed-stiffness session from the same data source.</p>;
  return (<>
    <table><thead><tr><th>Session</th><th>Condition</th><th className="n">Dominant</th><th>Result</th></tr></thead>
      <tbody>{rows.map(({ s, a }) => {
        const state = normalizeAnalysisState(a?.state);
        const dominant = typeof a?.dominantHz === 'number' && Number.isFinite(a.dominantHz) ? `${a.dominantHz.toFixed(1)} Hz` : '—';
        return (<tr key={s.id}><td>{s.id}</td><td className="small">{s.condition === 'healthy' ? 'Healthy' : s.condition === 'changed-stiffness' ? 'Changed stiffness' : 'Unknown'}</td>
          <td className="n">{dominant}</td>
          <td><span className={`pill st-${state}`} style={{ fontSize: 11.5 }}>{STATE[state]}</span></td></tr>);
      })}</tbody></table>
    <p className="small mut">Compared within {normalizeSource(source)} data only. Simulation and physical results are never mixed.</p></>);
}
