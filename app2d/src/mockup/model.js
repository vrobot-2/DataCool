// DataCool tabletop mock-up viewer. Shows the CAD model from poc/cad (Sculta), in millimetres, Y up, +Z is the front.
// After changing the CAD, run `node poc/build.mjs`: it copies the new model here and repacks poc/mockup.html.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { mergeVertices, toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js';
import { startDevices } from './devices.js';
import { fit, makeGuide } from './guide.js';
import { BED, loadPlates, makeBed } from './plates.js';
import { PARTS, cost, forClearTubes, link, total } from './shop.js';
import { STEPS } from './steps.js';
import { clearTube, flat, frosted, glowing, finish, lightStudio, makeCamera, matrixGlow, outline, slicing, unoFace, wallGlow } from './studio.js';

const MODEL_URL = globalThis.DATACOOL_MODEL ?? '/mockup/datacool-model.glb'; // poc/mockup.html carries its own copy
const $ = (s) => document.querySelector(s);
const V = (x, y, z) => new THREE.Vector3(x, y, z);

// ---------- positions in the CAD model ----------
const FRONT = 55, DECK_Y = 40, TUBE_X = 30, TUBE_Z = -14, HOT_Y = 93, COLD_Y = 65; // TUBE_X is the middle of the tubes
const PITCH = 1000 / 60; // 60 LEDs per metre

const PRINTED = [ // STL file, name, how many to print, what it does, colour here, only with these tubes, note in the list
  ['Base_shell', 'Base', 1, 'white PLA; holds the Arduino, displays and top part', '#f3f4f5'],
  ['Tank', 'Data center tank', 1, 'grey PLA; its foot pushes into the base', '#80868d'],
  ['Cooler', 'Outdoor cooler', 1, 'grey PLA; its foot pushes into the base', '#80868d'],
  ['Tube_sleeve', 'Tube sleeve', 2, 'white PLA, standing on end; frosts the tube lights and holds the LED strip', '#f3f4f5', 'clear'],
  ['Light_tube', 'Printed tube', 2, 'white PLA, standing on end; replaces the clear tube and its sleeve', '#f3f4f5', 'printed'],
  ['Panel_tank', 'Tank back panel', 1, 'grey PLA, lying flat; pinches the fins at the back of the tank', '#80868d'],
  ['Panel_cooler', 'Cooler back panel', 1, 'grey PLA, lying flat; pinches the fin at the back of the cooler', '#80868d'],
  ['Bottom_plate', 'Bottom plate', 1, 'white PLA, lying flat; clicks into the base from below', '#f3f4f5'],
  ['Grip_cover', 'Coil clip cover', 4, 'grey PLA, front on the bed; snaps over a coil clip and hides it', '#80868d'],
  ['Joint_cover', 'Tube joint cover', 2, 'grey PLA, lying flat; goes loosely over both tubes, then presses into the wall and hides where they snap in', '#80868d'],
  ['Stand', 'Side stand', 1, 'white PLA, lying on its side; holds the card with the QR code', '#f3f4f5'],
  ['Wire_guide', 'Wire bending guide (tool)', 1, 'any colour; bends the copper wire, shown in place but not printed', '#d98a3d'],
  ['Dial_nut_print', 'Dial nut, 3 trial sizes', 1, 'only needed if your potentiometer came without a nut; holes of 6.7, 6.8 and 6.9 mm, marked with 1, 2 and 3 notches: use the one that grips the thread', '#80868d', undefined, 'only if yours came without a nut'],
];
const PINS = [
  ['D2, D3', 'Chip display'], ['D4, D5', 'Water display'], ['D6, through the resistor', 'All 20 LEDs, one chain'],
  ['5V', 'LED strip'], ['IOREF', 'Chip display power'], ['ICSP pin 2', 'Water display power'], ['A5, with D8 and D7', 'Load dial: middle pin, and its two ends'], ['Three GND pins', 'One each for the strip and displays'],
];
$('#parts').innerHTML = PARTS.map(([a, b, n, id, price]) => `<tr${forClearTubes(a) ? ' data-tubes-only="clear bare"' : ''}><td><a href="${link(id)}" target="_blank" rel="noopener noreferrer">${a}</a><small>${b}</small></td><td>${n}<small>${cost(price)}</small></td></tr>`).join('');
$('#pins').innerHTML = PINS.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('');

$('#printed').innerHTML = PRINTED.map(([, name, n, , , only, note], i) => `<li${only ? ` data-tubes-only="${only}"` : ''}><button data-part="${i}" aria-pressed="false"><b>${name}${note ? `<small>${note}</small>` : ''}</b><span>${n}</span></button></li>`).join('');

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
// The one-piece paper sticker: the front, then a fold onto the top. poc/labels.mjs draws it for both this and the print sheet.
const STICKER = { w: 239, top: 31, h: 70.5 }; // mm; its first 31 mm lie on top of the base
async function putServers() { // the printed strips on the four server fronts
  const img = new Image(); img.src = globalThis.DATACOOL_SERVERS ?? '/mockup/servers.svg'; await img.decode();
  [-103, -73, -43, -13].forEach((x, n) => {
    const c = document.createElement('canvas'); c.width = 232; c.height = 1608; c.getContext('2d').drawImage(img, -n * 240, 0, 960, 1608);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16;
    const o = new THREE.Mesh(new THREE.PlaneGeometry(5.8, 40.2), finish(new THREE.MeshStandardMaterial({ map: t, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0.25, roughness: 0.6 })));
    o.name = 'Server_strip'; o.receiveShadow = true; o.userData.piece = 'scene'; o.position.set(x - 3.4, DECK_Y + 25.55, 18.9); top.add(o);
  });
}
async function putCard() { // the card on the side stand; same place as face() in poc/cad/src/3c_stand.sculta
  const img = new Image(); img.src = globalThis.DATACOOL_CARD ?? '/mockup/card.svg'; await img.decode();
  const c = document.createElement('canvas'); c.width = 74 * 18; c.height = 90 * 18; c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(74, 90), finish(new THREE.MeshStandardMaterial({ map: t, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0.16, roughness: 0.85 })));
  const a = Math.PI / 10, s = 50, q = -0.04; o.name = 'Stand_card'; o.receiveShadow = true; o.userData.piece = 'stand'; o.rotation.x = -a;
  o.position.set(176, 7 + 7 * Math.sin(a) + s * Math.cos(a) + q * Math.sin(a), 52 - (7 - 7 * Math.cos(a) + s * Math.sin(a) - q * Math.cos(a))); base.add(o);
}
async function putSticker() {
  const img = new Image(); img.src = globalThis.DATACOOL_STICKER ?? '/mockup/sticker.svg'; await img.decode();
  const { w, top: fold, h } = STICKER, S = Math.min(16, renderer.capabilities.maxTextureSize / w);
  for (const [y0, y1] of [[0, fold], [fold, h]]) {
    const c = document.createElement('canvas'); c.width = Math.floor(w * S); c.height = Math.floor((y1 - y0) * S); c.getContext('2d').drawImage(img, 0, -y0 * S, w * S, h * S);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16;
    const m = finish(new THREE.MeshStandardMaterial({ map: t, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0.16, alphaTest: 0.5, roughness: 0.85, polygonOffset: true, polygonOffsetFactor: -2 })); m.side = THREE.FrontSide;
    const o = new THREE.Mesh(new THREE.PlaneGeometry(w, y1 - y0), m); o.name = y0 ? 'Sticker_front' : 'Sticker_top'; o.receiveShadow = true; o.userData.piece = 'base'; base.add(o);
    if (y0) o.position.set(0, DECK_Y - (y1 - y0) / 2, FRONT + 0.15); else { o.rotation.x = -Math.PI / 2; o.position.set(0, DECK_Y + 0.1, FRONT - fold / 2); }
  }
}

// ================= CAD MODEL =================
const LOOK = { // colour, roughness, metalness, clear coat
  base: ['#f3f4f5', 0.55], white: ['#80868d', 0.58], // 'white' is the CAD's old name for the top part, now printed grey
  red: ['#b3261a', 0.8], chip: ['#131416', 0.42], strip: ['#17181a', 0.6], resistor: ['#c9ab7c', 0.5],
  steel: ['#c4c8cc', 0.28, 1], gold: ['#d8ac52', 0.28, 1], copper: ['#c4703a', 0.24, 1], wire_bare: ['#d5d8dc', 0.3, 1],
  dial: ['#2a2d31', 0.32, 1], mark: ['#f4f5f6', 0.5],
  pcb_blue: ['#0f3a78', 0.45, 0, 0.7], pcb_teal: ['#04505c', 0.45, 0, 0.7], wire_red: ['#b5211a', 0.42], wire_black: ['#101113', 0.42], wire_green: ['#1c8a45', 0.42], wire_yellow: ['#dba916', 0.42],
};
const leds = { led_red: [], led_blue: [], glow: [], led_tank: [] }; // glow: the light dots seen on the tank wall

const sleeves = [], bought = new THREE.Group(), sleeved = new THREE.Group(), printed = new THREE.Group(), covers = new THREE.Group(); // covers: back panels and bottom plate; the two kinds of tubes: clear with a sleeve, or all printed
function dress(o) {
  const kind = o.material.name, printed = kind === 'base' || kind === 'white';
  o.castShadow = o.receiveShadow = true;
  if (kind === 'clear') { o.material = clearTube(); o.material.userData.clear = true; clears.push(o); o.castShadow = o.receiveShadow = false; return; }
  if (kind === 'frost') { o.castShadow = false; sleeves.push(o); return; } // dressed once the LEDs are known
  if (kind in leds) {
    if (o.name.startsWith('Glow')) { const g = wallGlow(o); top.add(g); o.removeFromParent(); leds.glow.push({ name: o.name, c: g.material.color, gain: 0.8 }); return; }
    o.castShadow = false; o.material = finish(new THREE.MeshStandardMaterial({ color: '#d9d8d0', roughness: 0.35, emissive: '#000' }));
    leds[kind].push({ name: o.name, c: o.material.emissive, gain: 9 }); return;
  }
  const [color, rough = 0.6, metal = 0, coat = 0] = LOOK[kind] ?? [o.material.color], m = new THREE.MeshPhysicalMaterial({ roughness: rough, metalness: metal, clearcoat: coat, clearcoatRoughness: 0.2 });
  m.color.set(color); m.name = kind; o.material = finish(m, { printed });
}

async function loadModel() {
  const [{ scene: cad }, tube] = await Promise.all([new GLTFLoader().loadAsync(MODEL_URL), new STLLoader().loadAsync(partUrl('Light_tube'))]);
  cad.scale.setScalar(1000); cad.updateMatrixWorld(true); // the file is in metres
  const meshes = []; cad.traverse((o) => { if (o.isMesh) meshes.push(o); });
  for (const [name, group] of [['Base', base], ['Deck', top]]) {
    const node = cad.getObjectByName(name); if (!node) throw new Error(`${name} is missing from the CAD file`);
    group.attach(node);
  }
  for (const o of meshes) o.userData.piece = pieceOf(o.name); // dress() gives each its own material, so one piece can fade alone
  meshes.forEach(dress); const print = unoFace(); print.name = 'Uno_print'; dotGlow.name = 'Uno_dots'; base.add(print, dotGlow); await putSticker(); await putServers(); await putCard();
  for (const list of Object.values(leds)) list.sort((a, b) => a.name.localeCompare(b.name));
  const frost = (color) => frosted(leds[`led_${color}`].map((l) => l.c), [0, 1, 2, 3].map((i) => TUBE_X + (i - 1.5) * PITCH), TUBE_Z);
  for (const o of sleeves) o.material = frost(o.name.replace('Sleeve_', ''));
  scene.add(covers); for (const o of meshes) if (o.userData.piece === 'covers') covers.attach(o);
  top.add(bought, sleeved, printed); for (const o of meshes) if (/^(Tube|Sleeve)_/.test(o.name)) (o.name[0] === 'T' ? bought : sleeved).attach(o);
  tube.center(); tube.applyMatrix4(new THREE.Matrix4().set(0, 0, -1, 0, 1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 0, 1)); // from standing on the printer to lying in the model
  const shape = toCreasedNormals(tube, 0.5);
  for (const [color, y] of [['red', HOT_Y], ['blue', COLD_Y]]) {
    const o = new THREE.Mesh(shape, frost(color)); o.name = `Tube_printed_${color}`; o.position.set(TUBE_X, y, TUBE_Z); o.castShadow = o.receiveShadow = true; o.userData.piece = 'tubes'; printed.add(o);
  }
  putDial(); rememberHomes(); kitItems.push(...homes); pickTubes(tubes); setLoad(devices.load);
  try { if (localStorage.getItem('look') === 'flat') setLook('flat'); } catch { /* storage is off */ }
  isolate(false);
  for (const side of ['L', 'R']) base.getObjectByName(`Display_digits_${side}`).removeFromParent(); // the page draws live digits
}

// ---------- pieces that can be isolated ----------
const PIECES = { // id: [name in the menu, node names, best view]
  base: ['Base', /^Base_shell/, 'whole'], scene: ['Data center tank', /^(Tank|Glow)/, 'whole'], cooler: ['Outdoor cooler', /^Cooler/, 'whole'], stand: ['Side stand', /^Stand/, 'whole'], covers: ['Back panels, bottom plate, clip and joint covers', /^(Panel_|Bottom_plate|Grip_cover|Joint_cover)/, 'whole'], coil: ['Coil', /^Condenser/, 'whole'],
  tubes: ['Tubes', /^Tube_/, 'whole'], sleeves: ['Frosting sleeves', /^Sleeve_/, 'whole'], lights: ['Light strips', /^(LED|Strip)_/, 'whole'], uno: ['Arduino Uno R4', /^Uno_/, 'inside'],
  wires: ['Wires, plugs and resistor', /^(Display_[LR]_|Lead|Link|Data|Plug|Resistor|Dial_(high|low|wiper))/, 'inside'], dial: ['Load dial', /^Dial_/, 'whole'], displays: ['Displays', /^Display_/, 'front'], // wires first: their names also start with Display
};
const pieceOf = (name) => Object.keys(PIECES).find((id) => PIECES[id][1].test(name));
$('#pieces').innerHTML = Object.entries(PIECES).map(([id, [name]]) => `<label><input type="checkbox" value="${id}"> ${name}</label>`).join('');

// ---------- simulated electronics ----------
const devices = startDevices(), dotGlow = matrixGlow(); // runs the real Arduino program; see devices.js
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
  const face = new THREE.Mesh(new THREE.PlaneGeometry(29.6, 13.8), finish(new THREE.MeshPhysicalMaterial({ map: dark.t, emissiveMap: lit.t, emissive: '#ffffff', emissiveIntensity: 1.7, roughness: 0.35 }))); face.name = `Display_lit_${'LR'[i]}`; face.position.set(x, 19, FRONT + 0.3); face.userData.piece = 'displays'; base.add(face);
  return { ...lit, v: '' };
});
function showDevices() {
  const off = guided === 'build' && !guide.live; // nothing is plugged in during the build
  [devices.chip, devices.water].forEach((d, i) => { const digits = off ? [0, 0, 0, 0] : d.digits, now = digits.join(); if (now !== displays[i].v) { displays[i].v = now; drawDigits(displays[i].c, digits, '#ff1808'); displays[i].t.needsUpdate = true; } });
  dotGlow.show(off ? devices.dots.map(() => 0) : devices.dots); const glow = devices.strip.rgb.map((rgb) => (off ? [0, 0, 0] : rgb));
  glow.forEach((rgb, i) => { for (const l of wired[i] ?? []) l.c.setRGB(rgb[0] / 255 * l.gain, rgb[1] / 255 * l.gain, rgb[2] / 255 * l.gain); });
  for (const [light, first, dir, y] of [[hotLight, 12, 1, HOT_Y], [coldLight, 16, -1, COLD_Y]]) { // light each tube throws on the plastic around it
    let sum = 0, x = 0; for (let i = 0; i < 4; i++) { const v = Math.max(...glow[first + i]) / 255; sum += v; x += v * (i - 1.5) * PITCH * dir; }
    light.intensity = tubeGlow && part < 0 && guided !== 'plates' && !apart ? sum * 420 : 0; light.position.set(TUBE_X + (sum ? x / sum : 0), y, TUBE_Z + 14);
  }
}
let told = 0;
function tellDevices(now) { // the numbers beside the model
  if (now - told < 250) return; told = now; const text = (d) => d.digits.map((v) => GLYPHS[v] ?? '').join('');
  $('#sim-chip').textContent = text(devices.chip) || 'off'; $('#sim-water').textContent = text(devices.water) || 'off'; $('#sim-ma').textContent = `${Math.round(devices.strip.mA)} mA`;
}
const GLYPHS = { 0x3F: '0', 0x06: '1', 0x5B: '2', 0x4F: '3', 0x66: '4', 0x6D: '5', 0x7D: '6', 0x07: '7', 0x7F: '8', 0x6F: '9', 0x63: '°', 0x39: 'C' };
// For people who asked for less motion the lights stand still: the Arduino runs ahead unseen, and then its picture is shown.
const SHOW = 8; let owed = 0; // seconds: past the start-up show; still to run
const restart = () => { devices.reset(); if (still) owed = SHOW; };
document.querySelectorAll('[data-replay]').forEach((b) => b.addEventListener('click', restart));

// ---------- realistic or flat ----------
function setLook(kind) {
  const on = kind === 'flat';
  if (on) { const solids = []; for (const g of [base, top, covers]) g.traverse((o) => { if (o.isMesh && !o.userData.line && !o.name.startsWith('Glow')) solids.push(o); }); for (const o of solids) o.userData.line = outline(o, knife); }
  photo.flat(on, table); stage.classList.toggle('flat', on);
  for (const o of clears) { o.material.transmission = on ? 0 : 1; o.material.transparent = on; o.material.opacity = on ? 0.22 : 1; delete o.material.userData.own; }
  document.querySelectorAll('[data-look]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.look === kind)); try { localStorage.setItem('look', kind); } catch { /* storage is off */ }
  isolate(false); bed.lines(on);
}
const clears = []; // the clear tubes
document.querySelectorAll('[data-look]').forEach((b) => b.addEventListener('click', () => setLook(b.dataset.look)));

// ---------- the load dial ----------
// Drag the knob, or use the slider beside the model. The simulated Arduino reads it, as it would the real one.
const dial = new THREE.Group(), TURN = THREE.MathUtils.degToRad(300);
function putDial() { // the knob and its mark turn together about the shaft
  const knob = base.getObjectByName('Dial_knob'), c = new THREE.Box3().setFromObject(knob).getCenter(new THREE.Vector3());
  dial.position.set(c.x, 0, c.z); base.add(dial); dial.attach(knob); dial.attach(base.getObjectByName('Dial_mark'));
}
function setLoad(k) {
  devices.load = THREE.MathUtils.clamp(k, 0, 1); dial.rotation.y = (0.5 - devices.load) * TURN; redoShadows();
  const pc = Math.round(devices.load * 100); $('#load').value = pc; $('#load-at').textContent = `${pc}%`; if (still) owed = Math.max(owed, 1);
}
$('#load').addEventListener('input', (e) => setLoad(e.target.value / 100));

// ---------- light from the LEDs ----------
const hotLight = new THREE.PointLight('#ff3018', 0, 70), coldLight = new THREE.PointLight('#2a50ff', 0, 70); scene.add(hotLight, coldLight);
let tubeGlow = true, tubes = 'clear'; try { const was = localStorage.getItem('tubes'); if (was === 'printed' || was === 'bare') tubes = was; } catch { /* storage is off */ }

// ================= LABELS =================
const LABELS = {
  out: [
    ['l', 'Boiling tank', 'chips heat the liquid', V(-111, 70, 20), top], ['l', 'Coil', 'turns vapour to liquid', V(-104, 104, 16), top], ['l', 'Load dial', 'drag it to turn', V(-114, 52, 43), base],
    ['c', 'Outdoor cooler', 'releases the heat', V(88, 118, 0), top],
    ['c', 'Water loop', 'red out, blue back', V(TUBE_X, HOT_Y + 8, TUBE_Z), top],
  ],
  tank: [
    ['l', '1. Servers heat up', 'they sit in the liquid', V(-108, 57, 20), top], ['l', '2. Liquid boils', 'rising light dots', V(-88, 69.7, 5), top],
    ['l', '3. Vapour meets coil', 'and turns to liquid', V(-104, 98, 16), top],
  ],
  apart: [ // the model pulled apart; these points move with their piece
    ['l', 'Light strips', 'slide into the tubes', V(-3, 93, -14), top, 'Strip_red'], ['l', 'Data center tank', 'printed in grey', V(-111, 80, 15), top, 'Tank'], ['l', 'Copper coil', 'pops into the grips', V(-107, 92, 16), top, 'Condenser_coil'],
    ['l', 'Displays', 'click into the base', V(-90, 19, 55), base, 'Display_board_L'], ['l', 'Bottom plate', 'clicks in from below', V(-112, 2, 50), base, 'Bottom_plate'],
    ['r', 'Sleeves', 'frost the light', V(69, 93, -14), top, 'Sleeve_red'], ['r', 'Tubes', 'press into the holders', V(69, 65, -14), top, 'Tube_blue'], ['r', 'Outdoor cooler', 'printed in grey', V(111, 90, 20), top, 'Cooler'],
    ['r', 'Base', 'printed in white', V(119, 25, 50), base, 'Base_shell'], ['r', 'Arduino Uno', 'clicks onto four pins', V(45, 30, -15), base, 'Uno_board'],
  ],
  in: [
    ['r', 'Arduino Uno R4 WiFi', 'runs everything', V(45, 30, -34), base], ['r', 'LED matrix', 'shows through the bottom window', V(33, 30, -8), base], ['l', 'Chip display', 'pins D2 and D3', V(-90, 19, 50), base],
    ['r', 'Water display', 'pins D4 and D5', V(90, 19, 50), base],
  ],
};
const svg = $('#lines'), NS = 'http://www.w3.org/2000/svg';
const tags = Object.entries(LABELS).flatMap(([set, list]) => list.map(([side, a, b, pos, parent, name]) => {
  const el = document.createElement('div'); el.className = `tag ${side}`; el.innerHTML = `<b>${a}</b><span>${b}</span>`; stage.append(el);
  const line = document.createElementNS(NS, 'line'), dot = document.createElementNS(NS, 'circle'); dot.setAttribute('r', 3); svg.append(line, dot);
  return { set, side, pos, home: pos.clone(), name, parent, el, line, dot, p: V(0, 0, 0) };
}));
function layoutTags(w, h) {
  const set = guided ? '' : apart ? (apart === 1 && !picked.size && part < 0 && $('#labels').checked && camera.position.y > 0 && view !== 'back' ? 'apart' : '') : picked.size || axis || part >= 0 || !$('#labels').checked || view === 'back' ? '' : camera.position.y < 0 ? (covers.visible ? '' : 'in') : view === 'tank' ? 'tank' : 'out';
  for (const t of tags) { const on = t.set === set && !(t.name === 'Sleeve_red' && !sleeved.visible) && !(t.name === 'Bottom_plate' && !covers.visible); t.on = on; t.el.hidden = !on; t.line.style.display = t.dot.style.display = on ? '' : 'none'; }
  for (const t of tags) if (t.set === set && t.side === 'c') {
    t.p.copy(t.pos).applyMatrix4(t.parent.matrixWorld).project(camera); const x = (t.p.x + 1) / 2 * w, y = (1 - t.p.y) / 2 * h;
    t.el.style.transform = `translate(${x - 75}px,${y - 100}px)`;
    for (const [k, v] of [['x1', x], ['y1', y - 44], ['x2', x], ['y2', y]]) t.line.setAttribute(k, v);
    t.dot.setAttribute('cx', x); t.dot.setAttribute('cy', y);
  }
  for (const side of ['l', 'r']) {
    const list = tags.filter((t) => t.on && t.side === side);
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

// ================= EXPLODE =================
// Slides the pieces apart, lifting everything off the bottom plate. How far each one goes, in mm: x, y, z.
const awayFor = (name, piece) => {
  if (name === 'Bottom_plate' || piece === 'stand') return V(0, 0, 0);
  if (name === 'Panel_tank') return V(0, 165, -80); if (name === 'Panel_cooler') return V(30, 165, -80);
  if (name.startsWith('Grip_cover')) return V(0, 165, 110); if (/^Dial_(knob|mark|nut)/.test(name)) return V(0, 130, 0); if (/^Dial_(pot|pins)/.test(name)) return V(0, 25, 0);
  if (name.startsWith('Joint_cover')) return V(0, 240, 0); if (/^(Strip|LED)_(red|blue)/.test(name)) return V(-95, 240, 0); if (/^(Strip|LED)_tank/.test(name)) return V(0, 165, -45);
  return { base: V(0, 100, 0), uno: V(0, 45, 0), displays: V(0, 100, 50), coil: V(0, 165, 60), cooler: V(30, 165, 0), tubes: V(0, 240, 0), sleeves: V(95, 240, 0) }[piece] ?? V(0, 165, 0);
};
const homes = []; let apart = 0, want = 0; // 0 together, 1 fully apart
function rememberHomes() {
  scene.updateMatrixWorld(true);
  for (const group of [base, top, covers]) group.traverse((o) => {
    if (!o.isMesh) return; const inside = new THREE.Matrix3().setFromMatrix4(o.parent.matrixWorld).invert(); // from the room's mm to the units of its group
    homes.push({ o, inside, box: new THREE.Box3().setFromObject(o), home: o.position.clone(), away: awayFor(o.name, o.userData.piece).applyMatrix3(inside), back: /^(Strip|LED)_(red|blue)/.test(o.name) ? V(0, 0, -2.45).applyMatrix3(inside) : null, hides: o.userData.piece === 'wires' || o.name.startsWith('Glow') });
  });
}
function spread() {
  const k = apart * apart * (3 - 2 * apart);
  for (const { o, home, away, back, hides } of homes) {
    o.position.copy(home).addScaledVector(away, k); if (back && tubes === 'bare') o.position.add(back); // with no sleeve the strip rests deeper in the tube
    if (hides) o.layers.set(apart ? 1 : 0); // wires can't stretch, so they are left out
  }
  for (const t of tags) if (t.name) t.pos.copy(t.home).addScaledVector(awayFor(t.name, pieceOf(t.name)), k);
  glowing.value = apart ? 0 : 1; redoShadows();
}
function explode(to, now) {
  if (part >= 0) closePart(); if (to && axis) { axis = ''; applySlice(); }
  want = to; if (now || still) { apart = to; spread(); isolate(false); }
  $('#explode').setAttribute('aria-pressed', to > 0); $('#apart').hidden = !to; $('#apart').value = to * 100;
}
$('#explode').addEventListener('click', () => { explode(want ? 0 : 1); goTo(view === 'inside' || view === 'tank' ? 'whole' : view); });
$('#apart').addEventListener('input', (e) => { want = apart = e.target.value / 100; spread(); }); $('#apart').addEventListener('change', () => { if (apart) isolate(false); else explode(0, true); });

// ================= VIEWS =================
const VIEWS = {
  whole: { dir: V(-0.12, 0.42, 1), at: V(46, 52, 0), r: 172 }, front: { dir: V(0, 0.04, 1), at: V(46, 58, 0), r: 195 },
  tank: { dir: V(0.05, 0.1, 1), at: V(-58, 76, 0), r: 72 },
  back: { dir: V(0.3, 0.35, -1), at: V(40, 52, 0), r: 175 }, inside: { dir: V(0, -1.5, 1), at: V(0, 20, 0), r: 140 }, // inside: from below, the base is open there
  window: { dir: V(0, -1, 0.1), at: V(0, 10, 0), r: 140 }, // the same with the bottom plate on: straight up, to see the light matrix through its window
};
const WHOLE = new THREE.Box3(V(-122, 0, -55), V(217, 118, 55)); // with the side stand
let view = 'whole', fly = null, pieceBox = null; // pieceBox: around the picked pieces when all others are hidden
const picked = new Set(); // isolated pieces; empty means show everything
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const showStand = () => { for (const { o } of homes) if (o.userData.piece === 'stand') o.visible = view !== 'inside' && (!picked.size || picked.has('stand') || $('#fade').value < 100); }; // from below it would only be in the way
let hadCovers = true; // the view from below starts without covers, to look inside; leaving it puts them back
function showCovers() {
  const on = guided === 'build' || (part < 0 && !guided && (picked.has('covers') || $('#covers').checked)); if (on !== covers.visible) { covers.visible = on; redoShadows(); }
}
$('#covers').addEventListener('change', () => { showCovers(); if (view === 'inside') goTo(view); });
function goTo(name, now) {
  if (part >= 0) { closePart(); now = true; }
  const box = $('#covers'); if (name === 'inside' && view !== 'inside') { hadCovers = box.checked; box.checked = false; } else if (view === 'inside' && name !== 'inside') box.checked ||= hadCovers;
  view = name; showCovers(); const ball = pieceBox?.getBoundingSphere(new THREE.Sphere()); let v = ball ? { dir: VIEWS[name].dir, at: ball.center, r: ball.radius * 0.85 } : want ? { dir: VIEWS[name].dir, at: V(40, 172, 0), r: 275 } : VIEWS[name];
  document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.view === name));
  if (name === 'inside' && !ball && !want && $('#covers').checked) v = VIEWS.window; showStand();
  const w = stage.clientWidth, side = w > 700 ? 330 : 0, half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect * (w - side) / w; // leave room for labels
  const p = v.dir.clone().normalize().multiplyScalar(Math.max(v.r / half, ball ? ball.radius * 2.6 : 230)).add(v.at);
  const all = !ball && !want && v.dir !== VIEWS.tank.dir && name !== 'inside' && fit(camera, w, stage.clientHeight, Object.assign(padTo, { l: w > 760 ? 175 : 0, b: 60 }), WHOLE, v.dir); if (!all) padTo.l = padTo.b = 0; // the whole model, with room at the left for labels
  const end = all || { p, at: v.at }; if (now || still) { camera.position.copy(end.p); controls.target.copy(end.at); fly = null; Object.assign(pad, padTo); setPad(); } else fly = end;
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
const bentWire = new THREE.Mesh(new THREE.BufferGeometry(), finish(new THREE.MeshPhysicalMaterial({ color: LOOK.copper[0], roughness: LOOK.copper[1], metalness: 1 })));
bentWire.castShadow = bentWire.receiveShadow = true; solo.add(bentWire); // shows how the wire goes round the bending guide; it is not in the print file
const partUrl = (file) => globalThis.DATACOOL_PARTS?.[file] ?? `/mockup/parts/${file}.stl`;
const title = $('#title').textContent;
const subtitle = $('#showing').textContent;
const describe = () => { if (part < 0) $('#showing').textContent = picked.size ? `Isolated: ${[...picked].map((id) => PIECES[id][0]).join(', ')}.` : subtitle; };
let part = -1; // -1: the whole model
function markPart() {
  redoShadows(); const on = part >= 0; if (on) { pad.l = pad.b = padTo.l = padTo.b = 0; setPad(); } document.body.classList.toggle('solo', on); base.visible = top.visible = !on && guided !== 'plates'; solo.visible = false; showCovers();
  document.querySelectorAll('[data-part]').forEach((b) => b.setAttribute('aria-pressed', +b.dataset.part === part));
}
const nearest = () => (pieceBox ? Math.min(80, pieceBox.getSize(V(0, 0, 0)).length() * 0.6) : 80);
function closePart() { part = -1; markPart(); moveKnife(); $('#title').textContent = title; describe(); controls.minDistance = nearest(); }
const smoothed = (g) => { g.deleteAttribute('normal'); const m = mergeVertices(g, 0.001); m.computeVertexNormals(); return m; };
function fitPart() {
  const { min, max } = solo.geometry.boundingBox, size = max.clone().sub(min), r = size.length() / 2;
  const half = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.min(1, camera.aspect));
  controls.minDistance = r * 1.2; controls.target.set(0, size.z / 2, 0);
  camera.position.copy(V(-0.45, 0.75, 1).normalize().multiplyScalar(r / Math.sin(half) * 1.15)).add(controls.target); fly = null;
}
async function showPart(i) {
  if (guided) leave(true);
  const step = i < part ? -1 : 1; part = (i + PRINTED.length) % PRINTED.length; while ((PRINTED[part][5] ?? tubes) !== tubes) part = (part + step + PRINTED.length) % PRINTED.length; // skip the tubes not in use
  const [file, name, n, does, color] = PRINTED[part], mine = part; markPart();
  $('#title').textContent = name; $('#showing').textContent = 'Loading…';
  $('#get-part').href = partUrl(file); $('#get-part').download = `${file}.stl`;
  showStage(); openTab('print');
  let shape, wire; try { [shape, wire] = await Promise.all([file, ...(file === 'Wire_guide' ? ['Wire_guide_wire'] : [])].map((f) => new STLLoader().loadAsync(partUrl(f)))); } catch (err) { console.error(err); if (part === mine) $('#showing').textContent = 'This part did not load. Pick it again to retry.'; return; }
  if (part !== mine) return; // another part was picked meanwhile
  shape.computeBoundingBox(); const { min, max } = shape.boundingBox, move = [-(min.x + max.x) / 2, -(min.y + max.y) / 2, -min.z]; // moving the shape also changes min and max
  for (const g of [shape, wire]) g?.translate(...move); shape.computeBoundingBox();
  bentWire.visible = !!wire; if (wire) { bentWire.geometry.dispose(); bentWire.geometry = smoothed(wire); }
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
  for (const group of [base, top, covers, solo]) group.traverse((o) => {
    if (!o.material) return; const m = o.material, solid = o.isMesh && m.userData.cut && !own(o).transparent && o.geometry.type !== 'PlaneGeometry';
    if (solid) { m.userData.cut.value = o === solo || o.name === 'Tank' || o.name === 'Cooler' || o.name === 'Base_shell' ? CUT : m.color; m.shadowSide = axis ? THREE.DoubleSide : THREE.BackSide; }
    m.clippingPlanes = [knife]; m.clipShadows = true;
  });
  slicing.value = !!axis; if (!axis) knife.constant = 1e5; // far away: cuts nothing
  document.querySelectorAll('[data-axis]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.axis === axis));
  $('#cutter').hidden = !axis; $('#slicer').setAttribute('aria-pressed', !!axis); photo.slice(!!axis); moveKnife();
}
function faceCut() { // look at the cut surface
  if (!axis || (part >= 0 && !solo.visible)) return;
  const box = bounds(), ball = box.getBoundingSphere(new THREE.Sphere()), dir = AXES[axis].dir.clone(); if (flipped) dir[axis] *= -1;
  const half = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.min(1, camera.aspect));
  fly = { p: dir.normalize().multiplyScalar(ball.radius / Math.sin(half) * 1.1).add(ball.center), at: ball.center };
  if (still) { camera.position.copy(fly.p); controls.target.copy(fly.at); fly = null; }
}
document.querySelectorAll('[data-axis]').forEach((b) => b.addEventListener('click', () => pickAxis(b.dataset.axis)));
$('#slicer').addEventListener('click', () => { if (axis) { axis = ''; applySlice(); if (part >= 0) fitPart(); else goTo(view); } else pickAxis('x'); });
function pickAxis(a) { axis = a; flipped = false; if (axis && want) explode(0, true); applySlice(); faceCut(); document.querySelectorAll('[data-view]').forEach((v) => v.setAttribute('aria-pressed', false)); }
$('#cut').addEventListener('input', moveKnife);
$('#flip').addEventListener('click', () => { flipped = !flipped; moveKnife(); faceCut(); });

// ================= ISOLATE =================
function isolate(move = true) { // picked pieces stay solid, the rest fade by the slider
  const fade = $('#fade').value / 100, some = picked.size > 0, alone = some && fade === 1; pieceBox = alone ? new THREE.Box3() : null;
  for (const group of [base, top, covers]) group.traverse((o) => {
    if (o.userData.lines) { o.visible = !!flat.value; o.material.opacity = picked.size && fade > 0 && !picked.has(o.parent.userData.piece) ? 0.75 * (1 - fade) : 0.75; return; }
    if (!o.material) return; const m = o.material, was = own(o), ghost = some && !picked.has(o.userData.piece) && fade > 0;
    o.visible = !ghost || fade < 1;
    if (o.isMesh) { m.opacity = was.opacity * (ghost ? 1 - fade : 1); m.transparent = was.transparent || ghost; m.depthWrite = was.depthWrite && !ghost; o.castShadow = was.shadow && !ghost; }
    if (alone && o.visible && o.isMesh) pieceBox.expandByObject(o);
  });
  tubeGlow = !some || fade === 0 || picked.has('lights') || picked.has({ clear: 'sleeves', printed: 'tubes', bare: 'lights' }[tubes]);
  document.querySelectorAll('#pieces input').forEach((b) => { b.checked = picked.has(b.value); });
  $('#fade-at').textContent = fade === 1 ? 'hidden' : fade === 0 ? 'solid' : `${Math.round(fade * 100)}%`; $('#fade').disabled = $('#show-all').disabled = !some;
  $('#isolate summary').textContent = some ? `Isolate (${picked.size})` : 'Isolate';
  showCovers(); describe(); controls.minDistance = nearest(); moveKnife(); redoShadows();
  if (guided === 'build') guide.pose(); else showStand();
  if (move && alone) { goTo(picked.size === 1 ? PIECES[[...picked][0]][2] : 'whole'); if (axis) faceCut(); }
}
const toggle = (id) => { if (!picked.delete(id)) picked.add(id); isolate(); };
const showAll = () => { const back = !!pieceBox; picked.clear(); isolate(); if (back) { goTo('whole'); if (axis) faceCut(); } };
$('#pieces').addEventListener('change', (e) => toggle(e.target.value));
$('#fade').addEventListener('input', () => isolate(false)); $('#fade').addEventListener('change', () => isolate());
$('#show-all').addEventListener('click', showAll);
// ---------- clear or printed tubes ----------
function pickTubes(kind) {
  tubes = kind; sleeved.visible = kind === 'clear'; printed.visible = kind === 'printed'; bought.visible = !printed.visible; spread(); try { localStorage.setItem('tubes', kind); } catch { /* storage is off */ }
  document.querySelectorAll('[data-tubes]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.tubes === kind));
  document.querySelectorAll('[data-tubes-only]').forEach((o) => { o.hidden = !o.dataset.tubesOnly.split(' ').includes(kind); });
  $('#pieces [value=sleeves]').parentElement.hidden = !sleeved.visible; if (!sleeved.visible) picked.delete('sleeves');
  $('#total').textContent = total(kind);
  isolate(false); if (part >= 0 && (PRINTED[part][5] ?? kind) !== kind) showPart(Math.max(0, PRINTED.findIndex((p) => p[5] === kind)));
  if (guided === 'build') openStep(at);
}
document.querySelectorAll('[data-tubes]').forEach((b) => b.addEventListener('click', () => pickTubes(b.dataset.tubes)));
const ray = new THREE.Raycaster();
const aim = (e) => { const r = renderer.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), camera); };
const seen = (h) => h.object.isMesh && h.object.visible && h.object.parent.visible && h.object.userData.piece && !(axis && knife.distanceToPoint(h.point) < 0);
const onDial = (e) => { if (part >= 0 || (guided && !(guided === 'build' && guide.live))) return false; aim(e); return ray.intersectObject(dial, true).some(seen) && ray.intersectObjects([base, top, covers], true).find(seen)?.object.parent === dial; };
let turning = null; const face = renderer.domElement; // turning: where the drag on the knob is
face.addEventListener('pointerdown', (e) => { if (e.button || !e.isPrimary || !onDial(e)) return; controls.enabled = false; fly = null; turning = { x: e.clientX, y: e.clientY }; face.setPointerCapture(e.pointerId); face.style.cursor = 'grabbing'; }, true); // before the camera controls see it
face.addEventListener('pointermove', (e) => {
  if (!turning) { if (!e.buttons && e.pointerType === 'mouse') face.style.cursor = onDial(e) ? 'grab' : ''; return; }
  setLoad(devices.load + (e.clientX - turning.x - e.clientY + turning.y) / 200); turning = { x: e.clientX, y: e.clientY }; busyUntil = performance.now() + 400;
}, true);
for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) face.addEventListener(ev, () => { if (turning) { turning = null; controls.enabled = true; face.style.cursor = ''; } });
renderer.domElement.addEventListener('dblclick', (e) => { // on a piece: pick it or drop it. On empty space: show everything.
  if (part >= 0 || guided) return;
  aim(e); const hit = ray.intersectObjects([base, top, covers], true).find(seen);
  if (hit) toggle(hit.object.userData.piece); else showAll();
});
// ================= BUILD GUIDE AND PRINT PLATES =================
// Both take over the 3D view, with a card beside the model and Previous/Next below. Leaving puts everything back.
let ready = false, guided = '', at = 0, kept = null, plates = []; // guided: '', 'build' or 'plates'; at: which step or plate; kept: what to go back to
const bed = makeBed(partUrl); scene.add(bed.bed);
const kit = new THREE.Group(), kitItems = []; kit.visible = false; scene.add(kit); // things only the guide shows: rubber feet, the bending guide and its wire
const guide = makeGuide({ items: kitItems, tubes: () => tubes, scene, renderer, table, knife, redoShadows }); // the model's own meshes are added when it has loaded
const showStage = () => stage.scrollIntoView({ block: 'nearest' });
function addKit(name, geometry, look, place) {
  const [color, roughness, metalness = 0] = look, o = new THREE.Mesh(geometry, finish(new THREE.MeshPhysicalMaterial({ color, roughness, metalness }))); o.name = name; o.castShadow = o.receiveShadow = true; place(o); kit.add(o); o.visible = false;
  kitItems.push({ o, inside: new THREE.Matrix3(), home: o.position.clone(), box: new THREE.Box3().setFromObject(o) });
}
[[-104, -42], [104, -42], [-104, 42], [104, 42]].forEach(([x, z], i) => addKit(`Foot_${i + 1}`, new THREE.CylinderGeometry(5.6, 6.35, 2.5, 40), ['#1d1e20', 0.8], (o) => o.position.set(x, -0.7, z)));
let guideParts = null; // the bending guide's files, fetched when the build starts
const loadGuideParts = () => guideParts ??= Promise.all(['Wire_guide', 'Wire_guide_wire'].map((f) => new STLLoader().loadAsync(partUrl(f)))).then(([tool, wire]) => {
  tool.computeBoundingBox(); const { min, max } = tool.boundingBox, move = [-(min.x + max.x) / 2, -(min.y + max.y) / 2, -min.z]; tool.translate(...move); wire.translate(...move);
  const lie = (o) => { o.rotation.x = -Math.PI / 2; }; addKit('Guide', tool, ['#d98a3d', 0.56], lie); addKit('Guide_wire', smoothed(wire), LOOK.copper, lie);
}).catch((err) => { guideParts = null; console.error(err); });

$('#steps').innerHTML = STEPS.map((s, i) => `<li><button data-step="${i}"><span>${i + 1}</span>${s.title}</button></li>`).join('');
const inPart = (file) => PRINTED.find((p) => p[0] === file)?.[1] ?? file.replaceAll('_', ' ');
const hours = (min) => (min < 60 ? `${Math.round(min)} min` : `${Math.floor(min / 60)} h${Math.round(min % 60) ? ` ${Math.round(min % 60)} min` : ''}`);
const cells = (rows) => `<table>${rows.map((r, i) => `<tr>${r.map((c) => (i ? `<td>${c}</td>` : `<th scope="col">${c}</th>`)).join('')}</tr>`).join('')}</table>`;

function enter(kind) { // keep the view as it is now, then clear it for the guide
  if (guided === kind) return; if (guided) leave(true); if (part >= 0) { closePart(); goTo(view, true); }
  kept = { from: camera.position.clone(), to: controls.target.clone(), picked: [...picked], axis, flipped, cut: $('#cut').value, want, pad: { ...padTo } };
  axis = ''; applySlice(); if (want || apart) explode(0, true); picked.clear(); isolate(false);
  guided = kind; document.body.classList.add('guided'); document.querySelectorAll('details.menu').forEach((d) => { d.open = false; }); $('#card').hidden = false; $('#card').classList.toggle('plate', kind === 'plates');
  base.visible = top.visible = kind === 'build'; kit.visible = kind === 'build'; $('#replay').hidden = kind !== 'build'; $('#leave').textContent = kind === 'build' ? 'Exit build' : 'Whole model';
  $('#jump').innerHTML = (kind === 'build' ? STEPS.map((s) => s.title) : plates.map((p) => p.name)).map((t, i) => `<option value="${i}">${i + 1}. ${t}</option>`).join('');
  controls.minDistance = 60; showCovers(); openTab(kind === 'build' ? 'build' : 'print');
}
function leave(quick) { // quick: something else is about to use the view
  if (!guided) return; const k = kept, was = guided; guided = ''; kept = null; if (was === 'build') guide.leave(); bed.hide(); kit.visible = false;
  document.body.classList.remove('guided'); $('#card').hidden = true; base.visible = top.visible = true; mark();
  k.picked.forEach((id) => picked.add(id)); $('#cut').value = k.cut; if (k.want) explode(k.want, true); axis = k.axis; flipped = k.flipped; spread(); isolate(false); applySlice(); Object.assign(padTo, k.pad); if (quick) { Object.assign(pad, padTo); setPad(); }
  if (quick || still) { camera.position.copy(k.from); controls.target.copy(k.to); fly = null; } else fly = { p: k.from, at: k.to };
}
function mark() { document.querySelectorAll('#steps [data-step]').forEach((b) => { if (guided === 'build' && +b.dataset.step === at) { b.setAttribute('aria-current', 'step'); const list = $('aside'), r = b.getBoundingClientRect(), a = list.getBoundingClientRect(); if (r.bottom > a.bottom) list.scrollTop += r.bottom - a.bottom + 20; else if (r.top < a.top + 60) list.scrollTop -= a.top + 60 - r.top; } else b.removeAttribute('aria-current'); }); }
function fillCard(count, name, need, text) {
  $('#card-n').textContent = at + 1; $('#card-count').textContent = `${guided === 'build' ? 'Step' : 'Plate'} ${at + 1} of ${count}`; $('#card-title').textContent = name; $('#card-text').textContent = text;
  $('#card-bar').max = count; $('#card-bar').value = at + 1; $('#card-need').replaceChildren(...need); $('#jump').value = at; $('#prev-step').disabled = !at; $('#next-step').disabled = at === count - 1; $('#card').scrollTop = 0;
}
async function openStep(i) {
  if (!ready) return;
  enter('build'); at = THREE.MathUtils.clamp(i, 0, STEPS.length - 1); const mine = at, s = STEPS[at]; showStage();
  if (s.title === 'Bend the coil' && !kitItems.some((k) => k.o.name === 'Guide')) { await loadGuideParts(); if (guided !== 'build' || at !== mine) return; } else loadGuideParts();
  guide.go(at); if (s.live) restart();
  fillCard(STEPS.length, s.title, guide.need().map(({ n, name, pic }) => { const li = document.createElement('li'); li.className = pic.width > 400 ? 'wide' : ''; li.append(pic); li.insertAdjacentHTML('beforeend', `<b>${n}×</b> ${name}`); return li; }), guide.text());
  $('#card-tables').innerHTML = (s.tables ?? []).map(cells).join('') + (s.tables ? `<p style="margin-top:10px"><a href="${$('#wiring').href}" target="_blank" rel="noopener">Wiring diagram</a></p>` : ''); $('#card-get').hidden = true; mark(); frameCard();
}
async function openPlate(i) {
  if (!ready || !plates.length) return; enter('plates'); at = THREE.MathUtils.clamp(i, 0, plates.length - 1); const p = plates[at], n = new Map(); showStage(); for (const { file } of p.parts) n.set(file, (n.get(file) ?? 0) + 1);
  fillCard(plates.length, p.name, [...n].map(([file, k]) => { const li = document.createElement('li'); li.innerHTML = `<b>${k}×</b> ${inPart(file)}`; return li; }), `${p.color === 'grey' ? 'Grey' : 'White'} PLA${p.minutes ? `, about ${hours(p.minutes)}` : ''}${p.grams ? `, ${Math.round(p.grams)} g` : ''}.${p.note ? ` ${p.note}.`.replace('..', '.') : ''}`);
  $('#card-tables').innerHTML = ''; $('#card-get').hidden = !project; frameCard();
  try { if (await bed.show(p)) { bed.lines(!!flat.value); redoShadows(); } } catch (err) { console.error(err); if (guided === 'plates') $('#card-text').textContent = 'These parts did not load. Pick the plate again to retry.'; }
}
const go = (i) => (guided === 'plates' ? openPlate(i) : openStep(i));

// The card covers part of the view, so the picture is shifted to the free part beside or above it.
const pad = { l: 0, b: 0 }, padTo = { l: 0, b: 0 };
function setPad() { if (pad.l || pad.b) camera.setViewOffset(W0, H0, -pad.l / 2, pad.b / 2, W0, H0); else if (camera.view) camera.clearViewOffset(); }
function slidePad(ms) {
  if (Math.abs(pad.l - padTo.l) + Math.abs(pad.b - padTo.b) < 0.5) return; const k = still ? 1 : 1 - Math.exp(-Math.min(ms, 100) / 160);
  for (const e of ['l', 'b']) { pad[e] += (padTo[e] - pad[e]) * k; if (Math.abs(pad[e] - padTo[e]) < 0.5) pad[e] = padTo[e]; } setPad();
}
function frameCard(now) {
  if (!W0) return; const card = $('#card'), wide = innerWidth > 760, bar = H0 - $('#bar').offsetTop; if (!wide) card.style.bottom = `${bar + 8}px`; else card.style.bottom = '';
  Object.assign(padTo, wide ? { l: card.offsetLeft + card.offsetWidth, b: bar } : { l: 0, b: H0 - card.offsetTop }); if (now) { Object.assign(pad, padTo); setPad(); }
  const { box, dir } = guided === 'build' ? guide.frame() : { box: bed.box(), dir: V(-0.25, 1, 0.85) }, v = fit(camera, W0, H0, padTo, box, dir);
  if (now || still) { camera.position.copy(v.p); controls.target.copy(v.at); fly = null; } else fly = v;
}
document.querySelectorAll('[data-step]').forEach((b) => b.addEventListener('click', () => openStep(+b.dataset.step)));
$('#open-build').addEventListener('click', () => { openStep(0); $('#next-step').focus(); });
for (const b of [$('#open-plates'), $('[data-plate]')]) b.addEventListener('click', () => { openPlate(0); $('#next-step').focus(); });
$('#prev-step').addEventListener('click', () => go(at - 1)); $('#next-step').addEventListener('click', () => go(at + 1)); $('#jump').addEventListener('change', (e) => go(+e.target.value));
$('#replay').addEventListener('click', () => { guide.replay(); if (guide.live) restart(); }); $('#leave').addEventListener('click', () => { const back = guided === 'build' ? '#open-build' : '#open-plates'; leave(); $(back).focus(); });
addEventListener('keydown', (e) => {
  if (!guided || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('input,select,textarea,[role=tablist]')) return;
  const by = { ArrowRight: 1, ArrowLeft: -1 }[e.key], count = guided === 'build' ? STEPS.length : plates.length; if (by) { e.preventDefault(); if (at + by >= 0 && at + by < count) go(at + by); } else if (e.key === 'Escape') $('#leave').click();
});
const packed = !!globalThis.DATACOOL_MODEL, project = globalThis.DATACOOL_3MF ?? (packed ? '' : '/mockup/datacool-p2s.3mf'); // the one-file page may come without plates
loadPlates().then((list) => {
  plates = Array.isArray(list) ? list : []; const some = plates.length > 0; $('#open-plates').hidden = $('[data-plate]').hidden = !some; $('#get-project').hidden = !(project && some); for (const a of [$('#get-project'), $('#card-get')]) a.href = project;
  if (!some) return; const must = plates.filter((p) => !p.optional), sum = (k) => must.reduce((v, p) => v + (p[k] ?? 0), 0); $('#plates-sum').textContent = `${must.length} plates${sum('minutes') ? `, about ${hours(sum('minutes'))}` : ''}${sum('grams') ? ` and ${Math.round(sum('grams'))} g` : ''} in all${plates.length > must.length ? `, plus ${plates.length - must.length} optional` : ''}.`;
});

// ---------- tabs beside the model ----------
const tabs = [...document.querySelectorAll('[role=tab]')];
function openTab(id, focus) {
  if ($(`#${id}`).hidden) $('aside').scrollTop = 0;
  for (const t of tabs) { const on = t.getAttribute('aria-controls') === id; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; $(`#${t.getAttribute('aria-controls')}`).hidden = !on; if (on && focus) t.focus(); }
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => openTab(t.getAttribute('aria-controls')));
  t.addEventListener('keydown', (e) => { const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key]; if (to === undefined) return; e.preventDefault(); openTab(tabs[(to + tabs.length) % tabs.length].getAttribute('aria-controls'), true); });
});

let W0 = 0, H0 = 0;
function resize() {
  const w = stage.clientWidth, h = stage.clientHeight; if (w === W0 && h === H0) return;
  W0 = w; H0 = h; renderer.setSize(w, h); photo.size(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); if (guided) frameCard(true); else if (part < 0) goTo(view, true); else if (solo.visible) fitPart();
}
let last = 0, frames = 0, busyUntil = 0; // full frame rate while someone is moving the view, 30 a second otherwise
for (const e of ['start', 'change']) controls.addEventListener(e, () => { busyUntil = performance.now() + 400; });
function frame(now) {
  requestAnimationFrame(frame);
  if (!fly && !guide.moving && now > busyUntil && now - last < 30) return;
  const ms = now - last, dt = Math.min(ms / 1000, 0.05); last = now; if (still ? owed > 0 : ++frames > 3) devices.run(still ? 0.1 : dt); owed -= 0.1; resize(); slidePad(ms); guide.advance(Math.min(ms, 100) / 1000, still); // the first frames are slow, so the start-up show waits for them
  if (fly) { const k = 1 - Math.exp(-dt * 5); orbit(k); if (camera.position.distanceTo(fly.p) < 0.5) fly = null; }
  if (apart !== want) { apart = want > apart ? Math.min(want, apart + Math.min(ms, 250) / 1100) : Math.max(want, apart - Math.min(ms, 250) / 1100); spread(); if (apart === want) isolate(false); }
  const below = camera.position.y < 0; table.visible = !below && (!pieceBox || part >= 0 || !!guided); under.intensity = below ? 3.4 : 0; // lights are dimmed, never removed: removing one rebuilds every surface
  if (!still || owed <= 0 || (guided === 'build' && !guide.live)) { showDevices(); tellDevices(now); }
  controls.update(); photo.render(ms); layoutTags(W0, H0);
}
// Live edits: keep the camera where it was when the page reloads, and say what is being updated. Only in `bun run dev`.
function keepView() {
  if (!import.meta.hot) return;
  const was = JSON.parse(sessionStorage.getItem('live-view') ?? 'null'); sessionStorage.removeItem('live-view');
  if (was?.size === `${W0}x${H0}`) { goTo(was.view, true); camera.position.fromArray(was.from); controls.target.fromArray(was.to); }
}
if (import.meta.hot) {
  const note = document.createElement('p'); note.hidden = true; note.setAttribute('role', 'status'); stage.append(note);
  note.style.cssText = 'position:absolute;left:24px;top:80px;max-width:min(520px,80%);margin:0;padding:8px 13px;white-space:pre-wrap;background:var(--panel);border:1px solid var(--line);border-radius:6px';
  import.meta.hot.on('datacool:live', ({ text, bad }) => { note.hidden = false; note.textContent = text; note.style.borderColor = bad ? 'var(--accent)' : ''; });
  import.meta.hot.on('vite:beforeFullReload', () => { if (part < 0 && !guided && W0) sessionStorage.setItem('live-view', JSON.stringify({ size: `${W0}x${H0}`, view, from: camera.position.toArray(), to: controls.target.toArray() })); });
}
loadModel().then(() => { ready = true; wired = chain(); applySlice(); if (still) owed = SHOW; $('#status').remove(); requestAnimationFrame(frame); requestAnimationFrame(keepView); /* after the first frame, which sets the size and view */ }, (err) => { console.error(err); $('#status').textContent = 'The 3D model did not load. Refresh the page to try again.'; });
