// The room: Blender geometry + Blender-rendered light, plus one live lamp that everything casts shadows from.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { SMAAPass } from 'three/addons/postprocessing/SMAAPass.js';
import { V, clamp, damp } from './util.js';

const GAIN = .64, KEY = 100 * GAIN / (4 * Math.PI), AMBER = new THREE.Color(1, .62, .32);
export async function createStage(canvas, base, progress, opt = {}) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' }); r.toneMapping = THREE.NoToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x05070a); const cam = new THREE.PerspectiveCamera(33, 1, .05, 12);
  let done = 0, total = 0; const track = p => { total++; return p.then(x => (progress(++done / total), x)); };
  const tl = new THREE.TextureLoader(), tex = (n, srgb, wrap = THREE.MirroredRepeatWrapping) => track(tl.loadAsync(`${base}tex/${n}.webp`)).then(t => { t.flipY = false; t.wrapS = t.wrapT = wrap; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 8; return t; });
  const lm = n => track(tl.loadAsync(`${base}light/${n}.webp`)).then(t => { t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return t; }), json = u => track(fetch(base + u).then(x => x.json()));
  const names = ['walnut_c', 'walnut_n', 'walnut_r', 'plaster_c', 'plaster_n', 'oak_c', 'oak_n', 'oak_r', 'linen_c', 'linen_n', 'rug_c', 'rug_n', 'spines_c', 'leaf_c', 'leaf_n'], X = {};
  const [gltf, envL, envA, range] = await Promise.all([track(new GLTFLoader().loadAsync(`${base}room.glb`)), track(new HDRLoader().loadAsync(`${base}light/env_env_lamp.hdr`)), track(new HDRLoader().loadAsync(`${base}light/env_env_amb.hdr`)), json('light/range.json'), ...names.map(async n => { X[n] = await tex(n, n.endsWith('_c'), /rug|spines|leaf/.test(n) ? THREE.ClampToEdgeWrapping : undefined); })]);

  X.plaster_c.offset.x = X.plaster_n.offset.x = .5; // keeps the texture's mirror seam behind the curtain and the plant

  // ---- light maps: "blue hour" + "lamp bounce", mixed on the GPU whenever the lamp changes
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(), qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); qs.add(quad); quad.frustumCulled = false;
  const mixer = new THREE.ShaderMaterial({ uniforms: { a: { value: null }, b: { value: null }, m: { value: new THREE.Vector2() }, k: { value: 1 } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'varying vec2 u;uniform sampler2D a,b;uniform vec2 m;uniform float k;void main(){vec3 p=texture2D(a,u).rgb,q=texture2D(b,u).rgb;gl_FragColor=vec4(p*p*m.x+q*q*m.y*k,1.);}', depthTest: false, depthWrite: false });
  const LM = {}; for (const g of ['wall', 'main', 'soft']) { const [a, b] = await Promise.all([lm(`${g}_amb`), lm(`${g}_lamp`)]); const rt = new THREE.WebGLRenderTarget(a.image.width, a.image.height, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); rt.texture.channel = 1; rt.texture.anisotropy = 4; LM[g] = { a, b, m: new THREE.Vector2(range[`${g}_amb`], range[`${g}_lamp`]), rt }; }
  function mixLight(k) { quad.material = mixer; for (const L of Object.values(LM)) { mixer.uniforms.a.value = L.a; mixer.uniforms.b.value = L.b; mixer.uniforms.m.value = L.m; mixer.uniforms.k.value = k * GAIN; r.setRenderTarget(L.rt); r.render(qs, qc); } r.setRenderTarget(null); }
  // reflections: two panoramas rendered in Blender from the middle of the room
  const pm = new THREE.PMREMGenerator(r), env = [0, .5, 1].map(k => { const w = envA.image.width, h = envA.image.height, A = envA.image.data, B = envL.image.data, d = new Uint16Array(A.length), H = THREE.DataUtils; for (let i = 0; i < d.length; i++) d[i] = i % 4 === 3 ? 15360 : H.toHalfFloat(Math.min(40, H.fromHalfFloat(A[i]) + k * GAIN * H.fromHalfFloat(B[i]))); const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.HalfFloatType); t.mapping = THREE.EquirectangularReflectionMapping; t.flipY = envA.flipY; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return pm.fromEquirectangular(t).texture; });

  // ---- surfaces
  const time = { value: 0 }, lyric = { tex: { value: null }, rect: { value: new THREE.Vector4(-.24, .98, 1.36, .68) }, on: { value: 0 }, box: { value: 0 } };
  const P = (o, phys) => new (phys ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial)(o), nv = s => new THREE.Vector2(s, s), col = (a, b, c) => new THREE.Color(a, b, c);
  const def = {
    walnut: () => P({ map: X.walnut_c, normalMap: X.walnut_n, normalScale: nv(.8), roughnessMap: X.walnut_r, clearcoat: .22, clearcoatRoughness: .25 }, 1), walnut_dark: () => P({ color: col(.035, .02, .012), roughness: .7 }), cream: () => P({ color: col(.78, .70, .56), roughness: .36, clearcoat: .5, clearcoatRoughness: .14 }, 1), persimmon: () => P({ color: col(.62, .115, .03), roughness: .32, clearcoat: .7, clearcoatRoughness: .12, side: 2 }, 1),
    lampwhite: () => P({ color: col(.93, .88, .78), roughness: .6, emissive: col(1, .60, .30), emissiveIntensity: 1 }), brass: () => P({ color: col(.78, .53, .24), roughness: .28, metalness: 1 }), steel: () => P({ color: col(.8, .79, .77), roughness: .22, metalness: 1 }), alu: () => P({ color: col(.74, .73, .71), roughness: .36, metalness: 1 }), black: () => P({ color: col(.012, .012, .013), roughness: .55 }), rubber: () => P({ color: col(.014, .014, .015), roughness: .9, specularIntensity: .3 }, 1), cone: () => P({ color: col(.024, .021, .019), roughness: .85, side: 2, specularIntensity: .3 }, 1), bronze: () => P({ color: col(.1, .075, .055), roughness: .38, metalness: .9 }),
    plaster: () => P({ map: X.plaster_c, normalMap: X.plaster_n, normalScale: nv(.55), roughness: .94 }), trim: () => P({ color: col(.105, .125, .098), roughness: .5 }), oak: () => P({ map: X.oak_c, normalMap: X.oak_n, normalScale: nv(.6), roughnessMap: X.oak_r }), linen: () => P({ map: X.linen_c, normalMap: X.linen_n, normalScale: nv(.5), roughness: .95, side: 2 }), rug: () => P({ map: X.rug_c, normalMap: X.rug_n, roughness: 1 }), spines: () => P({ map: X.spines_c, roughness: .62 }), leaf: () => P({ map: X.leaf_c, normalMap: X.leaf_n, normalScale: nv(.6), roughness: .5, color: 0xaebfa6, side: 2, specularIntensity: .3 }, 1),
    stem: () => P({ color: col(.16, .12, .07), roughness: .8 }), soil: () => P({ color: col(.03, .02, .014), roughness: 1 }), pot: () => P({ color: col(.6, .52, .41), roughness: .8 }), coffee: () => P({ color: col(.03, .012, .005), roughness: .1 }), glow_tube: () => P({ color: 0, emissive: col(1, .28, .05), emissiveIntensity: 9 }), glow_vu: () => P({ color: 0, emissive: col(1, .46, .12), emissiveIntensity: 1.05 }), glow_led: () => P({ color: 0, emissive: col(1, .32, .06), emissiveIntensity: 5 }),
    bulb: () => P({ color: 0xffffff, emissive: col(1, .66, .34), emissiveIntensity: 7 }), tubeglass: () => P({ color: 0xffffff, roughness: .04, transparent: true, opacity: .16, depthWrite: false }), vinyl: () => P({ color: col(.010, .010, .011), roughness: .34, anisotropy: .86, side: 2 }, 1), label: () => P({ color: 0xffffff, roughness: .62 }), cover: () => P({ color: 0xffffff, roughness: .46 }), sleeve_edge: () => P({ color: col(.72, .67, .57), roughness: .75 }),
  }, mats = {}; def.dome = () => P({ color: col(.62, .115, .03), roughness: .34, clearcoat: .6, clearcoatRoughness: .16 }, 1); const mat = (n, g) => { const id = n + (g || ''); if (mats[id]) return mats[id]; const m = (def[n] || def.black)(); m.name = n; m.dithering = true; if (m.metalness > .5) { g = null; m.envMapIntensity = .9; } if (g && LM[g]) { m.lightMap = LM[g].rt.texture; m.lightMapIntensity = Math.PI; m.envMapIntensity = 1; } patch(m, n, g); return (mats[id] = m); };
  function patch(m, n, g) {
    if (n === 'dome') { m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(/NUM_SPOT_LIGHTS > 0/g, '0 > 1')); }; m.customProgramCacheKey = () => 'dome'; }
    if (!g) return; const wall = n === 'plaster', leaf = n === 'leaf';
    m.onBeforeCompile = s => { Object.assign(s.uniforms, { tLyr: lyric.tex, uLR: lyric.rect, uLO: lyric.on, uLB: lyric.box, uTime: time });
      // baked surfaces already contain the room's soft light: only reflections come from the panorama, and dark corners must not shine
      s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace('texture2D( lightMap, vLightMapUv )', n === 'cream' ? 'texture2D( lightMap, vLightMapUv, 1.2 )' : 'texture2D( lightMap, vLightMapUv )').replace('irradiance += getIBLIrradiance( geometryNormal );', '') + '\n#if defined(USE_LIGHTMAP) && defined(RE_IndirectSpecular)\nradiance *= smoothstep(.0,.10,dot(lightMapTexel.rgb,vec3(.33)));\n#ifdef USE_CLEARCOAT\nclearcoatRadiance *= smoothstep(.0,.10,dot(lightMapTexel.rgb,vec3(.33)));\n#endif\n#endif');
      if (leaf) s.vertexShader = 'uniform float uTime;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nfloat sw=max(0.,position.y-.3);transformed.x+=sin(uTime*.7+position.y*3.+position.z*5.)*.006*sw;transformed.z+=sin(uTime*.9+position.x*6.+position.y*2.)*.006*sw;transformed.y+=sin(uTime*1.3+position.x*21.+position.z*17.)*.0016*sw;');
      if (wall) { s.vertexShader = 'varying vec3 vWp;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp=(modelMatrix*vec4(position,1.)).xyz;');
        s.fragmentShader = 'varying vec3 vWp;uniform sampler2D tLyr;uniform vec4 uLR;uniform float uLO,uLB,uTime;\n' + s.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          { vec2 lu=(vWp.xy-uLR.xy)/uLR.zw; lu.x+=(lu.y-.5)*.012*(lu.x-.5); vec2 wob=normal.xy*.0035; vec2 e=abs(lu-.5); float bx=smoothstep(.505,.485,e.x)*smoothstep(.505,.478,e.y);
            float s1=texture2D(tLyr,lu+wob+vec2(.0011,0.),.35).r,s2=texture2D(tLyr,lu+wob,.35).g,s3=texture2D(tLyr,lu+wob-vec2(.0011,0.),.35).b; float halo=texture2D(tLyr,lu,4.6).g; vec3 pj=vec3(1.,.86,.66)*(vec3(s1,s2,s3)*2.1+halo*.20)*uLO+vec3(1.,.80,.56)*.020*uLB;
            float vg=1.-.35*dot(lu-.5,lu-.5)*2.; reflectedLight.directDiffuse+=(diffuseColor.rgb*.75+.10)*pj*bx*vg*(.93+.07*sin(uTime*31.)*sin(uTime*17.3)*.4); }`); }
    }; m.customProgramCacheKey = () => n + g; }

  // ---- hang the Blender models in the scene
  const N = {}; gltf.scene.updateMatrixWorld(true); scene.add(gltf.scene);
  gltf.scene.traverse(o => { if (o.isMesh) { let q = o; while (q.parent && q.parent !== gltf.scene) q = q.parent; const g = q.name.startsWith('S_') ? q.name.slice(2) : null; o.material = mat(q.name === 'pendant' && o.material.name === 'persimmon' ? 'dome' : o.material.name, g === 'glass' ? null : g); o.receiveShadow = true; o.castShadow = !/tubeglass|bulb|glow|lampwhite/.test(o.material.name) && g !== 'wall' && q.name !== 'pendant'; } }); for (const c of gltf.scene.children) N[c.name] = c;
  N.sleeve.removeFromParent(); for (const k of ['cone0', 'cone1']) N[k].traverse(o => o.isMesh && (o.castShadow = false));

  const lamp = new THREE.SpotLight(AMBER, KEY, 0, THREE.MathUtils.degToRad(68), .62, 2); lamp.castShadow = true; lamp.shadow.mapSize.set(2048, 2048); lamp.shadow.camera.near = .12; lamp.shadow.camera.far = 3; lamp.shadow.bias = -.0006; lamp.shadow.normalBias = .004; lamp.shadow.radius = 3.2; scene.add(lamp, lamp.target);

  // ---- finishing: soft glow, film response, vignette, a breath of grain
  const comp = new EffectComposer(r, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: opt.fast ? 0 : 4 })); comp.addPass(new RenderPass(scene, cam)); const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .10, .7, 1.1); if (!opt.fast) comp.addPass(bloom);
  const grade = new ShaderPass(new THREE.ShaderMaterial({ uniforms: { tDiffuse: { value: null }, toneMappingExposure: { value: 1.34 }, t: time, dim: { value: 0 } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse;uniform float t,dim;\n#include <tonemapping_pars_fragment>\nfloat h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
    void main(){vec3 c=texture2D(tDiffuse,u).rgb;vec2 q=u-.5;c*=1.-dot(q,q)*.62;c=AgXToneMapping(c);c=pow(clamp(c,0.,1.),vec3(1.));vec3 s=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));float L=dot(s,vec3(.2126,.7152,.0722));s=mix(vec3(L),s,1.22);s=mix(s,s*s*(3.-2.*s),.38);s+=(h(gl_FragCoord.xy+fract(t)*91.)-.5)*.016;gl_FragColor=vec4(s*(1.-dim),1.);}`, depthTest: false, depthWrite: false })); comp.addPass(grade); if (!opt.fast) comp.addPass(new SMAAPass());

  const st = { r, scene, cam, N, mat, mats, lamp, lyric, time, comp, grade, bulb: mats.bulb, dome: mats.lampwhite, X, level: -1, want: 1, fast: opt.fast };
  st.setLamp = k => { if (Math.abs(k - st.level) < .002) return; st.level = k; mixLight(k); lamp.intensity = KEY * k; mats.bulb.emissiveIntensity = .02 + 7 * k; mats.lampwhite.emissiveIntensity = .95 * k; scene.environment = env[k > .75 ? 2 : k > .25 ? 1 : 0]; };
  st.tick = dt => { time.value += dt; st.setLamp(Math.abs(st.want - st.level) < .01 ? st.want : damp(st.level, st.want, 16, dt)); };
  let W = 0, H = 0, q = 1; st.resize = (w, h, dpr) => { W = w; H = h; q = dpr; r.setPixelRatio(dpr); r.setSize(w, h, false); comp.setPixelRatio(dpr); comp.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); }; st.size = () => [W, H, q]; st.render = () => comp.render();
  st.setLamp(1); return st;
}
