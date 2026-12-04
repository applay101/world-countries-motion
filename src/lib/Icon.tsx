// Renders an icon from the digital library: "fluent-emoji-flat:<name>" (colour emoji), "lucide:<name>" (line icons),
// "circle-flags:<iso2>" (round flags), "fluent-3d:<name>" (Microsoft 3D emoji, PNG), "lib:<name>" (Hossein's stickers, PNG)
// and "anim:<name>" (Google Noto animated emoji, Lottie, CC BY 4.0). pipeline/prepare.py copies only the icons a script uses
// into src/data/icons.json, and the Lottie data of anim: icons into src/data/anims.json (an anim: icon whose animation
// could not be fetched falls back to its static twin in icons.json).
import React from 'react';
import { Lottie } from '@remotion/lottie';
import ICONS from '../data/icons.json';
import ANIMS from '../data/anims.json';

const LIB = ICONS as Record<string, string>;
const AN = ANIMS as Record<string, any>;
export const isIcon = (s?: string) => !!s && /^(fluent-emoji-flat|circle-flags|lucide|fluent-3d|lib|anim):/.test(s);
export const isAnim = (s?: string) => !!s && s.startsWith('anim:') && !!AN[s];

const Anim: React.FC<{ name: string }> = ({ name }) => (
  <Lottie animationData={AN[name]} loop style={{ width: '100%', height: '100%' }} />
);

export const Icon: React.FC<{ name: string; size: number; color?: string; style?: React.CSSProperties }> = ({ name, size, color, style }) => {
  if (isAnim(name)) return <div style={{ width: size, height: size, flexShrink: 0, ...style }}><Anim name={name} /></div>;
  return LIB[name] ? <div style={{ width: size, height: size, color: color ?? '#fff', flexShrink: 0, ...style }} dangerouslySetInnerHTML={{ __html: LIB[name] }} /> : null;
};

// the same icon inside an SVG (maps): centred at x,y
export const SvgIcon: React.FC<{ name: string; x: number; y: number; size: number; opacity?: number; rotate?: number }> = ({ name, x, y, size, opacity = 1, rotate = 0 }) => {
  if (isAnim(name)) return (
    <g transform={`translate(${x},${y}) rotate(${rotate})`} opacity={opacity}>
      <foreignObject x={-size / 2} y={-size / 2} width={size} height={size}><Anim name={name} /></foreignObject>
    </g>);
  const src = LIB[name]; if (!src) return null;
  const inner = src.replace('<svg ', `<svg x="${-size / 2}" y="${-size / 2}" width="${size}" height="${size}" `).replace(/ width="100%" height="100%"/, '');
  return <g transform={`translate(${x},${y}) rotate(${rotate})`} opacity={opacity} dangerouslySetInnerHTML={{ __html: inner }} />;
};
