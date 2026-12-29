import * as THREE from 'three';
export const V = (x, y, z) => new THREE.Vector3(x, z, -y); // Blender (z up) -> three (y up)
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));
export const ease = t => t * t * t * (t * (t * 6 - 15) + 10);
// measured from the Blender model
const ZT = .62, SP = [-.055, -.265], ZP = ZT + .092, ZR = ZP + .0305, ZA = ZR + .0225;
export const M = { ZT, ZP, ZR, spindle: V(SP[0], SP[1], ZR), pivot: V(.145, -.185, ZA), armL: .2254, armD: .2154, armOff: .0707, crate: V(.505, -.235, ZT + .009), lamp: V(-.44, -.33, 2.25), lampLen: .985, wallSleeve: V(-.5, -.046, ZT), knob: V(.178, -.40, ZP), R0: .1455, R1: .0615 };
// little time-driven animations that run on the room's clock, so everything pauses and tests together
const T = new Set();
export function tween(dur, fn, e = ease) { return new Promise(ok => T.add({ t: 0, dur, fn, e, ok })); }
export const wait = s => tween(s, () => {});
export function stepTweens(dt) { for (const q of [...T]) { q.t += dt; const k = q.dur ? clamp(q.t / q.dur) : 1; q.fn(q.e(k), k); if (k >= 1) { T.delete(q); q.ok(); } } }
export class Spring3 { // springy vector follower
  constructor(p, k = 90, z = 1) { this.p = p.clone(); this.v = new THREE.Vector3(); this.k = k; this.z = z; }
  step(to, dt) { const a = to.clone().sub(this.p).multiplyScalar(this.k).addScaledVector(this.v, -2 * this.z * Math.sqrt(this.k)); this.v.addScaledVector(a, dt); this.p.addScaledVector(this.v, dt); return this.p; }
}
export const el = (t, a = {}, ...k) => { const e = document.createElement(t); for (const [n, v] of Object.entries(a)) n.startsWith('on') ? e.addEventListener(n.slice(2), v) : n === 'text' ? (e.textContent = v) : e.setAttribute(n, v); e.append(...k); return e; };
export const grouped = (...kids) => { const out = []; for (const k of kids) k.tagName === 'H3' ? out.push(el('section', {}, k)) : out.length ? out.at(-1).append(k) : out.push(k); return out; }; // a heading and what belongs to it stay together
export const mmss = ms => { const s = Math.max(0, Math.floor(ms / 1000)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
