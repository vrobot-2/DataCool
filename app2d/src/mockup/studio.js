// The photo look: studio lights, floor, camera effects, and surfaces for printed plastic, clear tube, metal and boards.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

const BACKDROP = '#1d1d1e';

export function lightStudio(renderer, scene) {
  renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.25;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.shadowMap.autoUpdate = false;
  scene.background = new THREE.Color(BACKDROP);

  // What shiny things reflect: a dark room with softboxes.
  const room = new THREE.Scene(); room.background = new THREE.Color('#191b1f');
  const box = (w, h, power, tint, ...at) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(tint).multiplyScalar(power), side: THREE.DoubleSide })); m.position.set(...at); m.lookAt(0, 0, 0); room.add(m); };
  box(9, 5, 7, '#fff4e6', -3, 9, 4); box(2.4, 8, 9, '#ffffff', -10, 3, 3); box(1.6, 7, 6, '#e6efff', 10, 3, -1); box(8, 1.2, 4, '#ffffff', 2, 4, -10); box(7, 3, 1.6, '#fff4e6', 3, 2.5, 11);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(room, 0.02).texture; scene.environmentIntensity = 0.55; pm.dispose();

  // One large lamp, built from several small ones so its shadows go soft with distance.
  const N = 4;
  for (let i = 0; i < N; i++) {
    const a = i / N * Math.PI * 2, r = i % 2 ? 30 : 18, l = new THREE.DirectionalLight('#fff1df', 2.1 / N);
    l.position.set(-190 + Math.cos(a) * r, 400, 250 + Math.sin(a) * r); l.castShadow = true; l.shadow.mapSize.set(2048, 2048);
    Object.assign(l.shadow.camera, { left: -210, right: 210, top: 210, bottom: -210, near: 50, far: 900 }); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.35; l.shadow.radius = 5; scene.add(l);
  }
  const back = new THREE.DirectionalLight('#dfe8ff', 0.9); back.position.set(220, 240, -320); scene.add(back); // soft fill for the back
  const under = new THREE.DirectionalLight('#fff8ee', 0); under.position.set(40, -300, 160); scene.add(under); // for looking in from below

  // Table that fades into the backdrop. It stays solid, because clear plastic only shows solid things behind it.
  const table = new THREE.Mesh(new THREE.CircleGeometry(1500, 96), new THREE.MeshStandardMaterial({ color: '#4b4d52', roughness: 0.62 }));
  table.material.onBeforeCompile = (sh) => {
    sh.uniforms.backdrop = { value: new THREE.Color(BACKDROP) };
    sh.vertexShader = 'varying vec2 vFlat;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nvFlat = position.xy;');
    sh.fragmentShader = 'varying vec2 vFlat; uniform vec3 backdrop;\n' + sh.fragmentShader.replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = mix(gl_FragColor.rgb, backdrop, smoothstep(120.0, 720.0, length(vFlat)));');
  };
  table.rotation.x = -Math.PI / 2; table.position.y = -0.2; table.receiveShadow = true; scene.add(table);
  return { table, under };
}

export function makeCamera(renderer, scene, camera, knife) {
  const target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  const ao = new GTAOPass(scene, camera, 1, 1); ao.blendIntensity = 0.95;
  ao.updateGtaoMaterial({ radius: 9, distanceExponent: 1.4, thickness: 6, scale: 1.15, samples: 16 }); ao.updatePdMaterial({ radius: 6, samples: 16 });
  const hide = ao.overrideVisibility.bind(ao); // clear, faded and painted-on things cast no contact shadow
  ao.overrideVisibility = () => { hide(); scene.traverse((o) => { if (o.material && (o.material.transparent || o.material.transmission > 0)) o.visible = false; }); };
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.32, 0.5, 1.6);
  for (const p of [new RenderPass(scene, camera), ao, bloom, new OutputPass()]) composer.addPass(p);
  let slow = 0, plain = false;
  return {
    size(w, h) { composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w, h); },
    slice(on) { ao.normalMaterial.clippingPlanes = on ? [knife] : null; ao.normalMaterial.side = on ? THREE.DoubleSide : THREE.FrontSide; ao.normalMaterial.needsUpdate = true; },
    render(ms) { // on a slow computer or phone, drop the costly effects
      if (!plain && (slow = ms > 70 ? slow + 1 : Math.max(0, slow - 1)) > 25) { plain = true; ao.enabled = false; renderer.setPixelRatio(1); const s = renderer.getSize(new THREE.Vector2()); this.size(s.x, s.y); }
      composer.render();
    },
  };
}

// ---------- surfaces ----------
// One hook per material: 3D-print lines, and the flat colour shown where a slice opens a solid.
// Every surface always carries the slicing code, switched by `slicing`, so the first slice doesn't stall to build it.
export const slicing = { value: false };
export function finish(m, { printed = false } = {}) {
  m.userData.cut = { value: new THREE.Color('#ff9a3c') };
  m.side = THREE.DoubleSide; m.shadowSide = THREE.BackSide;
  m.forceSinglePass = true; m.blending = THREE.CustomBlending; // same picture as normal blending, but fading needs no rebuild either
  m.onBeforeCompile = (sh) => {
    sh.uniforms.slicing = slicing;
    sh.uniforms.cutColor = m.userData.cut;
    sh.fragmentShader = 'uniform vec3 cutColor; uniform bool slicing;\n' + sh.fragmentShader.replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (!gl_FrontFacing && !slicing) discard;').replace('#include <opaque_fragment>', '#include <opaque_fragment>\nif (!gl_FrontFacing) gl_FragColor.rgb = cutColor;');
    if (!printed) return;
    sh.vertexShader = 'varying vec3 vAt; varying vec3 vUp;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nvAt = (modelMatrix * vec4(transformed, 1.0)).xyz; vUp = normalize(mat3(modelMatrix) * objectNormal);');
    sh.fragmentShader = `varying vec3 vAt; varying vec3 vUp;
      float hash1(float n) { return fract(sin(n * 91.17) * 43758.5453); }
      float ridge(float d, float w) { float p = d / w, k = 1.0 - smoothstep(0.25, 0.7, fwidth(p)); return sin(p * 6.2832) * k; }
      float uneven(float d, float w) { float p = d / w, k = 1.0 - smoothstep(0.3, 0.9, fwidth(p)); return (mix(hash1(floor(p)), hash1(floor(p) + 1.0), smoothstep(0.0, 1.0, fract(p))) - 0.5) * k; }
    ` + sh.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { // walls show 0.2 mm layers, flat tops show 0.42 mm lines laid at 45 degrees
        float flatTop = smoothstep(0.7, 0.9, abs(vUp.y)); float across = (vAt.x + vAt.z) * 0.7071;
        float wall = ridge(vAt.y, 0.2) * 0.30 + uneven(vAt.y, 0.9) * 0.10 + uneven(vAt.y, 3.1) * 0.05;
        float top = ridge(across, 0.42) * 0.16 + uneven(across, 1.3) * 0.09;
        vec3 tilt = mix(vec3(0.0, wall, 0.0), vec3(0.7071, 0.0, 0.7071) * top, flatTop);
        normal = normalize(normal + (viewMatrix * vec4(tilt, 0.0)).xyz * faceDirection);
      }`);
  };
  m.customProgramCacheKey = () => (printed ? 'printed' : 'plain');
  return m;
}

export const clearTube = () => new THREE.MeshPhysicalMaterial({ color: '#f4f9fc', transmission: 1, thickness: 0, ior: 1.49, roughness: 0.03, envMapIntensity: 2.6, blending: THREE.CustomBlending });

// Printed traces, pads, names and small parts on the Uno's face. Canvas units are mm from the board's front left corner.
export function unoFace() {
  const S = 18, W = 53.3, H = 68.6, c = document.createElement('canvas'); c.width = W * S; c.height = H * S; const g = c.getContext('2d'); g.scale(S, S);
  const X = (x) => x + 8, Z = (z) => 18.6 - z, rect = (x, y, w, h, col) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  g.strokeStyle = 'rgba(70,130,205,.55)'; g.lineWidth = 0.28; g.lineJoin = 'round'; // traces run straight, then turn 45 degrees
  for (let i = 0; i < 46; i++) { let x = 6 + rnd() * 40, y = 5 + rnd() * 56; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 3; k++) { const d = 2 + rnd() * 6, s = rnd() < 0.5 ? -1 : 1; if (k % 2) { x += d * s * 0.5; y += d * 0.5; } else if (rnd() < 0.5) x += d * s; else y += d; x = Math.min(47, Math.max(5, x)); y = Math.min(62, Math.max(4, y)); g.lineTo(x, y); } g.stroke(); g.fillStyle = '#b9bcc0'; g.beginPath(); g.arc(x, y, 0.35, 0, 7); g.fill(); }
  const small = (x, y, w, h, body) => { rect(x - 0.35, y, w + 0.7, h, '#c8cacc'); rect(x, y, w, h, body); };
  for (const [x, y] of [[14, 40], [14, 43], [18, 47], [24, 45], [27, 48], [31, 44], [20, 52], [24, 53], [30, 53], [12, 48]]) small(x, y, 1.3, 1.1, rnd() < 0.5 ? '#a98a5e' : '#1b1b1d');
  for (let i = 0; i < 8; i++) { rect(17 + i * 0.95, 32.2, 0.45, 7.6, '#c8cacc'); } rect(16.6, 33, 7.4, 6, '#17181a'); // USB chip
  g.fillStyle = '#c3c6c9'; g.beginPath(); g.roundRect(25.5, 33, 4, 9.5, 2); g.fill(); // crystal
  for (const y of [47, 55]) { g.fillStyle = '#c3c6c9'; g.beginPath(); g.arc(34, y, 3.1, 0, 7); g.fill(); g.fillStyle = '#24262a'; g.beginPath(); g.arc(34, y, 3.1, -0.6, 0.6); g.fill(); }
  rect(10.6, 14, 1.6, 0.9, '#7ee08a'); rect(10.6, 17, 1.6, 0.9, '#f0c659'); rect(10.6, 20, 1.6, 0.9, '#f0c659');
  g.fillStyle = '#e9edf0'; g.textBaseline = 'middle'; g.font = '700 4.2px Arial'; g.textAlign = 'center'; g.save(); g.translate(17.5, 21); g.rotate(-Math.PI / 2); g.fillText('UNO R3', 0, 0); g.restore();
  g.font = '600 1.55px Arial'; const name = (t, x, z, a) => { g.textAlign = a; g.fillText(t, x, Z(z)); };
  for (let i = 0; i < 8; i++) name(`${i}`, X(-3.6), 13.5 - i * 2.54, 'left'); for (let i = 8; i < 14; i++) name(`${i}`, X(-3.6), -8.34 - (i - 8) * 2.54, 'left'); name('GND', X(-3.6), -23.58, 'left');
  ['VIN', 'GND', 'GND', '5V', '3V3', 'RES', 'IOREF'].forEach((t, i) => name(t, X(40.9), -4.28 - i * 2.54, 'right')); for (let i = 0; i < 6; i++) name(`A${i}`, X(40.9), 0.8 + i * 2.54, 'right');
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(W, H), new THREE.MeshPhysicalMaterial({ map: t, transparent: true, roughness: 0.45, clearcoat: 0.5, polygonOffset: true, polygonOffsetFactor: -2 }));
  o.rotation.x = Math.PI / 2; o.position.set(18.65, 29.95, -15.7); o.userData.piece = 'uno'; o.receiveShadow = true; return o;
}

// Light coming through the thin spots in the white wall: sharp-ish dot, soft spill around it.
const spill = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  for (const [at, v] of [[0, 1], [0.3, 0.86], [0.38, 0.6], [0.46, 0.2], [0.6, 0.075], [0.8, 0.02], [1, 0]]) r.addColorStop(at, `rgba(255,255,255,${v})`);
  g.fillStyle = r; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c);
})();
export function wallGlow(o) { // swaps the CAD disc for a glow on the wall's surface
  const box = new THREE.Box3().setFromObject(o), at = box.getCenter(new THREE.Vector3()), size = 21;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshBasicMaterial({ alphaMap: null, map: spill, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
  m.position.set(at.x, at.y, box.max.z + 0.15); m.name = o.name; m.userData.piece = o.userData.piece; m.renderOrder = 1; return m;
}
