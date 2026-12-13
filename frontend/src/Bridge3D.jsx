import React, { useMemo } from 'react';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Html } from '@react-three/drei';
import * as THREE from 'three';

const N = 8, L = 16, W = 1.2, H = 2, DX = L / N;
const P = (i, y, z) => [-L / 2 + i * DX, y, z];

function Bar({ a, b, r, color }) {
  const { pos, quat, len } = useMemo(() => {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), v = B.clone().sub(A);
    return { pos: A.clone().add(B).multiplyScalar(0.5), len: v.length(),
      quat: new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), v.normalize()) };
  }, [a, b]);
  return <mesh position={pos} quaternion={quat}><cylinderGeometry args={[r, r, len, 8]} /><meshStandardMaterial color={color} roughness={0.55} /></mesh>;
}

// Procedural Warren-style truss: chords, verticals, alternating diagonals, cross beams, deck, piers.
function Truss() {
  const bars = useMemo(() => {
    const out = [];
    [-W, W].forEach((z) => {
      for (let i = 0; i < N; i++) {
        out.push({ a: P(i, 0, z), b: P(i + 1, 0, z), r: 0.07, c: '#35597a' });
        out.push({ a: P(i, H, z), b: P(i + 1, H, z), r: 0.07, c: '#35597a' });
        out.push({ a: P(i, i % 2 ? H : 0, z), b: P(i + 1, i % 2 ? 0 : H, z), r: 0.045, c: '#7a9bb8' });
      }
      for (let i = 0; i <= N; i++) out.push({ a: P(i, 0, z), b: P(i, H, z), r: 0.045, c: '#7a9bb8' });
    });
    for (let i = 0; i <= N; i++) {
      out.push({ a: P(i, 0, -W), b: P(i, 0, W), r: 0.04, c: '#9fb2c2' });
      out.push({ a: P(i, H, -W), b: P(i, H, W), r: 0.04, c: '#9fb2c2' });
    }
    return out;
  }, []);
  return (
    <group>
      {bars.map((b, i) => <Bar key={i} a={b.a} b={b.b} r={b.r} color={b.c} />)}
      <mesh position={[0, 0.05, 0]}><boxGeometry args={[L, 0.1, W * 2 + 0.3]} /><meshStandardMaterial color="#8c99a5" transparent opacity={0.55} /></mesh>
      {[-L / 2, L / 2].map((x) => <mesh key={x} position={[x, -0.65, 0]}><boxGeometry args={[0.8, 1.2, W * 2 + 0.6]} /><meshStandardMaterial color="#5b6a77" /></mesh>)}
    </group>
  );
}

const COLOR = { online: '#1fae98', fault: '#a855d6', offline: '#a855d6' };

function Sensor({ s, selected, onSelect }) {
  const off = s.status === 'offline';
  const position = Array.isArray(s.position)
    && s.position.length === 3
    && s.position.every((value) => typeof value === 'number' && Number.isFinite(value))
    ? s.position
    : null;
  if (!position) return null;
  return (
    <group position={position} onClick={(e) => { e.stopPropagation(); onSelect(s.id); }}>
      <mesh scale={selected ? 1.35 : 1}><sphereGeometry args={[0.24, 20, 16]} />
        <meshStandardMaterial color={COLOR[s.status] || '#888'} transparent={off} opacity={off ? 0.35 : 1} /></mesh>
      {s.status !== 'online' && <mesh rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.4, 0.04, 8, 28]} /><meshBasicMaterial color="#a855d6" /></mesh>}
      <Html center distanceFactor={14} position={[0, 0.5, 0]} style={{ pointerEvents: 'none' }}><span className="tag">{s.id}</span></Html>
    </group>
  );
}

export default function Bridge3D({ sensors, analysis, selected, onSelect }) {
  // A region is highlighted ONLY when the backend marks localization as supported AND a sensor has evidence-backed mapping.
  const loc = analysis?.localization;
  const showRegion = analysis?.state === 'potential' && loc?.supported && loc?.region?.xRange && sensors.some((s) => s.regionEvidence && s.region);
  const xr = loc?.region?.xRange;
  return (
    <Canvas camera={{ position: [14, 10, 16], fov: 38 }} dpr={[1, 2]}>
      <hemisphereLight args={['#ffffff', '#667788', 0.95]} />
      <directionalLight position={[8, 14, 10]} intensity={0.6} />
      <Truss />
      {showRegion && <mesh position={[(xr[0] + xr[1]) / 2, 1, 0]}><boxGeometry args={[xr[1] - xr[0], 2.4, 3]} /><meshBasicMaterial color="#e08a1e" transparent opacity={0.25} /></mesh>}
      {sensors.map((s) => <Sensor key={s.id} s={s} selected={s.id === selected} onSelect={onSelect} />)}
      <OrbitControls makeDefault target={[0, 0.8, 0]} minDistance={10} maxDistance={45} maxPolarAngle={1.5} />
    </Canvas>
  );
}
