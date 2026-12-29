// Pendant lamp: a real pendulum with a bead chain hanging off its rim. Tug the chain to switch the light.
import * as THREE from 'three';
import { M, V, clamp } from './util.js';
const N = 15, SEG = .0125;
export class Lamp {
  constructor(st, fx) { this.st = st; this.fx = fx; this.g = st.N.pendant; this.a = new THREE.Vector2(.02, .012); this.w = new THREE.Vector2(); this.on = true; this.anchor0 = new THREE.Vector3(.098, -M.lampLen + .012, .055); this.pts = [...Array(N)].map((_, i) => { const p = M.lamp.clone().add(this.anchor0); p.y -= i * SEG; return { p, o: p.clone() }; });
    const beads = 3; this.beads = new THREE.InstancedMesh(new THREE.SphereGeometry(.0019, 8, 6), st.mat('brass'), N * beads); this.beads.castShadow = true; this.beads.frustumCulled = false; st.scene.add(this.beads); this.ball = st.N.pull; this.ball.traverse(o => o.isMesh && (o.frustumCulled = false)); this.per = beads; this.drag = null; this.armed = true; this.acc = 0; this.q = new THREE.Quaternion(); this.pivotDown = new THREE.Vector3(0, -M.lampLen, 0); }
  push(x, z) { this.w.x += x; this.w.y += z; }
  toggle() { this.on = !this.on; this.st.want = this.on ? 1 : 0; this.fx?.click(); this.onToggle?.(this.on); }
  tick(dt) {
    this.acc += Math.min(dt, .05); const h = 1 / 240; while (this.acc >= h) { this.acc -= h; const k = 9.81 / M.lampLen; this.w.x += (-k * Math.sin(this.a.x) - .32 * this.w.x) * h; this.w.y += (-k * Math.sin(this.a.y) - .32 * this.w.y) * h; this.a.addScaledVector(this.w, h); this.a.clampScalar(-.32, .32);
      this.q.setFromEuler(new THREE.Euler(-this.a.y, 0, this.a.x)); const an = this.anchor0.clone().applyQuaternion(this.q).add(M.lamp), P = this.pts;
      P.forEach((b, i) => { if (!i) return; const v = b.p.clone().sub(b.o).multiplyScalar(i === N - 1 ? .9985 : .993); b.o.copy(b.p); b.p.add(v); b.p.y -= 9.81 * h * h; }); P[0].p.copy(an); P[0].o.copy(an); if (this.drag) P[N - 1].p.lerp(this.drag, .25);
      for (let k2 = 0; k2 < 14; k2++) for (let i = 1; i < N; i++) { const a = P[i - 1].p, b = P[i].p, d = b.clone().sub(a), l = d.length() || 1e-6, e = (l - SEG) / l, wa = i === 1 ? 0 : i === N - 1 ? .85 : .5; a.addScaledVector(d, e * wa); b.addScaledVector(d, -e * (1 - wa)); } P[0].p.copy(an); }
    this.g.quaternion.copy(this.q); const L = this.st.lamp, c = this.pivotDown.clone().applyQuaternion(this.q); L.position.copy(M.lamp).add(c); L.position.y -= .012; L.target.position.copy(M.lamp).addScaledVector(c, 2);
    const m = new THREE.Matrix4(); let j = 0; for (let i = 0; i < N; i++) for (let k = 0; k < this.per; k++) { const a = this.pts[i].p, b = this.pts[Math.min(i + 1, N - 1)].p; m.setPosition(a.x + (b.x - a.x) * k / this.per, a.y + (b.y - a.y) * k / this.per, a.z + (b.z - a.z) * k / this.per); this.beads.setMatrixAt(j++, m); } this.beads.instanceMatrix.needsUpdate = true;
    const e = this.pts[N - 1].p, f = this.pts[N - 3].p; this.ball.position.copy(e); this.ball.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), f.clone().sub(e).normalize());
    if (this.drag) { const pull = this.pts[0].p.y - (N - 1) * SEG - this.drag.y; if (pull > .018 && this.armed) { this.armed = false; this.toggle(); } this.w.x += clamp((this.drag.x - e.x), -.1, .1) * dt * 22; this.w.y += clamp((this.drag.z - e.z), -.1, .1) * dt * 22; if (pull > .06) this.release(); }
  }
  grab(p) { this.drag = p; this.armed = true; }
  release() { this.drag = null; this.pts[N - 1].o.y -= .0035; }
}
