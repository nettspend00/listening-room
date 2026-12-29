// Coloured vinyl. The cover decides the colours, the album itself decides the pattern, and long albums come as two records or more.
import * as THREE from 'three';
import { M, clamp, lerp, damp, Spring3 } from './util.js';
import { coverTexture } from './crate.js';

// ---------- colour, in OKLab so that "close" means close to the eye
const toLin = c => (c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4), toS = c => (c <= .0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - .055);
const lab = (r, g, b) => { const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b), s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b); return [.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s]; };
const rgb = ([L, a, b]) => { const l = (L + .3963377774 * a + .2158037573 * b) ** 3, m = (L - .1055613458 * a - .0638541728 * b) ** 3, s = (L - .0894841775 * a - 1.291485548 * b) ** 3; return [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s].map(v => clamp(v)); };
const hexLab = h => lab(...[1, 3, 5].map(i => toLin(parseInt(h.slice(i, i + 2), 16) / 255))), css = c => '#' + rgb(c).map(v => Math.round(toS(v) * 255).toString(16).padStart(2, '0')).join('');
const chroma = c => Math.hypot(c[1], c[2]), far = (a, b) => Math.hypot(a[0] - b[0], (a[1] - b[1]) * 1.6, (a[2] - b[2]) * 1.6);
const pigment = c => { const C = chroma(c); if (C < .035) return c[0] < .36 ? [.17, 0, .002] : [clamp(c[0], .52, .9), c[1], c[2] + .006]; const k = clamp(C * 1.3 + .015, .07, .19) / C; return [clamp(c[0], .36, .8), c[1] * k, c[2] * k]; }; // what a pressing plant could mix
const INK = [.17, 0, .002], BONE = [.89, .003, .025];
const hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; }, dice = n => () => ((n = Math.imul(n ^ (n >>> 15), 2246822519) + 0x9e3779b9 | 0), ((n ^ (n >>> 13)) >>> 0) / 4294967296);

export function coloursOf(img) { // the few colours a cover is really made of, strongest first
  const n = 44, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0, n, n); const d = g.getImageData(0, 0, n, n).data, P = []; for (let i = 0; i < d.length; i += 4) P.push(lab(toLin(d[i] / 255), toLin(d[i + 1] / 255), toLin(d[i + 2] / 255)));
  const K = [P[Math.floor(P.length / 2)]]; while (K.length < 7) { let best = null, bd = -1; for (const p of P) { const q = Math.min(...K.map(k => far(k, p))); if (q > bd) { bd = q; best = p; } } K.push(best); }
  let own = []; for (let it = 0; it < 7; it++) { own = K.map(() => [0, 0, 0, 0]); for (const p of P) { let b = 0, bd = 9; K.forEach((k, i) => { const q = far(k, p); if (q < bd) { bd = q; b = i; } }); const o = own[b]; o[0] += p[0]; o[1] += p[1]; o[2] += p[2]; o[3]++; } own.forEach((o, i) => { if (o[3]) K[i] = [o[0] / o[3], o[1] / o[3], o[2] / o[3]]; }); }
  return K.map((k, i) => ({ c: k, share: own[i][3] / P.length })).filter(k => k.share > .012).sort((a, b) => weight(b) - weight(a));
}
const weight = k => k.share ** .5 * (.22 + Math.min(chroma(k.c), .15) / .15);

export const KINDS = ['solid', 'clear', 'marble', 'splatter', 'colour-in-colour', 'half and half', 'smoke', 'twister', 'galaxy'];
export function lookFrom(id, found) { // same album, same vinyl, every time
  const r = dice(hash(id)); let a = pigment(found[0]?.c || INK), rest = found.slice(1).map(k => pigment(k.c)), b = rest.find(c => far(c, a) > .2), c = rest.find(x => far(x, a) > .16 && b && far(x, b) > .16); const dark = found.reduce((s, k) => s + k.c[0] * k.share, 0) < .4, plain = chroma(a) < .035;
  if (plain && b && chroma(b) >= .035) [a, b] = [b, a]; b ||= a[0] > .5 ? INK : BONE; c ||= far(BONE, a) > .25 && far(BONE, b) > .25 ? BONE : INK; const grey = chroma(a) < .035;
  const bag = grey ? { marble: 3, splatter: 3, smoke: 3, galaxy: dark ? 2 : 0, solid: a[0] > .5 ? 1 : 0, 'colour-in-colour': 1 } : { marble: 3, splatter: 3, 'colour-in-colour': 2, 'half and half': 1.5, smoke: 2.4, twister: 1.8, clear: 1.8, solid: .5, galaxy: dark ? 3 : 0 };
  let t = r() * Object.values(bag).reduce((x, y) => x + y), kind = 'marble'; for (const [k, w] of Object.entries(bag)) if ((t -= w) <= 0) { kind = k; break; }
  if (grey && kind === 'smoke' && a[0] < .4) [a, b] = [[.72, 0, .004], INK]; const ok = x => Math.min(far(x, a), kind === 'solid' || kind === 'clear' ? 9 : far(x, b)), paper = [...rest, BONE, INK].map((x, i) => [x, Math.min(ok(x), .34) + (chroma(x) > .05 ? .05 : 0) - i * .004]).sort((x, y) => y[1] - x[1])[0][0]; return { kind, a, b, c, seed: r() * 40 + 1, paper, print: paper[0] > .56 ? [.2, .01, .02] : [.93, .004, .03] };
}
const NAMES = Object.entries({ black: '#0c0b0b', white: '#f1ece0', grey: '#8b8a87', cream: '#ecd9ae', sand: '#cbb083', brown: '#6d4527', rust: '#a94a1f', orange: '#e87722', amber: '#eba12c', yellow: '#f2d23c', olive: '#7a7a2e', lime: '#a5cf3d', green: '#2f8f46', forest: '#1f5638', mint: '#8fd8b4', teal: '#1e8583', turquoise: '#3cc3c6', 'sky blue': '#7fb9e6', blue: '#2762c4', navy: '#1b2f63', violet: '#6a48b8', lilac: '#b9a0e0', plum: '#6b2a5b', magenta: '#cc2f88', pink: '#f19bb8', coral: '#ef7259', red: '#cb2026', oxblood: '#651a1d' }).map(([n, h]) => [n, hexLab(h)]);
const nameOf = c => NAMES.reduce((q, x) => { const d = far(x[1], c); return d < q[1] ? [x[0], d] : q; }, ['', 9])[0];
export function describe(k) { const [a, b, c] = [k.a, k.b, k.c].map(nameOf), and = a === b ? a : `${a} and ${b}`; return { solid: `${a} vinyl`, clear: `clear ${a} vinyl`, marble: `${and} marble`, splatter: `${a} with ${b === a ? c : b} splatter`, 'colour-in-colour': `${b} inside ${a}`, 'half and half': `half ${a}, half ${b}`, smoke: `${a} smoke`, twister: `${and} twister`, galaxy: `${a} galaxy` }[k.kind].replace(/^./, x => x.toUpperCase()); }
export async function lookOf(al) { if (al.look) return al.look; let found = []; try { found = coloursOf((await coverTexture(al.cover)).image); } catch { if (al.ink) found = al.ink.map((h, i) => ({ c: hexLab(h), share: .6 - i * .3 })); } return (al.look = lookFrom(al.id || al.title, found)); }

// ---------- how many records an album needs
export function sidesOf(al) { // splits between songs, as evenly as the songs allow
  const T = al.tracks || [], n = T.length, min = T.reduce((s, t) => s + t.ms, 0) / 60000, want = Math.min(n || 1, n >= 70 || min > 235 ? 4 : n >= 45 || min > 155 ? 3 : n >= 20 || min > 65 ? 2 : 1), out = []; let from = 0, left = min * 60000;
  for (let k = want; k > 0; k--) { let to = from, ms = 0; const goal = left / k; while (to < n - (k - 1) && (k === 1 || ms + T[to].ms / 2 < goal || to === from)) ms += T[to++].ms; left -= ms; out.push({ from, to }); from = to; } return out; }

// ---------- painting it
const PAINT = `precision highp float;varying vec2 u;uniform vec3 A,B,C;uniform float K,s;
float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031+s*.0137);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(h1(i),h1(i+vec2(1.,0.)),f.x),mix(h1(i+vec2(0.,1.)),h1(i+vec2(1.,1.)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;p+=60.;for(int i=0;i<6;i++){v+=a*n2(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return v/.984;}
vec2 turn(vec2 p,float k){float t=k*(1.05-length(p)),c=cos(t),d=sin(t);return mat2(c,d,-d,c)*p;}
float drops(vec2 p,float na,float nr,float big,float keep){float r=length(p),a=atan(p.y,p.x)/6.28318+.5,m=0.,ed=(fbm(p*16.)-.5)*.9;vec2 g=vec2(a*na,r*nr),c=floor(g);for(int i=-1;i<2;i++)for(int j=-2;j<3;j++){vec2 k=c+vec2(float(i),float(j)),o=vec2(mod(k.x,na),k.y);float z=h1(o*2.3+11.+na);if(z>keep)continue;vec2 h=vec2(h1(o+na),h1(o*1.7+3.1+nr)),d=g-(k+h);d.x*=6.28318*r/na*nr;float w=z/keep,rad=big*mix(.12,.62,w*w*w);d.y*=mix(1.,.22,h.x*w);m=max(m,smoothstep(1.06,.86,length(d)/rad+ed*.6));}return m;}
void main(){vec2 p=(u-.5)*2.;float r=length(p),a=atan(p.y,p.x);vec3 col=A;float cl=0.;vec2 q=turn(p,1.7)*1.9+s;vec2 w=vec2(fbm(q+1.7),fbm(q+9.2)),w2=vec2(fbm(q+3.*w+vec2(8.3,2.8)),fbm(q+3.*w+4.1));
if(K<.5){col=A*(.9+.2*fbm(q+2.*w));}
else if(K<1.5){col=A*(.85+.3*fbm(q+2.*w));cl=.85;}
else if(K<2.5){float f=fbm(q+3.3*w2);col=mix(A,B,smoothstep(.43,.57,f));col=mix(col,C,smoothstep(.03,0.,abs(f-.43))*.55);col*=.86+.28*w.x;}
else if(K<3.5){col=A*(.92+.16*w.x);float d1=drops(p,30.,6.,.92,.42),d2=drops(p,84.,16.,.9,.5),d3=drops(p,170.,34.,.9,.42);col=mix(col,C,d3*.9);col=mix(col,B,max(d1,d2));}
else if(K<4.5){vec2 e=vec2(cos(a),sin(a));float ed=.64+.26*(fbm(e*1.7+s)-.5)+.12*(fbm(e*7.+s)-.5)+.07*(n2(e*30.+s)-.5),t=smoothstep(ed+.035,ed-.045,r);col=mix(A*(.92+.16*w.x),B*(.88+.24*w.y),t);}
else if(K<5.5){float d=dot(p,vec2(cos(s),sin(s)))+(fbm(q*1.1+2.4*w)-.5)*.62;col=mix(A,B,smoothstep(-.05,.05,d))*(.9+.2*w.x);}
else if(K<6.5){float f=fbm(q+3.1*w2),g=pow(1.-abs(2.*f-1.),6.),h=smoothstep(.5,.78,fbm(q*1.4+2.6*w));float t=clamp(g*.75+h*.55,0.,1.);col=mix(A*.92,B,t);cl=.62*(1.-t);}
else if(K<7.5){float n=3.+floor(mod(s*7.,4.)),dir=fract(s*3.)>.5?1.:-1.;float t=.5+.5*sin(n*(a+dir*1.7*log(r+.22))+(fbm(p*2.4+s)-.5)*4.2);t+=(fbm(vec2(r*5.,0.)+vec2(cos(a),sin(a))*9.)-.5)*.75;col=mix(A,B,smoothstep(.40,.60,t));col=mix(col,C,smoothstep(.05,0.,abs(t-.40))*.35);col*=.9+.2*w.x;}
else{float f=fbm(q+3.2*w2),g=fbm(q*1.7+2.*w+5.);col=mix(vec3(.0055,.0055,.0075),A*.9,smoothstep(.44,.74,f));col=mix(col,B,smoothstep(.60,.80,g)*smoothstep(.40,.60,f)*.8);float d=max(drops(p,210.,44.,.55,.30),drops(p,120.,24.,.42,.14));col=mix(col,vec3(.78,.74,.68),d*.85);cl=.25*(1.-smoothstep(.4,.6,f));}
gl_FragColor=vec4(sqrt(clamp(col,0.,1.)),cl);}`;
let kit = null; const Y = new THREE.Vector3(0, 1, 0), UPR = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
function prepare(st) { // the Blender record, readied once and then copied
  const src = st.N.record; st.scene.attach(src); src.removeFromParent(); src.traverse(o => { if (!o.isMesh) return; const g = o.geometry, p = g.attributes.position; if (o.material.name === 'vinyl') { const t = new Float32Array(p.count * 4), v = new THREE.Vector3(), n = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.set(p.getX(i), 0, p.getZ(i)).normalize(); n.fromBufferAttribute(g.attributes.normal, i); v.addScaledVector(n, -v.dot(n)); if (v.lengthSq() < .05) v.set(0, 1, 0); v.normalize(); t.set([v.x, v.y, v.z, 1], i * 4); } g.setAttribute('tangent', new THREE.BufferAttribute(t, 4)); } else { const u = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) u.set([.5 + p.getX(i) / .102, .5 + p.getZ(i) / .102], i * 2); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); } });
  const mat = new THREE.ShaderMaterial({ uniforms: { A: { value: new THREE.Vector3() }, B: { value: new THREE.Vector3() }, C: { value: new THREE.Vector3() }, K: { value: 0 }, s: { value: 0 } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: PAINT, depthTest: false, depthWrite: false, blending: THREE.NoBlending }), scene = new THREE.Scene(), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat); q.frustumCulled = false; scene.add(q);
  kit = { src, mat, scene, cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), hit: new THREE.CylinderGeometry(.151, .151, .002, 44), hidden: new THREE.MeshBasicMaterial({ visible: false }) };
}
const up = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const clear = p => .80 + .235 * Math.max(up(.03, .17, p.x) * up(.78, .66, p.z), up(-.10, -.20, p.x) * up(.34, .24, p.z)); // how high a carried record must be to pass over the crate and the sleeve on the wall
export class Disc {
  constructor(st) {
    if (!kit) prepare(st); this.st = st; this.g = kit.src.clone(true); this.mode = 'off'; this.out = this.to = this.vo = 0; this.groove = new THREE.DataTexture(new Uint8Array(1024 * 4), 1024, 1); this.groove.minFilter = this.groove.magFilter = THREE.LinearFilter;
    this.paint = new THREE.WebGLRenderTarget(1024, 1024, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.paint.texture.anisotropy = 8; this.canvas = document.createElement('canvas'); this.canvas.width = this.canvas.height = 512; this.labT = new THREE.CanvasTexture(this.canvas); this.labT.colorSpace = THREE.SRGBColorSpace; this.labT.flipY = false; this.labT.anisotropy = 8;
    this.g.traverse(o => { if (!o.isMesh) return; const v = o.material.name === 'vinyl', m = (o.material = st.mat(v ? 'vinyl' : 'label').clone()); if (!v) { m.map = this.labT; return; } m.envMapIntensity = 1.05; m.specularIntensity = .5; m.color.setRGB(1, 1, 1); m.transparent = true; m.side = THREE.FrontSide;
      m.onBeforeCompile = s => { s.uniforms.tG = { value: this.groove }; s.uniforms.tP = { value: this.paint.texture }; s.vertexShader = 'varying vec3 vLp;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvLp=position;'); s.fragmentShader = 'varying vec3 vLp;uniform sampler2D tG,tP;\n' + s.fragmentShader.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nfloat rr=length(vLp.xz);vec4 gv=texture2D(tG,vec2((rr-.05)/.1,.5)),pt=texture2D(tP,vLp.xz*3.29+.5);roughnessFactor=mix(mix(.12,.30,gv.r),.62,smoothstep(.1474,.1490,rr));diffuseColor.rgb=pt.rgb*pt.rgb*(.54+.24*gv.b)*(1.-.22*gv.g)+gv.g*vec3(.016);diffuseColor.a=1.-.46*pt.a;'); }; m.customProgramCacheKey = () => 'vinyl'; });
    this.hit = new THREE.Mesh(kit.hit, kit.hidden); this.hit.userData = { hit: 'loose', disc: this, tip: () => this.tip?.() || '' }; this.g.add(this.hit);
  }
  press(al, look, k, sides) { // cut the grooves: real song lengths become the visible gaps between songs
    this.album = al; this.k = k; const { from, to } = sides[k], T = al.tracks.slice(from, to), tot = T.reduce((s, t) => s + t.ms, 0) || 1, d = this.groove.image.data; this.from = from; this.last = to; this.tracks = T; this.total = tot; let seed = 1 + k * 77; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, edges = []; let c = 0, loud = .5; for (const t of T) { edges.push(lerp(M.R0, M.R1, c / tot)); c += t.ms; } edges.push(M.R1);
    for (let i = 0; i < 1024; i++) { const r = .05 + i / 1023 * .1; loud = clamp(loud + (rnd() - .5) * .22, .25, 1); const gap = edges.some(e => Math.abs(e - r) < .00042), blank = r > M.R0 || r < M.R1; d.set([gap || blank ? 12 : 120 + loud * 135, gap ? 255 : blank ? 60 : 0, loud * 255, 255], i * 4); } this.groove.needsUpdate = true;
    const U = kit.mat.uniforms, flip = k % 2 && !['solid', 'clear', 'smoke', 'galaxy'].includes(look.kind), R = this.st.r; U.A.value.fromArray(rgb(flip ? look.b : look.a)); U.B.value.fromArray(rgb(flip ? look.a : look.b)); U.C.value.fromArray(rgb(look.c)); U.K.value = KINDS.indexOf(look.kind); U.s.value = look.seed + k * 5.3; const was = R.getRenderTarget(); R.setRenderTarget(this.paint); R.render(kit.scene, kit.cam); R.setRenderTarget(was);
    const g = this.canvas.getContext('2d'), c1 = css(look.paper), c2 = css(look.print); g.globalAlpha = 1; g.fillStyle = c1; g.fillRect(0, 0, 512, 512); g.fillStyle = c2; g.strokeStyle = c2; g.lineWidth = 5; g.beginPath(); g.arc(256, 256, 235, 0, Math.PI * 2); g.stroke(); g.textAlign = 'center'; const fit = (t, y, s, w, wt = 600, x = 256) => { do g.font = `${wt} ${s}px "Familjen Grotesk",sans-serif`; while (g.measureText(t).width > w && --s > 9); g.fillText(t, x, y); };
    fit(al.title, 142, 40, 330, 700); fit(al.artist, 180, 25, 340); g.globalAlpha = .85; fit('33⅓', 265, 26, 90, 700, 146); fit(sides.length > 1 ? `${k + 1} of ${sides.length}` : 'Stereo', 265, 24, 100, 700, 366); T.slice(0, 5).forEach((t, i) => fit(`${from + i + 1}. ${t.title}`, 344 + i * 24, 18, 330 - i * 34, 500)); g.globalAlpha = 1; g.fillStyle = '#0a0a0a'; g.beginPath(); g.arc(256, 256, 18, 0, 7); g.fill(); this.labT.needsUpdate = true; this.look = look; return this;
  }
  tuck(s) { this.s = s; this.mode = 'sleeve'; this.out = this.to = this.vo = 0; this.g.visible = false; this.st.scene.add(this.g); }
  carry() { this.mode = 'hand'; this.pos = new Spring3(this.g.position, 95, .8); this.aim = this.g.position.clone(); this.q = this.g.quaternion.clone(); }
  pose() { const g = this.s.g, x = new THREE.Vector3(1, 0, 0).applyQuaternion(g.quaternion), z = new THREE.Vector3(0, 0, 1).applyQuaternion(g.quaternion); this.g.position.set(0, .1575, 0).applyQuaternion(g.quaternion).add(g.position).addScaledVector(x, this.out).addScaledVector(z, -.0008 - this.k * .0022); this.g.quaternion.copy(g.quaternion).multiply(UPR); }
  tick(dt) {
    if (this.mode === 'sleeve') { if (this.held) this.out = damp(this.out, this.to, 30, dt); else { this.vo += ((this.to - this.out) * 130 - this.vo * 19) * dt; this.out = Math.max(0, this.out + this.vo * dt); } this.g.visible = this.out > .003 || this.to > 0; this.pose(); }
    else if (this.mode === 'hand') { let t = dt; while (t > 0) { const h = Math.min(t, 1 / 120); t -= h; this.pos.step(this.aim, h); const f = clear(this.pos.p); if (this.pos.p.y < f) { this.pos.p.y = f; this.pos.v.y = Math.max(0, this.pos.v.y); } } const v = this.pos.v; this.q.slerp(new THREE.Quaternion().setFromEuler(new THREE.Euler(clamp(.17 + v.z * .16, -.5, .6), 0, clamp(-v.x * .16, -.5, .5))), 1 - Math.exp(-8 * dt)); this.g.position.copy(this.pos.p); this.g.quaternion.copy(this.q); }
  }
  stop() { this.mode = 'off'; this.held = false; this.g.removeFromParent(); this.s = null; }
}
