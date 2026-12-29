// The favourites shelf on the right wall: three sleeves leaning in a walnut ledge, each under its own little light.
import * as THREE from 'three';
import { Sleeve } from './crate.js';
const FOOT = new THREE.Vector3(2.533, 1.2215, 0), AT = [1.335, 1.75, 2.165], LEAN = .205, Q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-LEAN, -Math.PI / 2, 0, 'YXZ'));
export class Shelf {
  constructor(st) { this.st = st; this.spots = [null, null, null]; this.albums = [null, null, null]; }
  foot(k) { return FOOT.clone().setZ(AT[k]); } get turn() { return Q.clone(); }
  middle(k) { return new THREE.Vector3(0, .1575, 0).applyQuaternion(Q).add(this.foot(k)); }
  of(al) { return al ? this.albums.findIndex(a => a && a.id === al.id) : -1; }
  has(s) { return this.spots.includes(s); }
  rest(s, k) { s.shelf = k; this.spots[k] = s; s.g.rotation.set(-LEAN, -Math.PI / 2, 0, 'YXZ'); s.g.position.copy(this.foot(k)); this.st.scene.add(s.g); }
  leave(s) { const k = this.spots.indexOf(s); if (k >= 0) this.spots[k] = null; }
  fill(albums, out = () => false) { albums.forEach((al, k) => { const s = this.spots[k]; if (al && !s && out(al)) return void (this.albums[k] = al); // it is off the shelf right now, and finds its own way back
    this.albums[k] = al; if (!al) { if (s) { s.g.removeFromParent(); this.spots[k] = null; } return; } if (s) return void s.set(al); this.rest(new Sleeve(this.st).set(al), k); }); }
}
