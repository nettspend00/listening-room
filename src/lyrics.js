// Words thrown on the plaster by a projector. Only truly timed lyrics are shown in time; nothing is guessed.
import * as THREE from 'three';
import { clamp, damp } from './util.js';
const W = 1536, H = 768, F = '"Familjen Grotesk","Segoe UI","Hiragino Sans","Yu Gothic","Malgun Gothic","Noto Sans",sans-serif';
export class LyricWall {
  constructor(st) { this.st = st; this.c = document.createElement('canvas'); this.c.width = W; this.c.height = H; this.g = this.c.getContext('2d'); this.t = new THREE.CanvasTexture(this.c); this.t.colorSpace = THREE.NoColorSpace; this.t.flipY = true; this.t.anisotropy = 8; st.lyric.tex.value = this.t; this.lines = null; this.i = -2; this.y = 0; this.hot = []; this.on = 0; this.to = 0; this.box = 0; this.boxTo = 0; this.card = null; this.dirty = true; this.next = 0; }
  show(card) { this.card = card; this.lines = null; this.dirty = true; this.to = 1; this.boxTo = 1; }       // {big, small}
  setLines(L) { this.card = null; const g = this.g; g.font = `600 92px ${F}`; let y = 0; this.lines = L.map(([t, s]) => { const rows = []; let row = ''; for (const w of (s || '•••').split(/\s+/)) { const q = row ? row + ' ' + w : w; if (row && g.measureText(q).width > W - 190) { rows.push(row); row = w; } else row = q; } rows.push(row); const o = { t, rows, y, h: rows.length * 98 + 34, gap: !s }; y += o.h; return o; }); this.hot = L.map(() => 0); this.i = -2; this.y = -120; this.vy = 0; this.dirty = true; this.to = 1; this.boxTo = 1; }
  off() { this.to = 0; this.boxTo = 0; }
  tick(dt, sec) {
    this.on = damp(this.on, this.to, 3.2, dt); this.box = damp(this.box, this.boxTo, 2.2, dt); this.st.lyric.on.value = this.on; this.st.lyric.box.value = this.box; this.next -= dt;
    if (this.lines && sec != null) { let i = -1; for (let k = 0; k < this.lines.length && this.lines[k].t <= sec + .12; k++) i = k; if (i !== this.i) this.i = i; const L = this.lines[Math.max(0, i)], yt = L.y + (L.rows.length - 1) * 49; this.vy = (this.vy || 0) + ((yt - this.y) * 60 - this.vy * 14) * dt; if (Math.abs(yt - this.y) > .3 || Math.abs(this.vy) > 1) { this.y += this.vy * dt; this.dirty = true; }
      for (let k = Math.max(0, i - 4); k < Math.min(this.lines.length, i + 6); k++) { const h = k === i ? 1 : 0; if (Math.abs(this.hot[k] - h) > .004) { this.hot[k] = damp(this.hot[k], h, 7, dt); this.dirty = true; } } }
    if (this.dirty && this.next <= 0) { this.next = 1 / 40; this.dirty = false; this.draw(); }
  }
  draw() {
    const g = this.g; g.globalAlpha = 1; g.fillStyle = '#000'; g.fillRect(0, 0, W, H); g.fillStyle = '#fff'; g.textBaseline = 'middle'; g.textAlign = 'left';
    if (this.card) { let s = 150; do g.font = `700 ${s}px ${F}`; while (g.measureText(this.card.big).width > W - 190 && (s -= 4) > 58); g.fillText(this.card.big, 95, H / 2 - 20, W - 190); g.globalAlpha = .62; g.font = `500 50px ${F}`; if (this.card.small) g.fillText(this.card.small, 99, H / 2 + s * .5 + 38, W - 190); }
    else if (this.lines) { g.font = `600 92px ${F}`; this.lines.forEach((l, k) => { const y0 = H / 2 + l.y - this.y; if (y0 < -260 || y0 > H + 120) return; const d = Math.abs(y0 - H / 2) / (H / 2), h = this.hot[k]; g.globalAlpha = clamp((k < this.i ? .20 : .30) * (1.12 - d) + h * .8, 0, 1); l.rows.forEach((r, j) => g.fillText(r, 95, y0 + j * 98)); }); }
    this.t.needsUpdate = true;
  }
}
export function parseLRC(s) { const out = []; for (const l of s.split('\n')) { const tags = [...l.matchAll(/\[(\d+):(\d+(?:\.\d+)?)\]/g)]; const txt = l.replace(/\[[^\]]*\]/g, '').trim(); for (const m of tags) out.push([+m[1] * 60 + +m[2], txt]); } return out.sort((a, b) => a[0] - b[0]); }

// LRCLIB: free, community-made lyrics. One request at a time, remembered on this computer. It is only told the song, artist, album and length.
let line = Promise.resolve(); const mem = new Map(); const clean = s => s.replace(/\s*[-–]\s*(\d{4}\s*)?(re-?master|mono|stereo|single|album|radio|deluxe|bonus|live|from ).*$/i, '').replace(/\s*[([](feat|ft|with|(\d{4} )?re-?master).*?[)\]]/ig, '').trim();
const get = async u => { for (let k = 0; k < 3; k++) { const r = await fetch(u); if (r.status === 429 || r.status >= 500) { await new Promise(f => setTimeout(f, (+r.headers.get('retry-after') || 2 * (k + 1)) * 1000)); continue; } return r.ok ? r.json() : null; } return null; };
export function lyricsFor(t) {
  const key = `lrc:${t.artist}|${t.title}|${Math.round(t.ms / 1000)}`; if (mem.has(key)) return mem.get(key);
  const p = (async () => { try { const s = localStorage.getItem(key); if (s) return JSON.parse(s); } catch {} const job = line.then(async () => { const q = o => new URLSearchParams(o), sec = Math.round(t.ms / 1000), base = 'https://lrclib.net/api/'; let r = await get(`${base}get?${q({ artist_name: t.artist, track_name: t.title, album_name: t.album, duration: sec })}`); if (!r?.syncedLyrics && !r?.instrumental) { const L = await get(`${base}search?${q({ track_name: clean(t.title), artist_name: t.artist })}`); r = L?.find(x => x.syncedLyrics && Math.abs(x.duration - sec) <= 3) || r; } return r?.instrumental ? { instrumental: true } : r?.syncedLyrics ? { lines: parseLRC(r.syncedLyrics) } : { none: true }; }); line = job.catch(() => {}); const out = await job; try { localStorage.setItem(key, JSON.stringify(out)); } catch {} return out; })();
  mem.set(key, p); p.catch(() => mem.delete(key)); return p;
}
