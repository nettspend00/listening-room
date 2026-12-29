// Everything you can own or change, and what it does to the sound. Prices are in coins, and coins only come from listening.
import { STUFF } from './roomsound.js';
export const COINS_A_MINUTE = 4;
export const KIND = {
  spk: { title: 'Speakers', list: [ // y: height of the sound above its foot, r: room it needs, tall: stands on the floor
    { id: 'globe', name: 'Orbit', price: 0, line: 'Small white globes. Light and airy, not much deep bass.', r: .14, y: .19, sound: { Low: 66, High: 17000, Beam: .25, Bumps: [{ Hz: 170, Q: 1, DB: 1.5 }] }, marks: [2, 3, 1] },
    { id: 'monitor', name: 'Bookend', price: 160, line: 'Compact studio boxes. Honest and even, nothing added.', r: .15, y: .20, sound: { Low: 47, High: 20000, Beam: .42, Bumps: [] }, marks: [3, 4, 3] },
    { id: 'tower', name: 'Longfellow', price: 420, line: 'Floor speakers with two bass cones. You feel the low notes.', r: .22, y: .78, tall: true, sound: { Low: 28, High: 21000, Beam: .5, Bumps: [{ Hz: 58, Q: .9, DB: 1.2 }] }, marks: [5, 4, 3] },
    { id: 'horn', name: 'Foghorn', price: 700, line: 'A big horn. Loud, live, and voices jump out at you.', r: .33, y: .95, tall: true, sound: { Low: 40, High: 15500, Beam: .92, Bumps: [{ Hz: 900, Q: .9, DB: 3 }, { Hz: 2600, Q: 1.2, DB: 2 }] }, marks: [4, 3, 5] },
    { id: 'panel', name: 'Thin Air', price: 950, line: 'Tall see-through panels. The clearest sound here, soft in the bass.', r: .24, y: 1.0, tall: true, sound: { Low: 45, High: 22000, Beam: .7, Bumps: [{ Hz: 9000, Q: .7, DB: 1.5 }] }, marks: [3, 5, 4] }] },
  deck: { title: 'Record players', list: [
    { id: 1, name: 'Creamline', price: 0, line: 'The one you started with. Warm, with a tiny wobble.', sound: { High: 15500, Width: .82, Wow: .14 }, marks: [2, 2, 3] },
    { id: 2, name: 'Old Oak', price: 220, line: 'Walnut and brass, driven by a belt. Smoother and wider.', sound: { High: 17500, Width: .90, Wow: .07 }, marks: [3, 3, 4] },
    { id: 3, name: 'Steady Hand', price: 380, line: 'Silver and black, straight from the motor. Rock steady.', sound: { High: 19000, Width: .95, Wow: .03 }, marks: [4, 5, 4] },
    { id: 4, name: 'Bedrock', price: 800, line: 'A slab of slate. Every detail in the groove.', sound: { High: 21500, Width: 1, Wow: .01 }, marks: [5, 5, 5] }] },
  finish: { title: 'Wall', list: [{ id: 'plaster', name: 'Plaster', price: 0 }, { id: 'brick', name: 'Painted brick', price: 140 }, { id: 'concrete', name: 'Concrete', price: 120 }] },
  floor: { title: 'Floor', list: [{ id: 'walnut', name: 'Walnut', price: 0 }, { id: 'oak', name: 'Oak', price: 80 }, { id: 'ash', name: 'Pale ash', price: 80 }, { id: 'black', name: 'Black', price: 80 }] },
  rug: { title: 'Rug', list: [{ id: 'rug1', name: 'Round', price: 0 }, { id: 'rug2', name: 'Patterned', price: 120 }, { id: 'rug3', name: 'Thick cream', price: 140 }, { id: 'none', name: 'No rug', price: 0 }] },
  seat: { title: 'Seat', list: [{ id: 'sofa', name: 'Sofa', price: 0 }, { id: 'lounge', name: 'Leather chair', price: 180 }] },
  panels: { title: 'Wall panels', list: [{ id: 'off', name: 'None', price: 0 }, { id: 'on', name: 'Cloth and slats', price: 150 }] },
};
export const PAINT = { paint: ['#5b6554', '#36474f', '#7d4a3a', '#8a7a5e', '#6b5a6e', '#2f3a34', '#a39c8d', '#8f5f3c', '#3f5a6b', '#6e2f2a'], curtain: ['#b0a58f', '#6f7f78', '#8c4a34', '#3b4450', '#c9b48a', '#5a4a5c'], fabric: ['#ae7b59', '#5f7466', '#3f4f66', '#8f3f2c', '#8c8478', '#c0a062'], shade: ['#cd5e2f', '#e8d9b8', '#31543f', '#2b4a6b', '#7a2432', '#c79a2e'] };
export const START = { coins: 150, owned: Object.entries(KIND).flatMap(([k, v]) => v.list.filter(i => !i.price).map(i => `${k}:${i.id}`)), spk: 'globe', deck: 1, finish: 'plaster', floor: 'walnut', rug: 'rug1', seat: 'sofa', panels: 'off', paint: PAINT.paint[0], curtain: PAINT.curtain[0], fabric: PAINT.fabric[0], shade: PAINT.shade[0], glow: 1, low: [{ x: -.835, z: .245 }, { x: .835, z: .245 }], tall: [{ x: -1.30, z: .55 }, { x: 1.30, z: .80 }], eq: [0, 0, 0], toe: .6, phones: null, mods: {}, room3d: false, armed: false, favs: [null, null, null], heard: 0 };
export const item = (kind, id) => KIND[kind].list.find(i => i.id === id) || KIND[kind].list[0];

// ---- the room as the sound sees it
export const ROOM = { lo: { x: -2.6, y: 0, z: 0 }, hi: { x: 2.6, y: 2.5, z: 4.4 } }, SPOT = { x: -.1, z: 3.1 }; // SPOT: where the speakers are aimed
const mix = (a, b, f) => a.map((v, i) => v + (b[i] - v) * f), plus = (...L) => L.reduce((a, b) => a.map((v, i) => v + b[i]));
export function surfaces(n) { // left, right, floor, ceiling, front, back
  const w = { plaster: STUFF.plaster, brick: STUFF.brick, concrete: STUFF.concrete }[n.finish], P = n.panels === 'on', rug = { none: [STUFF.wood, 0], rug1: [STUFF.rug, .24], rug2: [STUFF.rug, .32], rug3: [STUFF.carpet, .34] }[n.rug] || [STUFF.wood, 0];
  return { Absorb: [mix(mix(mix(w, STUFF.glass, .15), STUFF.curtain, .28), STUFF.foam, P ? .25 : 0), mix(w, STUFF.foam, P ? .2 : 0), mix(STUFF.wood, rug[0], rug[1]), STUFF.plaster, mix(w, STUFF.wood, P ? .4 : .1), w].map(a => a.map(v => +v.toFixed(3))), Soft: plus(n.seat === 'sofa' ? [1.4, 3, 3.6] : [.7, 1.4, 1.7], [1, 1.5, 1.3]) };
}

// ---- things you can bump into, seen from above: [x0, x1, z0, z1]
const round = (x, z, r) => [x - r, x + r, z - r, z + r], CABINET = [-1.0, 1.0, 0, .46], FIXED = [CABINET, round(1.66, .38, .20), round(.72, 3.62, .21), round(-2.12, 3.86, .15), [2.24, 2.6, 2.78, 3.92], [-2.6, -2.42, 1.08, 1.98]];
export const solids = n => [...FIXED, n.seat === 'sofa' ? [-1.484, .384, 3.193, 4.075] : [-.668, .064, 3.102, 4.052]];
export function pushOut(p, r, boxes) { // slides a circle out of whatever it is in, the short way
  for (let k = 0; k < 6; k++) { let hit = false; for (const [x0, x1, z0, z1] of boxes) { const cx = Math.min(x1, Math.max(x0, p.x)), cz = Math.min(z1, Math.max(z0, p.z)); let dx = p.x - cx, dz = p.z - cz; const d = Math.hypot(dx, dz); if (d >= r - 1e-5) continue; hit = true;
      if (d > 1e-6) { p.x = cx + dx / d * r; p.z = cz + dz / d * r; } else { const L = [[p.x - x0, 'x', x0 - r], [x1 - p.x, 'x', x1 + r], [p.z - z0, 'z', z0 - r], [z1 - p.z, 'z', z1 + r]].filter(([, a, v]) => v > ROOM.lo[a] + r && v < ROOM.hi[a] - r).sort((a, b) => a[0] - b[0])[0]; if (L) p[L[1]] = L[2]; } } if (!hit) break; } return p; }
export function fit(kind, x, z, n, other) { // the nearest place a speaker can really stand
  const r = kind.r; if (!kind.tall && z < .5 && Math.abs(x) < 1.05) return { x: x < 0 ? Math.min(-.56, Math.max(-.86, x)) : Math.min(.86, Math.max(.82, x)), z: .245 }; // on the cabinet, clear of the player and the crate
  const p = { x, z }, box = [...solids(n), ...(other ? [round(other.x, other.z, r * .8)] : [])], m = r + .03; for (let k = 0; k < 4; k++) { p.x = Math.min(ROOM.hi.x - m, Math.max(ROOM.lo.x + m, p.x)); p.z = Math.min(ROOM.hi.z - m, Math.max(ROOM.lo.z + m, p.z)); pushOut(p, r, box); } return p; }
