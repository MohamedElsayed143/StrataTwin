import React, { useCallback, useEffect, useRef, useState } from 'react';
import Bridge3D from './Bridge3D.jsx';
import { api, paths, state, getBase, setBase, mockMode } from './api.js';
import { SessionList, Analysis, SensorTable, Alerts, Chart, CompareTable, SrcPill } from './Panels.jsx';
import { normalizeSessions, normalizeSource, normalizeCondition, isStale } from './contracts.js';

const POLL = Number(import.meta.env.VITE_POLL_MS) || 5000;

export default function App() {
  const [sessions, setSessions] = useState([]);
  const [cur, setCur] = useState(null);
  const [data, setData] = useState({ sensors: [], analysis: null, alerts: [] });
  const [ch, setCh] = useState('S1');
  const [vib, setVib] = useState(null);
  const [base, setBaseVib] = useState(null);
  const [cmp, setCmp] = useState(false);
  const [rows, setRows] = useState([]);
  const [live, setLive] = useState(false);
  const [apiUrl, setApiUrl] = useState(getBase());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastSuccess, setLastSuccess] = useState(null);
  const [now, setNow] = useState(Date.now());
  const sessionRequest = useRef(null);
  const refreshRequest = useRef(null);
  const refreshRunning = useRef(false);
  const comparisonRequest = useRef(null);

  const loadSessions = useCallback(async () => {
    sessionRequest.current?.abort();
    const controller = new AbortController();
    sessionRequest.current = controller;
    setLoading(true);
    setError(null);
    try {
      const response = await api(paths.sessions, { signal: controller.signal });
      if (!Array.isArray(response) && !(response && Array.isArray(response.data))) {
        throw new Error('Unexpected sessions response; expected an array or data array');
      }
      const s = normalizeSessions(response);
      setSessions(s);
      setLive(state.live);
      setLastSuccess(state.lastSuccess);
      setCur((c) => (c && s.find((x) => x.id === c.id)) || s[0] || null);
    } catch (e) {
      if (e.name !== 'AbortError') {
        setError(e);
        setLive(false);
      }
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { loadSessions(); }, [loadSessions, apiUrl]);

  const refresh = useCallback(async () => {
    if (!cur || refreshRunning.current) return;
    refreshRunning.current = true;
    refreshRequest.current?.abort();
    const controller = new AbortController();
    refreshRequest.current = controller;
    setError(null);
    try {
      const [sensors, analysis, alerts] = await Promise.all([
        api(paths.sensors(cur.id), { signal: controller.signal }),
        api(paths.analysis(cur.id), { signal: controller.signal }),
        api(paths.alerts(cur.id), { signal: controller.signal }),
      ]);
      if (!Array.isArray(sensors)) throw new Error('Unexpected sensor response');
      if (!analysis || typeof analysis !== 'object') throw new Error('Unexpected analysis response');
      if (!Array.isArray(alerts)) throw new Error('Unexpected alerts response');
      const chosen = sensors.some((s) => s.id === ch) ? ch : sensors[0]?.id;
      if (chosen !== ch) setCh(chosen);
      setData({ sensors, analysis, alerts });
      setVib(chosen ? await api(paths.vibration(cur.id, chosen), { signal: controller.signal }) : null);
      const source = normalizeSource(cur.source);
      const healthy = sessions.find((x) => normalizeSource(x.source) === source && x.condition === 'healthy' && x.id !== cur.id);
      setBaseVib(cmp && healthy && chosen ? await api(paths.vibration(healthy.id, chosen), { signal: controller.signal }) : null);
      setLive(state.live);
      setLastSuccess(state.lastSuccess);
    } catch (e) {
      if (e.name !== 'AbortError') {
        setError(e);
        setLive(false);
      }
    } finally {
      refreshRunning.current = false;
    }
  }, [cur, ch, cmp, sessions]);
  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => {
    const t = setInterval(refresh, POLL);
    const clock = setInterval(() => setNow(Date.now()), 1000);
    return () => { clearInterval(t); clearInterval(clock); };
  }, [refresh]);

  useEffect(() => { // Healthy vs changed-stiffness, same data source only
    if (!cur) return;
    comparisonRequest.current?.abort();
    const controller = new AbortController();
    comparisonRequest.current = controller;
    const source = normalizeSource(cur.source);
    const same = sessions.filter((s) => normalizeSource(s.source) === source);
    const h = same.find((s) => s.condition === 'healthy');
    const list = h ? [h, ...same.filter((s) => s.condition !== 'healthy')] : [];
    Promise.all(list.map(async (s) => ({ s, a: await api(paths.analysis(s.id), { signal: controller.signal }) })))
      .then(setRows)
      .catch((e) => { if (e.name !== 'AbortError') setRows([]); });
    return () => controller.abort();
  }, [cur, sessions]);

  useEffect(() => () => {
    sessionRequest.current?.abort();
    refreshRequest.current?.abort();
    comparisonRequest.current?.abort();
  }, []);

  if (loading) return <p className="empty" style={{ padding: 20 }}>Loading sessions…</p>;
  if (error && !cur) return <p className="empty" style={{ padding: 20 }}>Unable to load sessions: {error.message}</p>;
  if (!cur) return <p className="empty" style={{ padding: 20 }}>No sessions are available.</p>;
  const source = normalizeSource(cur.source);
  const sim = source === 'simulation';
  const stale = isStale(lastSuccess, now, 30000);
  const condition = normalizeCondition(cur.condition);
  return (
    <>
      <header>
        <h1>StrataTwin · Truss Bridge Digital Twin</h1>
        <SrcPill source={cur.source} /> <span className="small mut">{cur.id} · {condition === 'healthy' ? 'Healthy' : condition === 'changed-stiffness' ? 'Changed stiffness' : 'Condition unknown'}</span>
        <span className="sp" />
        <input aria-label="API base URL" value={apiUrl} placeholder="/api" onChange={(e) => setApiUrl(e.target.value)} onBlur={() => { const next = apiUrl.trim() || '/api'; setBase(next); setApiUrl(next); loadSessions(); }} onKeyDown={(e) => e.key === 'Enter' && e.currentTarget.blur()} />
        <span className={`pill ${live && !stale ? 'st-normal' : 'st-insufficient'}`}>{live && !stale ? 'API connected' : live ? 'API stale · last successful update' : 'API unavailable'}</span>
        {mockMode && <span className="pill st-potential">MOCK DATA · development only</span>}
      </header>
      <main>
        <div className="col">
          <section className={`card ${sim ? 'sim' : ''}`}>
            <h2>Bridge model and sensor locations</h2>
            <div className={`view ${sim ? '' : 'phy'}`}><Bridge3D sensors={data.sensors} analysis={data.analysis} selected={ch} onSelect={setCh} /></div>
            <p className="banner">
              {mockMode
                ? 'Placeholder mock data: not measured or processed by the StrataTwin system.'
                : sim
                  ? 'Simulation data: generated by a virtual test, not measured on a physical bridge.'
                  : source === 'physical'
                    ? 'Physical data: measured by sensors on the test bridge.'
                    : 'Data source unknown or unclassified.'}
            </p>
            <div className="legend">
              <span><i className="dot" style={{ background: '#1fae98' }} />Sensor online</span>
              <span><i className="dot" style={{ background: '#a855d6' }} />Sensor fault</span>
              <span><i className="dot" style={{ border: '2px dashed #a855d6' }} />Sensor offline</span>
              <span className="mut">Drag to rotate · scroll to zoom · click a sensor to chart it</span>
            </div>
          </section>
          <section className={`card ${sim ? 'sim' : ''}`}>
            <h2>Vibration (acceleration)</h2>
            <div className="tabs">{data.sensors.map((s) => (
              <button key={s.id} aria-pressed={s.id === ch} onClick={() => setCh(s.id)}>{s.id}{s.status !== 'online' ? ' ⚠' : ''}</button>))}</div>
            <label className="small"><input type="checkbox" checked={cmp} onChange={(e) => setCmp(e.target.checked)} /> Overlay healthy baseline from the same data source</label>
            {cmp && source !== 'unknown' && !base && !loading && <p className="small mut">No healthy baseline is available for this data source.</p>}
            <Chart vib={vib} base={base} source={cur.source} ch={ch} />
          </section>
        </div>
        <div className="col">
          <section className="card"><h2>Test sessions</h2><SessionList sessions={sessions} cur={cur} onPick={setCur} /></section>
          <section className="card"><h2>Analysis results</h2><Analysis a={data.analysis} sensors={data.sensors} /></section>
          <section className="card"><h2>Sensors</h2><SensorTable sensors={data.sensors} ch={ch} onPick={setCh} /></section>
          <section className="card"><h2>Alerts</h2><Alerts alerts={data.alerts} /></section>
          <section className="card"><h2>Healthy vs changed stiffness</h2><CompareTable rows={rows} source={cur.source} /></section>
        </div>
      </main>
    </>
  );
}
