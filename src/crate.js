// The crate. Every sleeve is a hinged card with weight: a finger tips it past upright, gravity does the rest, and it lands on its neighbours.
import * as THREE from 'three';
import { M, clamp, damp } from './util.js';
const BACK = -.297, FRONT = .60, GAP = .0044, L = .315;
const cache = new Map(), loader = new THREE.TextureLoader().setCrossOrigin('anonymous'); let maxAniso = 8;
export function coverTexture(url) { // small least-recently-used cache, so a 500-album library stays light
  let c = cache.get(url); if (c) { cache.delete(url); cache.set(url, c); return c; }
  c = loader.loadAsync(url).then(t => { t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = maxAniso; return t; }); c.catch(() => cache.delete(url)); cache.set(url, c);
  if (cache.size > 70) { const [k, v] = cache.entries().next().value; cache.delete(k); v.then(t => t.users ? cache.set(k, v) : t.dispose()).catch(() => {}); } return c;
}
export class Sleeve {
  constructor(st) { this.g = st.N.sleeve.clone(true); this.g.position.set(0, 0, 0); this.g.traverse(o => { if (o.isMesh) { o.userData.sleeve = this; if (o.material.name === 'cover') { o.material = o.material.clone(); o.material.name = 'cover'; this.m = o.material; } } }); this.g.rotation.order = 'YXZ'; this.th = BACK; this.w = 0; this.gap = Math.random() * .011 - .002; this.jx = (Math.random() - .5) * .006; this.jr = (Math.random() - .5) * .012; }
  set(album) { if (this.album === album) return this; this.album = album; if (this.tex) this.tex.users--; this.tex = null; this.m.map = null; this.m.color.set(album.tint || 0x6b5f4e); this.m.needsUpdate = true;
    if (album.cover) coverTexture(album.cover).then(t => { if (this.album !== album) return; t.users = (t.users || 0) + 1; this.tex = t; this.m.map = t; this.m.color.set(0xffffff); this.m.needsUpdate = true; }).catch(() => {}); return this; }
}
export class Crate {
  constructor(st, fx) { this.st = st; this.fx = fx; this.root = new THREE.Group(); st.scene.add(this.root); this.slots = new Map(); this.free = []; this.albums = []; this.goal = this.front = 0; this.cur = 0; this.rest = true; this.clock = 0; this.acc = 0; this.out = new Set(); }
  setAlbums(a) { for (const [i, s] of this.slots) if (!this.out.has(s)) this.drop(i); this.slots.clear(); this.albums = a; this.goal = this.front = this.cur = 0; }
  drop(i) { const s = this.slots.get(i); this.slots.delete(i); if (s && !this.out.has(s)) { this.root.remove(s.g); this.free.push(s); } }
  go(i) { this.goal = clamp(Math.round(i), 0, Math.max(0, this.albums.length - 1)); }
  get current() { return this.slots.get(this.front); }
  take(s) { this.out.add(s); return s; } // lifted out of the crate
  giveBack(s) { this.out.delete(s); const i = this.albums.indexOf(s.album); if (i < 0 || (this.slots.has(i) && this.slots.get(i) !== s)) { s.g.removeFromParent(); this.free.push(s); } else { this.slots.set(i, s); this.root.add(s.g); s.th = -.02; s.w = -.6; } }
  slotPose(i) { return new THREE.Vector3(M.crate.x, M.crate.y, M.crate.z - (i - this.cur) * GAP + .006); }
  nudge(v) { for (const [i, s] of this.slots) if (Math.abs(i - (this.rest ? this.lo : this.front)) < 5 && !this.out.has(s)) s.w += v * (1 - Math.abs(i - (this.rest ? this.lo : this.front)) / 6); }
  tick(dt) {
    const n = this.albums.length; if (!n) return;
    if (this.front !== this.goal) { this.clock += dt; const d = Math.abs(this.goal - this.front), every = clamp(.10 / Math.sqrt(d), .010, .085); while (this.clock > every && this.front !== this.goal) { this.clock -= every; const s = Math.sign(this.goal - this.front), k = s > 0 ? this.front : this.front - 1; this.front += s; const q = this.slots.get(k); if (q) q.w += s * (3.2 + Math.random()); this.fx?.flick(d); } } else this.clock = 0;
    this.cur = damp(this.cur, this.front, 10, dt); const c = Math.round(this.cur), lo = (this.lo = Math.max(0, c - 9)), hi = Math.min(n - 1, c + 15);
    for (const i of [...this.slots.keys()]) if ((i < lo || i > hi) && !this.out.has(this.slots.get(i))) this.drop(i);
    for (let i = lo; i <= hi; i++) if (!this.slots.has(i) && ![...this.out].some(s => s.album === this.albums[i])) { const s = (this.free.pop() || new Sleeve(this.st)).set(this.albums[i]); const f = i < this.front && !this.rest; s.th = f ? FRONT : BACK; s.w = 0; this.slots.set(i, s); this.root.add(s.g); }
    const S = []; for (let i = hi; i >= lo; i--) { const s = this.slots.get(i); if (s && !this.out.has(s)) { s.i = i; S.push(s); } } // back to front
    this.acc += Math.min(dt, .05); const h = 1 / 240; while (this.acc >= h) { this.acc -= h;
      for (const s of S) { const dir = !this.rest && s.i < this.front ? 1 : -1; let a = 46 * Math.sin(s.th) - 5.5 * s.w; if (dir > 0 ? s.th < .14 : s.th > -.10) a += clamp((dir * .24 - s.th) * 190, -58, 58); s.w += a * h; s.th += s.w * h; }
      for (let k = 0; k < 3; k++) { let p = null; for (const s of S) { const min = p ? p.th + s.gap : BACK; if (s.th < min) { const e = min - s.th; if (p) { s.th += e * .5; p.th -= e * .5; const rel = p.w - s.w; if (rel > 0) { const j = rel * .5 * 1.12; s.w += j; p.w -= j; } } else { s.th = min; if (s.w < 0) s.w *= -.16; } } p = s; }
        for (let j = S.length - 1; j >= 0; j--) { const s = S[j], q = S[j + 1], max = q ? q.th - q.gap : FRONT; if (s.th > max) { if (q) { const e = s.th - max; s.th -= e * .5; q.th += e * .5; const rel = s.w - q.w; if (rel > 0) { s.w -= rel * .56; q.w += rel * .56; } } else { s.th = max; if (s.w > 0) s.w *= -.14; } } } }
      if (S[0] && S[0].th < BACK) { S[0].th = BACK; S[0].w = Math.max(0, S[0].w); } }
    for (const s of S) { const p = this.slotPose(s.i); s.g.position.set(p.x + s.jx, p.y, p.z); s.g.rotation.set(s.th, s.jr * .5, 0); s.g.visible = true; }
  }
}
