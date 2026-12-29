// Words thrown on the plaster by a projector. Timed lyrics light up line by line. Words that come without times just drift past with the song, with no line picked out.
import * as THREE from 'three';
import { clamp, damp } from './util.js';
const W = 1536, H = 768, F = '"Familjen Grotesk","Segoe UI","Hiragino Sans","Yu Gothic","Malgun Gothic","Noto Sans",sans-serif';
export class LyricWall {
  constructor(st) { this.st = st; this.c = document.createElement('canvas'); this.W = this.c.width = W; this.H = this.c.height = H; this.g = this.c.getContext('2d'); this.t = new THREE.CanvasTexture(this.c); this.t.colorSpace = THREE.NoColorSpace; this.t.flipY = true; this.t.anisotropy = 8; st.lyric.tex.value = this.t; this.lines = null; this.i = -2; this.y = 0; this.hot = []; this.on = 0; this.to = 0; this.box = 0; this.boxTo = 0; this.card = null; this.dirty = true; this.next = 0; }
  // a tall screen gets a tall piece of wall: as wide as the space beside the lamp, and up to the ceiling
  shape(tall) { if (!!tall === !!this.tall) return; this.tall = !!tall; this.W = this.c.width = tall ? 1152 : W; this.H = this.c.height = tall ? 1440 : H; this.t.dispose(); this.st.lyric.rect.value.set(...(tall ? [-.345, 1.0, 1.04, 1.30] : [-.24, .98, 1.36, .68])); if (this.lines) { const { src, plain, hot, i } = this; this.setLines(src, plain); this.hot = hot; this.i = i; const l = this.lines[Math.max(0, i)]; if (l) this.y = l.y; } this.dirty = true; this.next = 0; }
  show(card) { this.card = card; this.lines = null; this.plain = false; this.dirty = true; this.to = 1; this.boxTo = 1; }       // {big, small}
  setLines(L, plain = false) { const W = this.W; this.src = L; this.card = null; this.plain = plain; const g = this.g; g.font = `600 92px ${F}`; let y = 0; this.lines = L.map(([t, s]) => { const words = (s || '•••').split(/\s+/), wrap = max => { const rows = []; let row = ''; for (const w of words) { const q = row ? row + ' ' + w : w; if (row && g.measureText(q).width > max) { rows.push(row); row = w; } else row = q; } rows.push(row); return rows; }; let rows = wrap(W - 190); if (rows.length > 1) for (let lo = (W - 190) * .4, hi = W - 190, k = 0; k < 7; k++) { const m = (lo + hi) / 2, r = wrap(m); if (r.length === rows.length && r.every(x => g.measureText(x).width <= m)) { rows = r; hi = m; } else lo = m; } const o = { t, rows, y, h: rows.length * 98 + 34, gap: !s }; y += o.h; return o; }); this.hot = L.map(() => 0); this.i = -2; this.y = -120; this.vy = 0; this.dirty = true; this.to = 1; this.boxTo = 1; }
  off() { this.to = 0; this.boxTo = 0; }
  tick(dt, sec, dur) {
    this.on = damp(this.on, this.to, 3.2, dt); this.box = damp(this.box, this.boxTo, 2.2, dt); this.st.lyric.on.value = this.on; this.st.lyric.box.value = this.box; this.next -= dt;
    if (this.lines && this.plain && sec != null) { const e = this.lines.at(-1), y = clamp((sec / dur - .04) / .9) * e.y; if (Math.abs(y - this.y) > .4) { this.y = Math.abs(y - this.y) > 400 ? y : damp(this.y, y, 3, dt); this.dirty = true; } } else if (this.lines && sec != null) { let i = -1; for (let k = 0; k < this.lines.length && this.lines[k].t <= sec + .12; k++) i = k; if (i !== this.i) this.i = i; const L = this.lines[Math.max(0, i)], yt = L.y + (L.rows.length - 1) * 49; this.vy = (this.vy || 0) + ((yt - this.y) * 60 - this.vy * 14) * dt; if (Math.abs(yt - this.y) > .3 || Math.abs(this.vy) > 1) { this.y += this.vy * dt; this.dirty = true; }
      for (let k = Math.max(0, i - 4); k < Math.min(this.lines.length, i + 6); k++) { const h = k === i ? 1 : 0; if (Math.abs(this.hot[k] - h) > .004) { this.hot[k] = damp(this.hot[k], h, 7, dt); this.dirty = true; } } }
    if (this.dirty && this.next <= 0) { this.next = 1 / 40; this.dirty = false; this.draw(); }
  }
  draw() {
    const g = this.g, W = this.W, H = this.H; g.globalAlpha = 1; g.fillStyle = '#000'; g.fillRect(0, 0, W, H); g.fillStyle = '#fff'; g.textBaseline = 'middle'; g.textAlign = 'left';
    if (this.card) { let s = 150; do g.font = `700 ${s}px ${F}`; while (g.measureText(this.card.big).width > W - 190 && (s -= 4) > 58); g.fillText(this.card.big, 95, H / 2 - 20, W - 190); g.globalAlpha = .62; g.font = `500 50px ${F}`; if (this.card.small) g.fillText(this.card.small, 99, H / 2 + s * .5 + 38, W - 190); }
    else if (this.lines) { g.font = `600 92px ${F}`; this.lines.forEach((l, k) => { const y0 = H / 2 + l.y - this.y; if (y0 < -260 || y0 > H + 120) return; const d = Math.abs(y0 - H / 2) / (H / 2), h = this.hot[k]; g.globalAlpha = this.plain ? clamp(1.05 - d * d * .9, 0, .82) : clamp((k < this.i ? .20 : .30) * (1.12 - d) + h * .8, 0, 1); const a = g.globalAlpha; l.rows.forEach((r, j) => { const y = y0 + j * 98; g.globalAlpha = a * (this.tall ? clamp((H / 2 - 70 - Math.abs(y - H / 2)) / 150) : 1); g.fillText(r, 95, y); }); }); }
    this.t.needsUpdate = true;
  }
}
export function parseLRC(s) { const out = []; for (const l of s.split('\n')) { const tags = [...l.matchAll(/\[(\d+):(\d+(?:\.\d+)?)\]/g)]; const txt = l.replace(/\[[^\]]*\]/g, '').trim(); for (const m of tags) out.push([+m[1] * 60 + +m[2], txt]); } return out.sort((a, b) => a[0] - b[0]); }

// LRCLIB: free, community-made lyrics. One request at a time, found words are remembered on this computer. It is only told the song, artist, album and length.
const mem = new Map(), clean = s => s.replace(/\s*[-–]\s*((\d{4}|\d+th anniversary)\s*)?(digital(ly)?\s*)?(re-?master|mono|stereo|single|album|radio|deluxe|bonus|live|from |original|explicit|edit|feat).*$/i, '').replace(/\s*[([](feat|ft|with|from|bonus|explicit|album|deluxe|(\d{4} )?(digital )?re-?master).*?[)\]]/ig, '').trim(); let queue = [], busy = false;
const get = async u => { for (let k = 0; k < 3; k++) { let r; try { r = await fetch(u, { signal: AbortSignal.timeout(12000) }); } catch (e) { if (k === 2) throw e; await new Promise(f => setTimeout(f, 800)); continue; } if (r.status === 429 || r.status >= 500) { if (k === 2) throw Error('lyrics service said ' + r.status); await new Promise(f => setTimeout(f, (+r.headers.get('retry-after') || 1.5 * (k + 1)) * 1000)); continue; } return r.ok ? r.json() : null; } };
async function pump() { if (busy) return; busy = true; while (queue.length) { const j = queue.pop(); try { j.ok(await find(j.t)); } catch (e) { j.no(e); } } busy = false; } // newest first: the song that is playing never waits for ones you skipped
const plainOf = s => s.split('\n').map(x => x.trim()), norm = s => (s || '').toLowerCase().normalize('NFKD').replace(/[^\p{L}\p{N}]+/gu, '');
async function find(t) {
  const q = o => new URLSearchParams(o), sec = Math.round(t.ms / 1000), base = 'https://lrclib.net/api/'; let r = await get(`${base}get?${q({ artist_name: t.artist, track_name: t.title, album_name: t.album, duration: sec })}`), plain = r?.plainLyrics;
  if (r?.instrumental) return { instrumental: true }; if (r?.syncedLyrics) return { lines: parseLRC(r.syncedLyrics) };
  const want = norm(clean(t.title)); for (const s of [{ track_name: clean(t.title), artist_name: t.artist }, { q: `${t.artist} ${clean(t.title)}` }]) { const L = ((await get(`${base}search?${q(s)}`)) || []).filter(x => { const n = norm(clean(x.trackName || x.name || '')); return n && (n === want || n.startsWith(want) || want.startsWith(n)); }).sort((a, b) => Math.abs(a.duration - sec) - Math.abs(b.duration - sec)), hit = L.find(x => x.syncedLyrics && Math.abs(x.duration - sec) <= 4); if (hit) return { lines: parseLRC(hit.syncedLyrics) }; plain ||= L.find(x => x.plainLyrics)?.plainLyrics; }
  return plain ? { plain: plainOf(plain) } : { none: true };
}
export function lyricsFor(t) {
  if (t.file && t.own) { const k = 'own:' + t.file; if (!mem.has(k)) mem.set(k, t.own(t).then(x => { const L = parseLRC(x), p = plainOf(x).filter(Boolean); return L.length > 1 ? { lines: L } : p.length > 1 ? { plain: p } : null; }).catch(() => null).then(r => r || lyricsFor({ ...t, file: null }))); return mem.get(k); } if (!t.artist) return Promise.resolve({ none: true });
  const key = `words:${t.artist}|${t.title}|${Math.round(t.ms / 1000)}`; if (mem.has(key)) return mem.get(key);
  const p = (async () => { try { const s = localStorage.getItem(key); if (s) return JSON.parse(s); } catch {} const out = await new Promise((ok, no) => { queue.push({ t, ok, no }); pump(); }); if (!out.none) try { localStorage.setItem(key, JSON.stringify(out)); } catch {} return out; })();
  mem.set(key, p); p.then(r => r.none && setTimeout(() => mem.delete(key), 6e5)).catch(() => mem.delete(key)); return p;
}
