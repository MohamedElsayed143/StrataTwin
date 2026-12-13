import React from 'react';

export const STATE = { normal: 'Normal', potential: 'Potential Anomaly', insufficient: 'Insufficient Data' };
const fmtT = (t) => { try { return new Date(t).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }); } catch { return String(t); } };
const cap = (s) => s[0].toUpperCase() + s.slice(1);

export const SrcPill = ({ source }) => source === 'simulation'
  ? <span className="pill src-sim">Simulation</span> : <span className="pill src-phy">Physical</span>;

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
  const on = sensors.filter((s) => s.status === 'online').length;
  const v = (x, f) => (x == null ? '—' : f(x));
  return (
    <>
      <div className="state-big"><span className={`pill st-${a.state}`}>{STATE[a.state] || a.state}</span><span className="small mut">Structural status</span></div>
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
  return (
    <div style={{ overflowX: 'auto' }}><table>
      <thead><tr><th>Sensor</th><th>Status</th><th className="n">Rate</th><th>Last seen</th></tr></thead>
      <tbody>{sensors.map((s) => (
        <tr key={s.id} className={s.id === ch ? 'sel' : ''} tabIndex={0} onClick={() => onPick(s.id)} onKeyDown={(e) => e.key === 'Enter' && onPick(s.id)}>
          <td><b>{s.id}</b></td>
          <td><span className={`pill s-${s.status}`}>{cap(s.status)}</span>{s.statusDetail && <div className="small mut">{s.statusDetail}</div>}</td>
          <td className="n">{s.sampleRateHz} Hz</td><td className="small">{fmtT(s.lastSeen)}</td>
        </tr>))}</tbody>
    </table></div>
  );
}

export function Alerts({ alerts }) {
  if (!alerts.length) return <p className="empty">No alerts for this session.</p>;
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
  if (!vib?.samples) return (<>
    <svg className="chart" viewBox={`0 0 ${W} ${H}`}><text x={W / 2} y={H / 2} textAnchor="middle" fill="var(--mut)" fontSize="14">No valid signal from {ch}</text></svg>
    <p className="small mut">This channel is offline or faulty. A missing signal is not treated as a structural result.</p></>);
  const n = vib.samples.length, all = vib.samples.concat(base?.samples || []), mx = Math.max(...all.map(Math.abs)) * 1.1 || 1;
  const X = (i) => L + (i / (n - 1)) * (W - L - R), Y = (y) => T + (1 - (y + mx) / (2 * mx)) * (H - T - B);
  const d = (a) => a.map((y, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(y).toFixed(1)}`).join('');
  const dur = n / vib.sampleRateHz;
  return (<>
    <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Vibration time series">
      {[-mx, 0, mx].map((t) => (<g key={t}><line x1={L} x2={W - R} y1={Y(t)} y2={Y(t)} stroke="var(--line)" />
        <text x={L - 6} y={Y(t) + 4} textAnchor="end" fontSize="11" fill="var(--mut)">{t.toFixed(1)}</text></g>))}
      {[0, 0.5, 1].map((f) => <text key={f} x={X((n - 1) * f)} y={H - 6} textAnchor={f === 1 ? 'end' : f === 0 ? 'start' : 'middle'} fontSize="11" fill="var(--mut)">{(dur * f).toFixed(2)} s</text>)}
      {base?.samples && <path d={d(base.samples)} fill="none" stroke="var(--mut)" strokeWidth="1.2" strokeDasharray="4 3" />}
      <path d={d(vib.samples)} fill="none" stroke={source === 'simulation' ? 'var(--warn)' : 'var(--steel)'} strokeWidth="1.6" />
    </svg>
    <p className="small mut">{ch} · {source === 'simulation' ? 'simulated' : 'measured'} · {vib.unit} · {vib.sampleRateHz} Hz{base?.samples ? ' · dashed = healthy baseline' : ''}</p></>);
}

export function CompareTable({ rows, source }) {
  if (rows.length < 2) return <p className="empty">Needs one healthy and one changed-stiffness session from the same data source.</p>;
  return (<>
    <table><thead><tr><th>Session</th><th>Condition</th><th className="n">Dominant</th><th>Result</th></tr></thead>
      <tbody>{rows.map(({ s, a }) => (<tr key={s.id}><td>{s.id}</td><td className="small">{s.condition === 'healthy' ? 'Healthy' : 'Changed'}</td>
        <td className="n">{a.dominantHz == null ? '—' : a.dominantHz.toFixed(1) + ' Hz'}</td>
        <td><span className={`pill st-${a.state}`} style={{ fontSize: 11.5 }}>{STATE[a.state] || a.state}</span></td></tr>))}</tbody></table>
    <p className="small mut">Compared within {source} data only. Simulation and physical results are never mixed.</p></>);
}
