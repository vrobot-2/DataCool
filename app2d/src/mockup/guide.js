// The build guide: puts the model in the state of one assembly step, flies the new parts in and marks them.
import * as THREE from 'three';
import { NEEDS, STEPS } from './steps.js';
import { flat, outline } from './studio.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z), NONE = [0, 0, 0];
const DIRS = { front: V(-0.4, 0.55, 1), right: V(0.6, 0.6, 1), back: V(0.45, 0.6, -1), rear: V(0, 0.6, -1), below: V(-0.2, -1.35, 0.85), under: V(-0.05, -1, 0.12), top: V(-0.25, 1.6, 0.9), straight: V(-0.12, 0.3, 1) };
const ease = (k) => 1 - (1 - k) ** 3, MARK = new THREE.Color('#ff9a3c'), INK = new THREE.Color('#23272c');

// Where a camera must stand to see the whole box from `dir`. pad: pixels at the left and bottom covered by panels.
export function fit(camera, w, h, pad, box, dir) {
  const at = box.getCenter(V(0, 0, 0)), z = dir.clone().normalize(), x = V(0, 1, 0).cross(z).normalize(), y = z.clone().cross(x), c = V(0, 0, 0);
  const ty = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), tx = ty * w / h * (w - pad.l) / w, tall = ty * (h - pad.b) / h; let far = 0;
  for (let i = 0; i < 8; i++) { c.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(at); far = Math.max(far, Math.abs(c.dot(x)) / tx + c.dot(z), Math.abs(c.dot(y)) / tall + c.dot(z)); }
  return { p: z.multiplyScalar(far * 1.08).add(at), at };
}

// items: [{ o, home, inside, box, back }]: every mesh, its place, the way from room to group units, its box in the room.
export function makeGuide({ items, tubes, scene, renderer, table, knife, redoShadows }) {
  let at = -1, t = 0; const by = V(0, 0, 0), pics = new Map();
  const of = (v) => (typeof v === 'function' ? v(tubes()) : v), step = () => STEPS[at];
  const shown = (o) => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
  const place = (it, away, k, rest = NONE) => {
    by.set(rest[0] + away[0] * k, rest[1] + away[1] * k, rest[2] + away[2] * k).applyMatrix3(it.inside); it.o.position.copy(it.home).add(by); if (it.back && tubes() === 'bare') it.o.position.add(it.back);
  };
  const lines = (o) => { const l = o.userData.line ?? (o.userData.line = outline(o, knife) ?? null); return l; };
  function pose() {
    if (at < 0) return; const fresh = of(step().fresh);
    for (const it of items) {
      const i = fresh.findIndex(([re]) => re.test(it.o.name)), f = fresh[i]; it.o.visible = !!f || step().show.test(it.o.name); if (!it.o.visible) continue;
      place(it, f?.[1] ?? NONE, f ? 1 - ease(Math.min(1, Math.max(0, t - 0.4 - i * 0.55))) : 0, f?.[2]);
      const wire = it.o.userData.piece === 'wires', own = it.o.material.userData.own, ghost = !!step().ghost?.test(it.o.name); // wires keep their own colours: they matter here
      if (own) { const m = it.o.material; m.opacity = own.opacity * (ghost ? 0.3 : 1); m.transparent = own.transparent || ghost; m.depthWrite = own.depthWrite && !ghost; it.o.castShadow = own.shadow && !ghost; }
      const l = f && !wire ? lines(it.o) : it.o.userData.line; if (l) { l.visible = !wire && (!!f || !!flat.value); l.material.color.copy(f && !wire ? MARK : INK); l.material.opacity = f && !wire ? 1 : 0.75; }
      if (it.o.material.userData.fresh) it.o.material.userData.fresh.value = !f ? 0 : wire || it.o.geometry.type === 'PlaneGeometry' ? 0.45 : 1;
    }
    redoShadows();
  }
  function frameBox() { // around the parts that matter, both where the new ones start and where they end
    const s = step(), box = new THREE.Box3(), fresh = of(s.fresh);
    for (const it of items) {
      if (!shown(it.o)) continue; const f = fresh.find(([re]) => re.test(it.o.name)); if (!f && s.look && !s.look.test(it.o.name)) continue;
      box.union(it.box); if (f) box.union(it.box.clone().translate(by.set(...f[1]).multiplyScalar(0.8)));
    }
    return box;
  }
  function picture(id) { // a small picture of one part, drawn once in the flat look
    const key = id + tubes(); if (pics.has(key)) return pics.get(key);
    const [, re, from = 'front', times = 1] = NEEDS[id], W = 176 * times ** 0.5 | 0, H = 116, S = 2, keep = [], cam = new THREE.PerspectiveCamera(16, W / H, 10, 9000), box = new THREE.Box3();
    const was = [flat.value, scene.background, table.visible, renderer.getRenderTarget(), renderer.getClearColor(new THREE.Color()), renderer.getClearAlpha()];
    for (const { o, home, box: b } of items) {
      const l = o.userData.line; keep.push([o, o.visible, o.position.clone(), o.material, o.material.userData.fresh?.value, l?.visible, l?.material.color.clone()]);
      o.visible = re.test(o.name); if (!o.visible) continue; o.position.copy(home); box.union(b); if (o.material.userData.fresh) o.material.userData.fresh.value = 0; if (o.material.transmission !== undefined && o.material.userData.clear) o.material = CLEAR;
      const line = lines(o); if (line) { line.visible = true; line.material.color.copy(INK); }
    }
    Object.assign(cam.position, fit(cam, W, H, { l: 0, b: 0 }, box, DIRS[from]).p); cam.lookAt(box.getCenter(V(0, 0, 0))); cam.updateMatrixWorld();
    flat.value = 1; scene.background = null; table.visible = false; renderer.setClearColor(0, 0);
    const rt = new THREE.WebGLRenderTarget(W * S, H * S, { samples: 4, colorSpace: THREE.SRGBColorSpace }), px = new Uint8Array(W * H * S * S * 4);
    renderer.setRenderTarget(rt); renderer.clear(); renderer.render(scene, cam); renderer.readRenderTargetPixels(rt, 0, 0, W * S, H * S, px); rt.dispose();
    [flat.value, scene.background, table.visible] = was; renderer.setRenderTarget(was[3]); renderer.setClearColor(was[4], was[5]);
    for (const [o, visible, position, material, fresh, line, color] of keep) {
      o.visible = visible; o.position.copy(position); o.material = material; if (fresh !== undefined) material.userData.fresh.value = fresh;
      const l = o.userData.line; if (l) { l.visible = line ?? false; l.material.color.copy(color ?? INK); }
    }
    const c = document.createElement('canvas'); c.width = W * S; c.height = H * S; const g = c.getContext('2d'), data = g.createImageData(c.width, c.height), row = c.width * 4;
    for (let y = 0; y < c.height; y++) data.data.set(px.subarray((c.height - 1 - y) * row, (c.height - y) * row), y * row);
    g.putImageData(data, 0, 0); pics.set(key, c); redoShadows(); return c;
  }
  return {
    get on() { return at >= 0; }, get live() { return at < 0 || !!step().live; }, get moving() { return at >= 0 && t < 3; },
    go(i) { // the table goes under whatever is being put together
      at = i; t = 0; pose(); const seen = items.filter((it) => shown(it.o)); table.position.y = Math.min(...seen.filter((it) => !it.o.name.startsWith('Foot')).map((it) => it.box.min.y)) - 0.2;
    }, replay() { t = 0; pose(); }, pose,
    advance(dt, jump) { if (at < 0 || t >= 3) return; t += dt; if (jump) { const k = t; t = t > 1.2 ? 3 : 0; pose(); if (t === 0) t = k; } else pose(); }, // jump: no motion, just before and after
    frame: () => ({ box: frameBox(), dir: DIRS[step().from ?? 'front'] }),
    need: () => of(step().need).map(([id, n]) => ({ n, name: NEEDS[id][0], pic: picture(id) })), text: () => of(step().text),
    leave() { // everything back where it was; the caller then sets what is visible
      at = -1; table.position.y = -0.2; for (const it of items) { place(it, NONE, 0); it.o.visible = true; if (it.o.material.userData.fresh) it.o.material.userData.fresh.value = 0; const l = it.o.userData.line; if (l) { l.visible = !!flat.value; l.material.color.copy(INK); l.material.opacity = 0.75; } }
      redoShadows();
    },
  };
}
const CLEAR = new THREE.MeshBasicMaterial({ color: '#9cc3d6', transparent: true, opacity: 0.45, depthWrite: false });
