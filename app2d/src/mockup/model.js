// DataCool tabletop mock-up viewer. Shows the CAD model from poc/cad (Sculta), in millimetres, Y up, +Z is the front.
// After changing the CAD, run `node poc/build.mjs`: it copies the new model here and repacks poc/mockup.html.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js';
import { startDevices } from './devices.js';
import { clearTube, finish, lightStudio, makeCamera, slicing, unoFace, wallGlow } from './studio.js';

const MODEL_URL = globalThis.DATACOOL_MODEL ?? '/mockup/datacool-model.glb'; // poc/mockup.html carries its own copy
const $ = (s) => document.querySelector(s);
const V = (x, y, z) => new THREE.Vector3(x, y, z);

// ---------- positions in the CAD model ----------
const FRONT = 55, DECK_Y = 40, TUBE_X = 30, TUBE_Z = -14, HOT_Y = 93, COLD_Y = 65; // TUBE_X is the middle of the tubes
const PITCH = 1000 / 60; // 60 LEDs per metre

const PARTS = [ // name, what to check, how many, Amazon id, price ("about" marks an estimate)
  ['ELEGOO Uno R3', 'USB cable included; it powers everything', 1, 'B0HDBP8JSY', '$13–17'],
  ['Yuuhseel TM1637 displays, 6-pack', '0.36 inch, 42 × 24 mm board; the rest are spares', 2, 'B0FQNP3B4C', 'about $8–12'],
  ['SEZO WS2812B LED strip, 1 m', '5 V, 60 per metre, 10 mm wide, IP30', '20 LEDs', 'B097BX7LRT', 'about $9–14'],
  ['EDGELEC jumper wires', 'choose 30 cm, mixed ends', 'about 15', 'B07GD2PGY4', 'about $9–11'],
  ['330 Ω resistors, 10-pack', '1/4 W, in the LED data line', 1, 'B00CVZ4134', 'about $4–6'],
  ['uxcell clear tube, 305 mm', '16 mm outside, 12 mm inside; cut two 79 mm pieces', 1, 'B0FC1J6BM6', 'about $7–11'],
  ['Tenn Well craft wire, copper tone', '3 mm, for the coil', '300 mm', 'B0B11NQRFP', 'about $8–14'],
];
const PRINTED = [ // STL file, name, how many to print, what it does, colour here
  ['Base_shell', 'Base', 1, 'grey PLA; holds the Arduino, displays and top part', '#7d8794'],
  ['Scene', 'Tank, tube holders and cooler', 1, 'white PLA; its foot pushes into the base', '#e9ebee'],
];
const PINS = [
  ['D2, D3', 'Chip display'], ['D4, D5', 'Water display'], ['D6, through the resistor', 'All 20 LEDs, one chain'],
  ['5V', 'LED strip'], ['IOREF', 'Chip display power'], ['ICSP pin 2', 'Water display power'], ['Three GND pins', 'One each for the strip and displays'],
];
$('#parts').innerHTML = PARTS.map(([a, b, n, id, price]) => `<tr><td><a href="https://www.amazon.com/dp/${id}" target="_blank" rel="noopener noreferrer">${a}</a><small>${b}</small></td><td>${n}<small>${price}</small></td></tr>`).join('');
$('#pins').innerHTML = PINS.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('');

$('#printed').innerHTML = PRINTED.map(([, name, n], i) => `<li><button data-part="${i}" aria-pressed="false">${name}<span>${n}</span></button></li>`).join('');

// ---------- scene ----------
const stage = $('#stage');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.localClippingEnabled = true; // for the slice view
stage.prepend(renderer.domElement);
const scene = new THREE.Scene();
const { table, under } = lightStudio(renderer, scene);
const redoShadows = () => { renderer.shadowMap.needsUpdate = true; };
const camera = new THREE.PerspectiveCamera(32, 1, 4, 4000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.minDistance = 80; controls.maxDistance = 1200;
const knife = new THREE.Plane(V(-1, 0, 0), 0); // the slice view's cutting plane
const photo = makeCamera(renderer, scene, camera, knife);

const base = new THREE.Group(), top = new THREE.Group(); scene.add(base, top); // the CAD parts load into these

// ---------- helpers ----------
function decal(text, w, h, color, x, y, z, parent, { flat = false, weight = 650 } = {}) {
  const c = document.createElement('canvas'); c.width = Math.round(w * 16); c.height = Math.round(h * 16);
  const g = c.getContext('2d'); g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = `${weight} ${c.height * 0.78}px "Segoe UI",system-ui,sans-serif`; g.fillText(text, c.width / 2, c.height * 0.53, c.width);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: 0.8, polygonOffset: true, polygonOffsetFactor: -2 }));
  o.userData.piece = 'base'; o.position.set(x, y, z); if (flat) o.rotation.x = -Math.PI / 2; parent.add(o); return o;
}

// ================= CAD MODEL =================
const LOOK = { // colour, roughness, metalness, clear coat
  base: ['#5d646d', 0.58], white: ['#eceae4', 0.55], red: ['#b3261a', 0.8], chip: ['#131416', 0.42], strip: ['#17181a', 0.6], resistor: ['#c9ab7c', 0.5],
  steel: ['#c4c8cc', 0.28, 1], gold: ['#d8ac52', 0.28, 1], copper: ['#c4703a', 0.24, 1], wire_bare: ['#d5d8dc', 0.3, 1],
  pcb_blue: ['#0f3a78', 0.45, 0, 0.7], wire_red: ['#b5211a', 0.42], wire_black: ['#101113', 0.42], wire_green: ['#1c8a45', 0.42], wire_yellow: ['#dba916', 0.42],
};
const leds = { led_red: [], led_blue: [], glow: [], led_tank: [] }; // glow: the light dots seen on the white tank wall

function dress(o) {
  const kind = o.material.name, printed = kind === 'base' || kind === 'white';
  o.castShadow = o.receiveShadow = true;
  if (kind === 'clear') { o.material = clearTube(); o.material.userData.clear = true; o.castShadow = o.receiveShadow = false; return; }
  if (kind in leds) {
    if (o.name.startsWith('Glow')) { const g = wallGlow(o); top.add(g); o.removeFromParent(); leds.glow.push({ name: o.name, c: g.material.color, gain: 1.7 }); return; }
    o.castShadow = false; o.material = finish(new THREE.MeshStandardMaterial({ color: '#d9d8d0', roughness: 0.35, emissive: '#000' }));
    leds[kind].push({ name: o.name, c: o.material.emissive, gain: 9 }); return;
  }
  const [color, rough = 0.6, metal = 0, coat = 0] = LOOK[kind] ?? [o.material.color], m = new THREE.MeshPhysicalMaterial({ roughness: rough, metalness: metal, clearcoat: coat, clearcoatRoughness: 0.2 });
  m.color.set(color); m.name = kind; o.material = finish(m, { printed });
}

async function loadModel() {
  const { scene: cad } = await new GLTFLoader().loadAsync(MODEL_URL);
  cad.scale.setScalar(1000); cad.updateMatrixWorld(true); // the file is in metres
  const meshes = []; cad.traverse((o) => { if (o.isMesh) meshes.push(o); });
  for (const [name, group] of [['Base', base], ['Deck', top]]) {
    const node = cad.getObjectByName(name); if (!node) throw new Error(`${name} is missing from the CAD file`);
    group.attach(node);
  }
  for (const o of meshes) o.userData.piece = pieceOf(o.name); // dress() gives each its own material, so one piece can fade alone
  meshes.forEach(dress); base.add(unoFace()); isolate(false);
  for (const list of Object.values(leds)) list.sort((a, b) => a.name.localeCompare(b.name));
  for (const side of ['L', 'R']) base.getObjectByName(`Display_digits_${side}`).removeFromParent(); // the page draws live digits
}

// ---------- pieces that can be isolated ----------
const PIECES = { // id: [name in the menu, node names, best view]
  base: ['Base', /^Base_shell/, 'whole'], scene: ['Tank, tube holders and cooler', /^(Scene|Blade_chip|Glow)/, 'whole'], coil: ['Coil', /^Condenser/, 'whole'],
  tubes: ['Clear tubes', /^Tube_/, 'whole'], lights: ['Light strips', /^(LED|Strip)_/, 'whole'], uno: ['Arduino Uno', /^Uno_/, 'inside'],
  wires: ['Wires, plugs and resistor', /^(Display_[LR]_|Lead|Link|Data|Plug|Resistor)/, 'inside'], displays: ['Displays', /^Display_/, 'front'], // wires first: their names also start with Display
};
const pieceOf = (name) => Object.keys(PIECES).find((id) => PIECES[id][1].test(name));
$('#pieces').innerHTML = Object.entries(PIECES).map(([id, [name]]) => `<label><input type="checkbox" value="${id}"> ${name}</label>`).join('');

// ---------- simulated electronics ----------
const devices = startDevices(); // runs the real Arduino program; see devices.js
const chain = () => { const { led_red: r, led_blue: b, glow: g, led_tank: k } = leds, tank = [0, 1, 2, 3, 7, 6, 5, 4, 8, 9, 10, 11]; return [...tank.map((i) => [g[i], k[i]]), ...r.map((l) => [l]), ...b.map((l) => [l]).reverse()]; }; // in wiring order
let wired = [];

const SEGMENTS = [[12, 0, 46, 9], [57, 9, 9, 40], [57, 57, 9, 40], [12, 97, 46, 9], [4, 57, 9, 40], [4, 9, 9, 40], [12, 48, 46, 9]]; // a to g, the order of the display chip's bits
function drawDigits(c, digits, on, off) {
  const g = c.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = off ? '#0c0c0e' : '#000'; g.fillRect(0, 0, c.width, c.height);
  digits.forEach((bits, i) => SEGMENTS.forEach(([x, y, w, h], s) => {
    if (!off && !(bits >> s & 1)) return; g.fillStyle = off ?? on; g.setTransform(1, 0, -0.12, 1, 42 + i * 106, 58); g.beginPath(); g.roundRect(x, y, w, h, 4); g.fill();
  }));
}
const displays = [-75, 75].map((x, i) => {
  const [dark, lit] = [0, 1].map(() => { const c = document.createElement('canvas'); c.width = 480; c.height = 224; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, t }; });
  drawDigits(dark.c, [0, 0, 0, 0], '', '#37312f');
  const face = new THREE.Mesh(new THREE.PlaneGeometry(29.6, 13.8), finish(new THREE.MeshPhysicalMaterial({ map: dark.t, emissiveMap: lit.t, emissive: '#ffffff', emissiveIntensity: 1.7, roughness: 0.35 }))); face.position.set(x, 19, FRONT + 0.3); face.userData.piece = 'displays'; base.add(face);
  decal(['CHIP', 'WATER'][i], 40, 6, '#f1f3f5', x, 33, FRONT + 0.15, base);
  decal('simulated', 40, 4, '#c3c9d1', x, 7, FRONT + 0.15, base, { weight: 500 });
  return { ...lit, v: '' };
});
function showDevices() {
  [devices.chip, devices.water].forEach((d, i) => { const now = d.digits.join(); if (now !== displays[i].v) { displays[i].v = now; drawDigits(displays[i].c, d.digits, '#ff1808'); displays[i].t.needsUpdate = true; } });
  devices.strip.rgb.forEach((rgb, i) => { for (const l of wired[i] ?? []) l.c.setRGB(rgb[0] / 255 * l.gain, rgb[1] / 255 * l.gain, rgb[2] / 255 * l.gain); });
  for (const [light, first, dir, y] of [[hotLight, 12, 1, HOT_Y], [coldLight, 16, -1, COLD_Y]]) { // light each tube throws on the plastic around it
    let sum = 0, x = 0; for (let i = 0; i < 4; i++) { const v = Math.max(...devices.strip.rgb[first + i]) / 255; sum += v; x += v * (i - 1.5) * PITCH * dir; }
    light.intensity = tubeGlow && part < 0 ? sum * 420 : 0; light.position.set(TUBE_X + (sum ? x / sum : 0), y, TUBE_Z + 14);
  }
}
let told = 0;
function tellDevices(now) { // the numbers beside the model
  if (now - told < 250) return; told = now; const text = (d) => d.digits.map((v) => GLYPHS[v] ?? '').join('');
  $('#sim-chip').textContent = text(devices.chip) || 'off'; $('#sim-water').textContent = text(devices.water) || 'off'; $('#sim-ma').textContent = `${Math.round(devices.strip.mA)} mA`;
}
const GLYPHS = { 0x3F: '0', 0x06: '1', 0x5B: '2', 0x4F: '3', 0x66: '4', 0x6D: '5', 0x7D: '6', 0x07: '7', 0x7F: '8', 0x6F: '9', 0x63: '°', 0x39: 'C' };
$('#sim-reset').addEventListener('click', () => { devices.reset(); if (still) devices.run(2); });

decal('COOLED BY BOILING', 104, 8.5, '#f1f3f5', 0, 20, FRONT + 0.15, base);
decal('HEAT OUT  →', 60, 6.5, '#ffb3a6', TUBE_X, DECK_Y + 0.1, 32, top, { flat: true });
decal('←  COOL WATER BACK', 78, 6.5, '#c3ceff', TUBE_X, DECK_Y + 0.1, 44, top, { flat: true });

// ---------- light from the LEDs ----------
const hotLight = new THREE.PointLight('#ff3018', 0, 70), coldLight = new THREE.PointLight('#2a50ff', 0, 70); scene.add(hotLight, coldLight);
let tubeGlow = true;

// ================= LABELS =================
const LABELS = {
  out: [
    ['l', 'Boiling tank', 'chips heat the liquid', V(-111, 70, 20), top], ['l', 'Coil', 'turns vapour to liquid', V(-104, 104, 16), top],
    ['r', 'Outdoor cooler', 'releases the heat', V(111, 90, 20), top],
    ['c', 'Water loop', 'red carries heat out, blue comes back', V(TUBE_X, HOT_Y + 8, TUBE_Z), top],
  ],
  tank: [
    ['l', '1. Chips heat up', 'red squares', V(-108, 57, 21), top], ['l', '2. Liquid boils', 'rising light dots', V(-88, 69.7, 5), top],
    ['l', '3. Vapour meets coil', 'and turns to liquid', V(-104, 98, 16), top],
  ],
  in: [
    ['r', 'Arduino Uno', 'runs everything', V(48, 30, -20), base], ['l', 'Chip display', 'pins D2 and D3', V(-90, 19, 50), base],
    ['r', 'Water display', 'pins D4 and D5', V(90, 19, 50), base],
  ],
};
const svg = $('#lines'), NS = 'http://www.w3.org/2000/svg';
const tags = Object.entries(LABELS).flatMap(([set, list]) => list.map(([side, a, b, pos, parent]) => {
  const el = document.createElement('div'); el.className = `tag ${side}`; el.innerHTML = `<b>${a}</b><span>${b}</span>`; stage.append(el);
  const line = document.createElementNS(NS, 'line'), dot = document.createElementNS(NS, 'circle'); dot.setAttribute('r', 3); svg.append(line, dot);
  return { set, side, pos, parent, el, line, dot, p: V(0, 0, 0) };
}));
function layoutTags(w, h) {
  const set = picked.size || axis || part >= 0 || !$('#labels').checked || view === 'back' ? '' : camera.position.y < 0 ? 'in' : view === 'tank' ? 'tank' : 'out';
  for (const t of tags) { const on = t.set === set; t.el.hidden = !on; t.line.style.display = t.dot.style.display = on ? '' : 'none'; }
  for (const t of tags) if (t.set === set && t.side === 'c') {
    t.p.copy(t.pos).applyMatrix4(t.parent.matrixWorld).project(camera); const x = (t.p.x + 1) / 2 * w, y = (1 - t.p.y) / 2 * h;
    t.el.style.transform = `translate(${x - 75}px,${y - 100}px)`;
    for (const [k, v] of [['x1', x], ['y1', y - 44], ['x2', x], ['y2', y]]) t.line.setAttribute(k, v);
    t.dot.setAttribute('cx', x); t.dot.setAttribute('cy', y);
  }
  for (const side of ['l', 'r']) {
    const list = tags.filter((t) => t.set === set && t.side === side);
    for (const t of list) { t.p.copy(t.pos).applyMatrix4(t.parent.matrixWorld).project(camera); t.sx = (t.p.x + 1) / 2 * w; t.sy = (1 - t.p.y) / 2 * h; }
    list.sort((a, b) => a.sy - b.sy); let y = 84;
    const ys = list.map((t) => (y = Math.max(y, t.sy - 16), y += 48, y - 48));
    let lim = h - 130; for (let i = ys.length - 1; i >= 0; i--) { ys[i] = Math.min(ys[i], lim); lim = ys[i] - 48; }
    list.forEach((t, i) => {
      const x = side === 'l' ? 16 : w - 166; t.el.style.transform = `translate(${x}px,${ys[i]}px)`;
      const lx = side === 'l' ? x + 158 : x - 8;
      for (const [k, v] of [['x1', lx], ['y1', ys[i] + 9], ['x2', t.sx], ['y2', t.sy]]) t.line.setAttribute(k, v);
      t.dot.setAttribute('cx', t.sx); t.dot.setAttribute('cy', t.sy);
    });
  }
}

// ================= VIEWS =================
const VIEWS = {
  whole: { dir: V(-0.12, 0.42, 1), at: V(0, 56, 0), r: 132 }, front: { dir: V(0, 0.04, 1), at: V(0, 58, 0), r: 175 },
  tank: { dir: V(0.05, 0.1, 1), at: V(-58, 76, 0), r: 72 },
  back: { dir: V(0.3, 0.35, -1), at: V(0, 56, 0), r: 140 }, inside: { dir: V(0, -1.5, 1), at: V(0, 20, 0), r: 140 }, // inside: from below, the base is open there
};
let view = 'whole', fly = null, pieceBox = null; // pieceBox: around the picked pieces when all others are hidden
const picked = new Set(); // isolated pieces; empty means show everything
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
function goTo(name, now) {
  if (part >= 0) { closePart(); now = true; }
  view = name; const ball = pieceBox?.getBoundingSphere(new THREE.Sphere()), v = ball ? { dir: VIEWS[name].dir, at: ball.center, r: ball.radius * 0.85 } : VIEWS[name];
  document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.view === name));
  const w = stage.clientWidth, side = w > 700 ? 330 : 0, half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect * (w - side) / w; // leave room for labels
  const p = v.dir.clone().normalize().multiplyScalar(Math.max(v.r / half, ball ? ball.radius * 2.6 : 230)).add(v.at);
  if (now || still) { camera.position.copy(p); controls.target.copy(v.at); fly = null; } else fly = { p, at: v.at };
}
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => goTo(b.dataset.view)));
controls.addEventListener('start', () => { fly = null; });

const from = new THREE.Spherical(), to = new THREE.Spherical();
function orbit(k) { // turn around the model on the way to the next view, never through it
  from.setFromVector3(camera.position.clone().sub(controls.target)); to.setFromVector3(fly.p.clone().sub(fly.at));
  const turn = Math.atan2(Math.sin(to.theta - from.theta), Math.cos(to.theta - from.theta));
  from.theta += turn * k; from.phi += (to.phi - from.phi) * k; from.radius += (to.radius - from.radius) * k;
  controls.target.lerp(fly.at, k); camera.position.setFromSpherical(from).add(controls.target);
}

// ================= ONE PART AT A TIME =================
// Shows the STL file itself, so what you see is exactly what the printer gets.
const solo = new THREE.Mesh(new THREE.BufferGeometry(), finish(new THREE.MeshPhysicalMaterial({ roughness: 0.56 }), { printed: true }));
solo.rotation.x = -Math.PI / 2; solo.castShadow = solo.receiveShadow = true; solo.visible = false; scene.add(solo); // STL files are Z up
const partUrl = (file) => globalThis.DATACOOL_PARTS?.[file] ?? `/mockup/parts/${file}.stl`;
const title = $('#title').textContent;
const subtitle = $('#showing').textContent;
const describe = () => { $('#showing').textContent = picked.size ? `Isolated: ${[...picked].map((id) => PIECES[id][0]).join(', ')}.` : subtitle; };
let part = -1; // -1: the whole model
function markPart() {
  redoShadows(); const on = part >= 0; document.body.classList.toggle('solo', on); base.visible = top.visible = !on; solo.visible = false;
  document.querySelectorAll('[data-part]').forEach((b) => b.setAttribute('aria-pressed', +b.dataset.part === part));
}
const nearest = () => (pieceBox ? Math.min(80, pieceBox.getSize(V(0, 0, 0)).length() * 0.6) : 80);
function closePart() { part = -1; markPart(); moveKnife(); $('#title').textContent = title; describe(); controls.minDistance = nearest(); }
function fitPart() {
  const { min, max } = solo.geometry.boundingBox, size = max.clone().sub(min), r = size.length() / 2;
  const half = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.min(1, camera.aspect));
  controls.minDistance = r * 1.2; controls.target.set(0, size.z / 2, 0);
  camera.position.copy(V(-0.45, 0.75, 1).normalize().multiplyScalar(r / Math.sin(half) * 1.15)).add(controls.target); fly = null;
}
async function showPart(i) {
  part = (i + PRINTED.length) % PRINTED.length; const [file, name, n, does, color] = PRINTED[part], mine = part; markPart();
  $('#title').textContent = name; $('#showing').textContent = 'Loading…';
  $('#get-part').href = partUrl(file); $('#get-part').download = `${file}.stl`;
  $('#stage').scrollIntoView({ block: 'nearest' });
  let shape; try { shape = await new STLLoader().loadAsync(partUrl(file)); } catch (err) { console.error(err); if (part === mine) $('#showing').textContent = 'This part did not load. Pick it again to retry.'; return; }
  if (part !== mine) return; // another part was picked meanwhile
  shape.computeBoundingBox(); const { min, max } = shape.boundingBox;
  shape.translate(-(min.x + max.x) / 2, -(min.y + max.y) / 2, -min.z); shape.computeBoundingBox();
  solo.geometry.dispose(); solo.geometry = shape; solo.material.color.set(color); solo.visible = true; redoShadows(); fitPart(); moveKnife(); faceCut();
  const mm = [max.x - min.x, max.y - min.y, max.z - min.z].map((v) => +v.toFixed(1)).join(' × ');
  $('#showing').textContent = `Print ${n}. ${mm} mm. ${does[0].toUpperCase()}${does.slice(1)}.`;
}
document.querySelectorAll('[data-part]').forEach((b) => b.addEventListener('click', () => showPart(+b.dataset.part)));
$('#open-parts').addEventListener('click', () => { showPart(0); $('#next-part').focus(); });
$('#prev-part').addEventListener('click', () => showPart(part - 1)); $('#next-part').addEventListener('click', () => showPart(part + 1));
$('#whole-model').addEventListener('click', () => { goTo('whole'); $('#open-parts').focus(); });

// ================= SLICE =================
// Cuts away everything on one side of a plane. Where the cut opens a solid, its inner faces are painted one flat
// colour, which looks like a filled cut surface.
const AXES = { x: { n: V(-1, 0, 0), dir: V(1, 0.4, 0.8) }, y: { n: V(0, -1, 0), dir: V(-0.1, 1.2, 0.8) }, z: { n: V(0, 0, -1), dir: V(0.3, 0.35, 1) } };
const CUT = new THREE.Color('#ff9a3c');
let axis = '', flipped = false;
const own = (o) => (o.material.userData.own ??= { opacity: o.material.opacity, transparent: o.material.transparent, depthWrite: o.material.depthWrite, shadow: o.castShadow }); // how it looks when not faded
const bounds = () => {
  if (part < 0) return pieceBox?.clone() ?? new THREE.Box3(V(-120, 0, -55), V(120, 118, 55));
  const { x, y, z } = solo.geometry.boundingBox.max; return new THREE.Box3(V(-x, 0, -y), V(x, z, y)); // the part lies Z up in its file
};
function moveKnife() {
  if (!axis || (part >= 0 && !solo.visible)) return;
  const { min, max } = bounds(), at = min[axis] + (max[axis] - min[axis]) * $('#cut').value / 100;
  knife.normal.copy(AXES[axis].n).multiplyScalar(flipped ? -1 : 1); knife.constant = -knife.normal[axis] * at;
  redoShadows(); $('#cut-at').textContent = `${(at - min[axis]).toFixed(0)} mm`;
}
function applySlice() {
  for (const group of [base, top, solo]) group.traverse((o) => {
    if (!o.material) return; const m = o.material, solid = o.isMesh && m.userData.cut && !own(o).transparent && o.geometry.type !== 'PlaneGeometry';
    if (solid) { m.userData.cut.value = o === solo || o.name === 'Scene' || o.name === 'Base_shell' ? CUT : m.color; m.shadowSide = axis ? THREE.DoubleSide : THREE.BackSide; }
    m.clippingPlanes = [knife]; m.clipShadows = true;
  });
  slicing.value = !!axis; if (!axis) knife.constant = 1e5; // far away: cuts nothing
  document.querySelectorAll('[data-axis]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.axis === axis));
  $('#cutter').hidden = !axis; photo.slice(!!axis); moveKnife();
}
function faceCut() { // look at the cut surface
  if (!axis || (part >= 0 && !solo.visible)) return;
  const box = bounds(), ball = box.getBoundingSphere(new THREE.Sphere()), dir = AXES[axis].dir.clone(); if (flipped) dir[axis] *= -1;
  const half = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.min(1, camera.aspect));
  fly = { p: dir.normalize().multiplyScalar(ball.radius / Math.sin(half) * 1.1).add(ball.center), at: ball.center };
  if (still) { camera.position.copy(fly.p); controls.target.copy(fly.at); fly = null; }
}
document.querySelectorAll('[data-axis]').forEach((b) => b.addEventListener('click', () => { axis = b.dataset.axis; flipped = false; applySlice(); faceCut(); if (axis) document.querySelectorAll('[data-view]').forEach((v) => v.setAttribute('aria-pressed', false)); }));
$('#cut').addEventListener('input', moveKnife);
$('#flip').addEventListener('click', () => { flipped = !flipped; moveKnife(); faceCut(); });

// ================= ISOLATE =================
function isolate(move = true) { // picked pieces stay solid, the rest fade by the slider
  const fade = $('#fade').value / 100, some = picked.size > 0, alone = some && fade === 1; pieceBox = alone ? new THREE.Box3() : null;
  for (const group of [base, top]) group.traverse((o) => {
    if (!o.material) return; const m = o.material, was = own(o), ghost = some && !picked.has(o.userData.piece) && fade > 0;
    o.visible = !ghost || fade < 1;
    if (o.isMesh) { m.opacity = was.opacity * (ghost ? 1 - fade : 1); m.transparent = was.transparent || ghost; m.depthWrite = was.depthWrite && !ghost; o.castShadow = was.shadow && !ghost; }
    if (alone && o.visible && o.isMesh) pieceBox.expandByObject(o);
  });
  tubeGlow = !some || fade === 0 || picked.has('lights');
  document.querySelectorAll('#pieces input').forEach((b) => { b.checked = picked.has(b.value); });
  $('#fade-at').textContent = fade === 1 ? 'hidden' : fade === 0 ? 'solid' : `${Math.round(fade * 100)}%`; $('#fade').disabled = $('#show-all').disabled = !some;
  $('#isolate summary').textContent = some ? `Isolate (${picked.size})` : 'Isolate';
  describe(); controls.minDistance = nearest(); moveKnife(); redoShadows();
  if (move && alone) { goTo(picked.size === 1 ? PIECES[[...picked][0]][2] : 'whole'); if (axis) faceCut(); }
}
const toggle = (id) => { if (!picked.delete(id)) picked.add(id); isolate(); };
const showAll = () => { const back = !!pieceBox; picked.clear(); isolate(); if (back) { goTo('whole'); if (axis) faceCut(); } };
$('#pieces').addEventListener('change', (e) => toggle(e.target.value));
$('#fade').addEventListener('input', () => isolate(false)); $('#fade').addEventListener('change', () => isolate());
$('#show-all').addEventListener('click', showAll);
const ray = new THREE.Raycaster();
renderer.domElement.addEventListener('dblclick', (e) => { // on a piece: pick it or drop it. On empty space: show everything.
  if (part >= 0) return;
  const r = renderer.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), camera);
  const hit = ray.intersectObjects([base, top], true).find((h) => h.object.isMesh && h.object.visible && h.object.userData.piece && !(axis && knife.distanceToPoint(h.point) < 0));
  if (hit) toggle(hit.object.userData.piece); else showAll();
});
let W0 = 0, H0 = 0;
function resize() {
  const w = stage.clientWidth, h = stage.clientHeight; if (w === W0 && h === H0) return;
  W0 = w; H0 = h; renderer.setSize(w, h); photo.size(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); if (part < 0) goTo(view, true); else if (solo.visible) fitPart();
}
let last = 0, busyUntil = 0; // full frame rate while someone is moving the view, 30 a second otherwise
for (const e of ['start', 'change']) controls.addEventListener(e, () => { busyUntil = performance.now() + 400; });
function frame(now) {
  requestAnimationFrame(frame);
  if (!fly && now > busyUntil && now - last < 30) return;
  const ms = now - last, dt = Math.min(ms / 1000, 0.05); last = now; if (!still) devices.run(dt); resize();
  if (fly) { const k = 1 - Math.exp(-dt * 5); orbit(k); if (camera.position.distanceTo(fly.p) < 0.5) fly = null; }
  const below = camera.position.y < 0; table.visible = !below && (!pieceBox || part >= 0); under.intensity = below ? 3.4 : 0; // lights are dimmed, never removed: removing one rebuilds every surface
  showDevices(); tellDevices(now);
  controls.update(); photo.render(ms); layoutTags(W0, H0);
}
loadModel().then(() => { wired = chain(); applySlice(); devices.run(still ? 2 : 0.6); $('#status').remove(); requestAnimationFrame(frame); }, (err) => { console.error(err); $('#status').textContent = 'The 3D model did not load. Refresh the page to try again.'; });
