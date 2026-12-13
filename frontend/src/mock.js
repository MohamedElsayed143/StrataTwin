// PLACEHOLDER data. Positions, frequencies and signals are invented for UI development only.
export const POS = { S1:[-6,0,1.2], S2:[-2,0,1.2], S3:[2,0,1.2], S4:[6,0,1.2], S5:[0,2,1.2], S6:[0,0,-1.2] };
const SESS = [
  { id:'SIM-001', source:'simulation', condition:'healthy', label:'Virtual test · healthy', started:'2026-11-02T09:10:00Z' },
  { id:'SIM-002', source:'simulation', condition:'changed-stiffness', label:'Virtual test · changed stiffness', started:'2026-11-02T09:40:00Z' },
  { id:'PHY-001', source:'physical', condition:'healthy', label:'Bench test · healthy', started:'2026-11-05T13:00:00Z' },
  { id:'PHY-002', source:'physical', condition:'changed-stiffness', label:'Bench test · changed stiffness', started:'2026-11-05T13:35:00Z' },
  { id:'PHY-003', source:'physical', condition:'changed-stiffness', label:'Bench test · changed stiffness (device loss)', started:'2026-11-06T10:05:00Z' },
];
const FREQ = { healthy:{ simulation:12.4, physical:8.6 }, 'changed-stiffness':{ simulation:11.1, physical:7.9 } };
const rng = (s) => () => { s|=0; s=s+0x6D2B79F5|0; let t=Math.imul(s^s>>>15,1|s); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; };
const sOf = (id) => SESS.find((s) => s.id === id);
function sensors(id) {
  return Object.keys(POS).map((k) => {
    let status='online', why='';
    if (id==='PHY-003' && k==='S4') { status='offline'; why='No heartbeat from device'; }
    if (id==='PHY-003' && k==='S2') { status='fault'; why='Flat-line signal'; }
    return { id:k, position:POS[k], status, statusDetail:why, sampleRateHz:200, sampleRateKind:'target',
      lastSeen: status==='offline' ? '2026-11-06T10:07:12Z' : sOf(id).started, region:null, regionEvidence:false };
  });
}
function vib(id, sid) {
  const st = sensors(id).find((s) => s.id === sid);
  if (!st || st.status !== 'online') return { sensorId:sid, sampleRateHz:200, effectiveSamplingRateHz:null, sampleRateKind:'target', unit:'m/s²', samples:null };
  const s=sOf(id), f=FREQ[s.condition][s.source], k=+sid.slice(1), r=rng(k*97+id.length*13+(s.condition[0]==='h'?1:7)), A=.6+.08*k;
  return { sensorId:sid, sampleRateHz:200, effectiveSamplingRateHz:null, sampleRateKind:'target', unit:'m/s²', samples:Array.from({length:256},(_,n)=>{
    const t=n/200; return A*Math.sin(2*Math.PI*f*t+k)+.25*A*Math.sin(2*Math.PI*2.7*f*t)+(r()-.5)*.3*A; }) };
}
function analysis(id) {
  const s=sOf(id), sn=sensors(id), ok=sn.filter((x)=>x.status==='online').length;
  const base=FREQ.healthy[s.source], cur=FREQ[s.condition][s.source], sh=(cur-base)/base*100;
  const localization={ supported:false, region:null, note:'Not shown: sensor-to-region mapping is not yet supported by experimental evidence.' };
  if (ok < sn.length-1) return { state:'insufficient', channelsUsed:ok, channelsTotal:sn.length, dominantHz:null, baselineHz:base, shiftPct:null,
    reason:'Too few valid sensor channels to judge structural condition. This is a data problem, not a structural finding.', localization };
  const pot=Math.abs(sh)>5;
  return { state:pot?'potential':'normal', channelsUsed:ok, channelsTotal:sn.length, dominantHz:cur, baselineHz:base, shiftPct:sh,
    reason:pot?'Dominant frequency moved away from the healthy baseline.':'Dominant frequency matches the healthy baseline.', localization };
}
function alerts(id) {
  const a=analysis(id), out=[], t=sOf(id).started;
  sensors(id).filter((s)=>s.status!=='online').forEach((s)=>out.push({ id:'a'+s.id, kind:'sensor', severity:'fault', title:`Sensor ${s.id} ${s.status}`, detail:s.statusDetail, time:t }));
  if (a.state==='potential') out.push({ id:'s1', kind:'structural', severity:'warning', title:'Potential anomaly', detail:`Dominant frequency shifted ${a.shiftPct.toFixed(1)}% vs healthy baseline.`, time:t });
  if (a.state==='insufficient') out.push({ id:'s2', kind:'structural', severity:'info', title:'Insufficient data', detail:'Analysis could not run on enough valid channels.', time:t });
  return out;
}
export function mock(path) {
  let m;
  if (path==='/sessions') return SESS;
  if ((m=path.match(/^\/sessions\/([^/]+)\/sensors$/))) return sensors(m[1]);
  if ((m=path.match(/^\/sessions\/([^/]+)\/vibration\?sensor=(\w+)$/))) return vib(m[1], m[2]);
  if ((m=path.match(/^\/sessions\/([^/]+)\/analysis$/))) return analysis(m[1]);
  if ((m=path.match(/^\/sessions\/([^/]+)\/alerts$/))) return alerts(m[1]);
  throw new Error('unknown path ' + path);
}
