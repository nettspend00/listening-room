// The turntable: motor torque, slip between record and mat, a drop with an air cushion, and a tonearm that follows the groove.
import * as THREE from 'three';
import { M, V, clamp, lerp, damp, ease, tween, wait } from './util.js';
export const RPM = 33.333 / 60 * Math.PI * 2; const TOP = .0018;
const armYaw = r => { const c = (M.armL ** 2 + M.armD ** 2 - r * r) / (2 * M.armL * M.armD); return Math.atan2(M.spindle.x - M.pivot.x, M.spindle.z - M.pivot.z) + Math.acos(clamp(c, -1, 1)) + M.armOff; };
const yawToR = y => { const a = y - M.armOff - Math.atan2(M.spindle.x - M.pivot.x, M.spindle.z - M.pivot.z); return Math.sqrt(Math.max(0, M.armL ** 2 + M.armD ** 2 - 2 * M.armL * M.armD * Math.cos(a))); };
const Y = new THREE.Vector3(0, 1, 0);
export class Deck {
  constructor(st, fx) {
    this.st = st; this.fx = fx; this.scene = st.scene; this.disc = null;
    this.w = 0; this.motor = false; this.wr = 0; this.ang = 0; this.angR = 0; this.y = 0; this.vy = 0; this.tilt = 0; this.tv = 0; this.phase = 0; this.on = false; this.free = false; this.hand = null; this.yaw = 0; this.yawV = 0; this.yawTo = 0; this.lift = 0; this.liftTo = 0; this.needle = 'rest'; this.vu = [0, 0]; this.vuV = [0, 0]; this.coneX = 0; this.p = 0; this.knobA = 0; this.knobTo = 0;
    const N = st.N, all = [['platter', 'tonearm', 'knob'], ...[2, 3, 4].map(k => ['platter' + k, 'tonearm' + k, 'knob' + k])].map(a => a.map(n => N[n])); for (const [, a] of all) a.rotation.order = 'YXZ'; this.model = k => { [this.platter, this.arm, this.knob] = all[k - 1]; }; this.model(1); this.arm3 = new THREE.Group(); st.scene.add(this.arm3); // arm3 always moves with whichever arm is on, so the hand can find it
  }
  put(disc) { this.disc = disc; disc.mode = 'deck'; this.on = false; this.free = false; this.angR = 0; this.wr = 0; } take() { const d = this.disc; this.disc = null; this.on = this.free = false; if (d) d.mode = 'fly'; return d; }
  get rec() { return this.disc?.g; } has(track) { return !!this.disc && track >= this.disc.from && track < this.disc.last; }
  progress(track, ms) { const D = this.disc; let c = 0; for (let i = D.from; i < Math.min(track, D.last); i++) c += D.album.tracks[i].ms; return clamp((c + ms) / D.total); }
  at(p) { const T = this.disc.tracks; let c = p * this.disc.total; for (let i = 0; i < T.length; i++) { if (c < T[i].ms || i === T.length - 1) return { track: this.disc.from + i, ms: Math.min(c, T[i].ms - 500) }; c -= T[i].ms; } }
  start() { this.motor = true; this.knobTo = -.9; } stop() { this.motor = false; this.knobTo = 0; }
  drop() { this.free = true; this.y = this.rec.position.y - M.spindle.y; this.vy = 0; this.tilt = .05; this.tv = 0; this.phase = Math.random() * 6; return new Promise(ok => { this.landed = ok; }); }
  async needleDown(p) { this.needle = 'move'; this.p = p; this.liftTo = 1; await wait(.28); const a = this.yaw, b = armYaw(lerp(M.R0, M.R1, p)); this.fx?.servo(); await tween(.5 + Math.abs(b - a) * 1.5, k => { this.yaw = lerp(a, b, k); }); await wait(.12); this.liftTo = 0; await wait(.55); this.needle = 'down'; this.fx?.touch(); }
  async needleUp(home = true) { if (this.needle === 'rest') return; this.needle = 'move'; this.fx?.lift(); this.liftTo = 1; await wait(.35); if (home) { const a = this.yaw; await tween(.45 + Math.abs(a) * 1.1, k => { this.yaw = lerp(a, 0, k); }); this.liftTo = 0; await wait(.3); this.needle = 'rest'; } else this.needle = 'up'; }
  dragArm(yaw) { this.needle = 'drag'; this.liftTo = 1; this.yaw = clamp(yaw, armYaw(M.R1 - .004), .06); } armRadius() { return yawToR(this.yaw); } radiusToP(r) { return clamp((M.R0 - r) / (M.R0 - M.R1)); }
  tick(dt, level) {
    const T = this.motor ? RPM : 0; this.w += clamp((T - this.w) * (this.motor ? 3.4 : 1.1), -3.2, 6) * dt; if (!this.motor && this.w < .01) this.w = 0;
    if (this.hand) { this.wr = damp(this.wr, clamp(this.hand.w, -14, 14), 40, dt); this.w = damp(this.w, this.wr * .3 + this.w * .7, 2, dt); this.hand.w = damp(this.hand.w, 0, 14, dt); } else if (this.on) this.wr += clamp((this.w - this.wr) * 9, -7.5, 7.5) * dt; // mat friction: it slips, then catches
    this.ang -= this.w * dt; this.angR -= this.wr * dt; this.platter.rotation.y = this.ang;
    if (this.free && this.disc) { let t = Math.min(dt, .05); while (t > 0) { const h = Math.min(t, 1 / 480); t -= h; this.vy += (-9.81 - this.vy * (.05 / (Math.max(this.y, 0) + .0016))) * h; this.y += this.vy * h; if (this.y <= 0) { this.y = 0; if (this.vy < -.10) { this.fx?.thud(Math.abs(this.vy)); this.vy *= -.22; } else this.vy = 0; this.on = true; if (this.landed) { this.landed(); this.landed = null; } } this.tv += (-this.tilt * (this.y > .002 ? 20 : 900) - this.tv * (this.y > .002 ? 1 : 16)) * h; this.tilt += this.tv * h; } this.phase += dt * 7;
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(Math.cos(this.phase), 0, Math.sin(this.phase)), Math.max(0, Math.abs(this.tilt))), warp = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(Math.cos(this.angR), 0, -Math.sin(this.angR)), .0016); this.rec.quaternion.copy(q).multiply(warp).multiply(new THREE.Quaternion().setFromAxisAngle(Y, this.angR)); this.rec.position.set(M.spindle.x, M.spindle.y + this.y + Math.abs(this.tilt) * .06, M.spindle.z); }
    if (this.needle === 'down') this.yaw = damp(this.yaw, armYaw(lerp(M.R0, M.R1, this.p)), 9, dt); this.lift = damp(this.lift, this.liftTo, this.liftTo ? 11 : 6.5, dt);
    const surf = this.on && this.yaw < armYaw(.150) ? TOP / M.armL : 0, bob = this.needle === 'down' ? Math.sin(this.angR * 1 + 1) * .0011 + Math.sin(this.angR * 3.1) * .0004 : 0; this.arm.rotation.y = this.yaw + (this.needle === 'down' ? Math.sin(this.angR) * .0007 : 0); this.arm.rotation.x = -(surf + this.lift * .085 + bob); this.knobA = damp(this.knobA, this.knobTo, 12, dt); this.knob.rotation.y = this.knobA;
    const [b, m] = level; this.coneX = damp(this.coneX, b, 60, dt); for (const s of this.st.spk) for (const { c, p, d } of s.cones) c.position.copy(p).addScaledVector(d, this.coneX * .0032); this.arm3.position.copy(this.arm.position); this.arm3.rotation.copy(this.arm.rotation); this.arm3.updateMatrixWorld(true);
    [b, m].forEach((v, i) => { this.vuV[i] += ((v - this.vu[i]) * 150 - this.vuV[i] * 17) * dt; this.vu[i] = clamp(this.vu[i] + this.vuV[i] * dt, 0, 1.1); this.st.N[`needle${i}`].rotation.z = .78 - this.vu[i] * 1.5; });
  }
}
