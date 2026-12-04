// "model" scene: real 3D models from the library (Kenney CC0 kits: castles, ships, trains, cars, city blocks, space...)
// on a soft studio floor, popping in one by one on their cue words and turning slowly, with a title.
// Script: {"type": "model", "chapter"?, "title"?, "sub"?, "models": [["castle-kit/tower-square", "Label", "cueWord"?], ...] (1-4)}
// pipeline/prepare.py copies each GLB to public/models/<kit>/<name>.glb and sets scene._models.
import React, { useEffect, useMemo, useState } from 'react';
import { ThreeCanvas } from '@remotion/three';
import { continueRender, delayRender, staticFile } from 'remotion';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { W, H, cl, eOut, spokenAt, GOLD, TITLE, BODY } from '../lib/core';

const CACHE: Record<string, THREE.Group> = {};
const useModels = (srcs: string[]) => {
  const [h] = useState(() => delayRender('models'));
  const [ready, setReady] = useState(() => srcs.every((s) => CACHE[s]));
  useEffect(() => {
    const loader = new GLTFLoader();
    Promise.all(srcs.map((s) => (CACHE[s] ? Promise.resolve() : loader.loadAsync(staticFile(s)).then((g) => {
      const root = g.scene; const box = new THREE.Box3().setFromObject(root); const size = box.getSize(new THREE.Vector3());
      const k = 1.6 / Math.max(size.x, size.y, size.z, 1e-6); root.scale.setScalar(k);
      const b2 = new THREE.Box3().setFromObject(root); const c = b2.getCenter(new THREE.Vector3());
      root.position.set(-c.x, -b2.min.y, -c.z);  // centred, standing on the floor
      root.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      const wrap = new THREE.Group(); wrap.add(root); CACHE[s] = wrap;
    }).catch(() => undefined)))).then(() => { setReady(true); continueRender(h); });
  }, [h]);
  return ready;
};

type M = { src: string; label?: string; cue?: string };
export const Model3D: React.FC<{ t: number; seg: any; i: number }> = ({ t, seg }) => {
  const models = (seg.scene._models ?? []) as M[];
  const ready = useModels(models.map((m) => m.src));
  const n = Math.max(1, models.length);
  const at = models.map((m, k) => (m.cue ? spokenAt(seg, m.cue) : null) ?? seg.start + 0.4 + k * Math.min(1.6, (seg.end - seg.start - 1) / n));
  const p = cl((t - seg.start) / 0.6), out = cl((seg.end - t) / 0.5);
  const gap = 2.1, x0 = -((n - 1) * gap) / 2;
  const floor = useMemo(() => new THREE.CircleGeometry(9, 64), []);
  if (!ready) return null;
  return (<div style={{ position: 'absolute', inset: 0, opacity: Math.min(p, out),
    background: 'radial-gradient(ellipse at 50% 40%, #2b3d5c 0%, #0d1424 70%, #070b14 100%)' }}>
    <ThreeCanvas width={W} height={H} camera={{ fov: 32, position: [0, 2.2, 6.2 + n * 0.9] }} shadows gl={{ antialias: true, preserveDrawingBuffer: true }}
      style={{ position: 'absolute', inset: 0 }} onCreated={({ camera }) => camera.lookAt(0, 0.7, 0)}>
      <hemisphereLight args={['#dfe9ff', '#3a2a18', 0.9]} />
      <directionalLight position={[4, 7, 5]} intensity={2.4} castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-8} shadow-camera-right={8} shadow-camera-top={8} shadow-camera-bottom={-8} />
      <directionalLight position={[-5, 3, -4]} intensity={0.8} color="#9fc4ff" />
      <mesh geometry={floor} rotation={[-Math.PI / 2, 0, 0]} receiveShadow><meshStandardMaterial color="#1b2740" roughness={0.95} /></mesh>
      {models.map((m, k) => {
        const g = CACHE[m.src]; if (!g) return null;
        const age = t - at[k]; const s = age <= 0 ? 0 : eOut(cl(age / 0.7)) * (1 + 0.08 * Math.sin(Math.min(age, 1) * Math.PI));
        return <group key={k} position={[x0 + k * gap, 0, 0]} scale={[s, s, s]} rotation={[0, -0.6 + (t - seg.start) * 0.35 + k * 0.4, 0]}><primitive object={g.clone()} /></group>;
      })}
    </ThreeCanvas>
    {models.map((m, k) => {
      const a = cl((t - at[k] - 0.3) / 0.4); if (!m.label || a <= 0) return null;
      const x = W / 2 + ((x0 + k * gap) / (n * gap + 1)) * W * 0.95;
      return <div key={'l' + k} style={{ position: 'absolute', left: x - 200, width: 400, top: H * 0.8, textAlign: 'center', opacity: a,
        transform: `translateY(${(1 - a) * 20}px)`, fontFamily: BODY, fontWeight: 800, fontSize: 40, color: '#fff', textShadow: '0 4px 16px rgba(0,0,0,.7)' }}>{m.label}</div>;
    })}
    {seg.scene.title ? <div style={{ position: 'absolute', top: 70, width: '100%', textAlign: 'center', fontFamily: TITLE, fontWeight: 800, fontSize: 78,
      color: '#fff', letterSpacing: 2, opacity: cl((t - seg.start - 0.2) / 0.5), textShadow: '0 8px 30px rgba(0,0,0,.6)' }}>{seg.scene.title}
      {seg.scene.sub ? <div style={{ fontFamily: BODY, fontSize: 36, fontWeight: 600, color: GOLD, marginTop: 6, letterSpacing: 0 }}>{seg.scene.sub}</div> : null}</div> : null}
  </div>);
};
