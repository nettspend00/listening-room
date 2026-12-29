// What you own, what is in the room right now (perhaps only being tried), your coins and your favourites. Kept between visits.
import { KIND, PAINT, START, COINS_A_MINUTE, item, fit, SPOT } from './gear.js';
const clone = o => JSON.parse(JSON.stringify(o));
export class Home {
  constructor(st) { this.st = st; this.mine = clone(START); this.trying = null; this.was = {}; this.part = 0; this.change = () => {}; this.moved = [null, null]; }
  async load(app) { this.app = app; let t = null; if (app) t = await fetch('app/save', { headers: { 'X-Room': '1' } }).then(r => (r.status === 200 ? r.json() : null)).catch(() => null); if (!t) try { t = JSON.parse(localStorage.getItem('room') || 'null'); } catch {}
    if (t) { const m = this.mine; for (const k in START) if (t[k] !== undefined && t[k] !== null) m[k] = t[k]; m.owned = [...new Set([...START.owned, ...(Array.isArray(t.owned) ? t.owned : [])])]; for (const k in KIND) if (!KIND[k].list.some(i => i.id === m[k]) || !this.has(k, m[k])) m[k] = START[k]; for (const k in PAINT) if (!/^#[0-9a-f]{6}$/i.test(m[k])) m[k] = START[k]; m.coins = Math.max(0, +m.coins || 0); if (!m.mods || typeof m.mods !== 'object') m.mods = {}; if (!Array.isArray(m.favs)) m.favs = [null, null, null]; m.favs = [0, 1, 2].map(i => m.favs[i] || null); for (const k of ['low', 'tall']) if (!Array.isArray(m[k]) || m[k].length !== 2 || m[k].some(p => !isFinite(p?.x) || !isFinite(p?.z))) m[k] = clone(START[k]); if (!Array.isArray(m.eq) || m.eq.length !== 3) m.eq = [0, 0, 0]; } }
  save() { clearTimeout(this.st_); this.st_ = setTimeout(() => this.write(), 500); }
  write() { clearTimeout(this.st_); const t = JSON.stringify(this.mine); try { localStorage.setItem('room', t); } catch {} if (this.app) fetch('app/save', { method: 'POST', headers: { 'X-Room': '1' }, body: t, keepalive: true }).catch(() => {}); }
  has(k, id) { return this.mine.owned.includes(`${k}:${id}`); }
  get now() { return this.trying ? { ...this.mine, [this.trying.kind]: this.trying.id } : this.mine; }
  choose(k, id) { if (KIND[k] && !this.has(k, id)) this.trying = { kind: k, id }; else { if (this.trying?.kind === k) this.trying = null; this.mine[k] = id; this.save(); } this.apply(); this.change(); }
  undo() { if (!this.trying) return; this.trying = null; this.apply(); this.change(); }
  buy() { const t = this.trying; if (!t) return false; const i = item(t.kind, t.id); const free = this.mine.mods?.rich; if (!free && this.mine.coins < i.price) return false; if (!free) this.mine.coins -= i.price; this.mine.owned.push(`${t.kind}:${t.id}`); this.mine[t.kind] = t.id; this.trying = null; this.write(); this.apply(); this.change(); return true; }
  listen(dt) { this.mine.heard += dt; this.part += dt * COINS_A_MINUTE / 60; if (this.part < 1 - 1e-6) return 0; const n = Math.floor(this.part + 1e-6); this.part -= n; this.mine.coins += n; this.save(); this.change(); return n; }

  get speaker() { return item('spk', this.now.spk); }
  get spots() { return this.mine[this.speaker.tall ? 'tall' : 'low']; }
  start(i) { return START[this.speaker.tall ? 'tall' : 'low'][i]; }
  yaw(q) { return Math.atan2(SPOT.x - q.x, SPOT.z - q.z) * this.mine.toe; }
  place(i, x, z) { const p = fit(this.speaker, x, z, this.now, this.spots[1 - i]); Object.assign(this.spots[i], { x: +p.x.toFixed(3), z: +p.z.toFixed(3) }); this.stand(); this.save(); return p; }
  stand() { this.spots.forEach((q, i) => this.st.spk[i].move(q.x, q.z, this.yaw(q), !!this.speaker.tall)); }
  async apply() { // only what is different
    const n = this.now, w = this.was, st = this.st, d = k => w[k] !== n[k]; const todo = []; if (d('spk')) todo.push(st.setSpeakers(n.spk)); if (d('deck')) { todo.push(st.setDeck(n.deck)); this.onDeck?.(n.deck); } if (d('seat')) todo.push(st.setSeat(n.seat)); if (d('rug')) st.setRug(n.rug); if (d('panels')) st.setPanels(n.panels === 'on'); if (d('finish') || d('paint')) todo.push(st.setWall(n.finish, n.paint)); if (d('floor')) st.setFloor(n.floor); for (const [k, f] of [['curtain', 'setCurtain'], ['fabric', 'setFabric'], ['shade', 'setShade']]) if (d(k)) st[f](n[k]); st.glow = n.glow;
    const re = d('spk') || d('seat') || d('rug'); this.was = { ...n }; if (re) { this.spots.forEach((q, i) => Object.assign(q, fit(this.speaker, q.x, q.z, n, this.spots[1 - i]))); this.stand(); } await Promise.all(todo); if (re) this.stand(); }
}
