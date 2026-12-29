// Walking around the room: feet that push off and slow down, shoulders that slide along furniture, and a seat to sit in.
import { clamp, damp, lerp, ease } from './util.js'; import { ROOM, solids, pushOut } from './gear.js';
const R = .23, EYE = 1.58, SEATS = { sofa: { x: -.55, z: 3.60, y: 1.10, out: 2.90 }, lounge: { x: -.302, z: 3.62, y: 1.06, out: 2.82 } };
export class Roam {
  constructor(o) { Object.assign(this, o); this.p = { x: 0, z: 2.6 }; this.v = { x: 0, z: 0 }; this.yaw = this.pitch = 0; this.eye = EYE; this.keys = new Set(); this.sat = null; this.gone = 0; this.step = 0; this.bob = 0; this.soft = 0; }
  boxes() { const h = this.home, r = h.speaker.r * .85; return [...solids(h.now), ...h.spots.filter((q, i) => i !== this.carrying && (h.speaker.tall || q.z > .5)).map(q => [q.x - r, q.x + r, q.z - r, q.z + r])]; }
  free(p) { if (this.mods.fly) { p.x = clamp(p.x, ROOM.lo.x + .12, ROOM.hi.x - .12); p.z = clamp(p.z, ROOM.lo.z + .15, ROOM.hi.z - .12); return p; } for (let k = 0; k < 3; k++) { p.x = clamp(p.x, ROOM.lo.x + R + .05, ROOM.hi.x - R - .05); p.z = clamp(p.z, ROOM.lo.z + R + .05, ROOM.hi.z - R - .05); pushOut(p, R, this.boxes()); } return p; }
  start(cam) { this.p = this.free({ x: cam.position.x, z: Math.min(cam.position.z, 2.75) }); this.v = { x: 0, z: 0 }; this.eye = cam.position.y; const d = cam.getWorldDirection(cam.position.clone()); this.yaw = Math.atan2(-d.x, -d.z); this.pitch = Math.asin(clamp(d.y, -1, 1)); this.sat = null; this.keys.clear(); }
  look(dx, dy) { this.yaw -= dx * .0022; this.pitch = clamp(this.pitch - dy * .0022, -1.35, 1.35); }
  sit() { this.sat = SEATS[this.home.now.seat]; this.keys.clear(); let d = 0 - this.yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); this.turn = { from: this.yaw, by: d, p0: this.pitch, t: 0 }; }
  stand() { const s = this.sat; if (!s) return; this.sat = null; this.turn = null; this.p = this.free({ x: s.x, z: s.out }); this.from = { x: s.x, z: s.z, t: 0 }; }
  get on() { return this.keys.size > 0; }
  tick(dt) {
    const K = this.keys, f = (K.has('w') ? 1 : 0) - (K.has('s') ? 1 : 0), s = (K.has('d') ? 1 : 0) - (K.has('a') ? 1 : 0); if (this.sat && (f || s)) this.stand();
    if (this.turn) { const q = this.turn; q.t = Math.min(1, q.t + dt / .9); this.yaw = q.from + q.by * ease(q.t); this.pitch = lerp(q.p0, -.03, ease(q.t)); if (q.t >= 1) this.turn = null; }
    if (this.sat) { this.p.x = damp(this.p.x, this.sat.x, 5, dt); this.p.z = damp(this.p.z, this.sat.z, 5, dt); this.eye = damp(this.eye, this.sat.y, 4.5, dt); this.v.x = this.v.z = 0; this.bob = damp(this.bob, 0, 8, dt); return; }
    const m = this.mods; if (m.fly) { this.vy = damp(this.vy || 0, Math.sin(this.pitch) * f * 1.45 * m.speed, 9, dt); this.eye = clamp(this.eye + this.vy * dt, .10, 2.38); } else { this.vy = 0; this.eye = damp(this.eye, m.eye, 5, dt); } if (this.from) { this.from.t = Math.min(1, this.from.t + dt / .5); if (this.from.t >= 1) this.from = null; }
    const sp = (K.has('shift') ? 2.5 : 1.45) * m.speed, l = Math.hypot(f, s) || 1, c = Math.cos(this.yaw), n = Math.sin(this.yaw), tx = (-n * f + c * s) / l * sp, tz = (-c * f - n * s) / l * sp, k = f || s ? 9 : 11; this.v.x = damp(this.v.x, tx, k, dt); this.v.z = damp(this.v.z, tz, k, dt);
    const was = { ...this.p }, left = Math.max(1, Math.ceil(dt / .02)); for (let i = 0; i < left; i++) { this.p.x += this.v.x * dt / left; this.p.z += this.v.z * dt / left; this.free(this.p); } const dx = this.p.x - was.x, dz = this.p.z - was.z, d = Math.hypot(dx, dz); if (dt > 0) { this.v.x = lerp(this.v.x, dx / dt, .5); this.v.z = lerp(this.v.z, dz / dt, .5); }
    this.step += d; const go = clamp(d / Math.max(dt, 1e-4) / 1.45); this.bob = damp(this.bob, this.calm || m.fly ? 0 : go, 8, dt); if (this.step > .72) { this.step %= .72; if (!m.fly) this.foot?.(this.rug?.(this.p.x, this.p.z) > .001, clamp(d / Math.max(dt, 1e-4) / 2.5, .3, 1)); }
  }
  pose(pos, quat, E) { const a = this.step / .72 * Math.PI * 2, u = this.from ? 1 - ease(this.from.t) : 0; pos.set(lerp(this.p.x, this.from?.x ?? 0, u) + Math.cos(this.yaw) * Math.sin(a / 2) * .006 * this.bob, this.eye - (1 - Math.cos(a)) * .009 * this.bob, lerp(this.p.z, this.from?.z ?? 0, u)); quat.setFromEuler(E.set(this.pitch, this.yaw, 0, 'YXZ')); }
}
