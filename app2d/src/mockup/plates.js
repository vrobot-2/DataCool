// The print plates: each one laid out on a 256 x 256 mm printer bed. The list is made by poc/plates.py.
import * as THREE from 'three';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js';
import { finish, outline } from './studio.js';

export const BED = 256, COLORS = { white: '#f3f4f5', grey: '#80868d' };
// Resolves to [] when there is no list, for example in the one-file page.
export async function loadPlates() {
  try { return globalThis.DATACOOL_PLATES ?? (globalThis.DATACOOL_MODEL ? [] : await (await fetch('/mockup/plates.json')).json()); } catch { return []; }
}
export function makeBed(partUrl) {
  const bed = new THREE.Group(), things = new THREE.Group(), files = new Map(); bed.visible = false; bed.add(things);
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'), S = 1024 / BED; g.fillStyle = '#34373c'; g.fillRect(0, 0, 1024, 1024);
  g.strokeStyle = '#4b4f56'; for (let i = 0; i <= BED; i += 16) { g.lineWidth = i % 64 ? 1 : 2.5; g.beginPath(); g.moveTo(i * S, 0); g.lineTo(i * S, 1024); g.moveTo(0, i * S); g.lineTo(1024, i * S); g.stroke(); }
  g.fillStyle = '#9aa1ab'; g.font = '600 26px Barlow, "Segoe UI", sans-serif'; g.fillText('256 × 256 mm', 14, 1010);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  const slab = new THREE.Mesh(new THREE.BoxGeometry(BED, 3, BED), new THREE.MeshStandardMaterial({ color: '#34373c', roughness: 0.8 })); slab.position.y = 1.4;
  const top = new THREE.Mesh(new THREE.PlaneGeometry(BED, BED), new THREE.MeshStandardMaterial({ map, roughness: 0.85 })); top.rotation.x = -Math.PI / 2; top.position.y = 3; slab.receiveShadow = top.receiveShadow = true; bed.add(slab, top);
  const shape = (file) => { // stands on the bed, with its middle at 0, 0
    if (!files.has(file)) files.set(file, new STLLoader().loadAsync(partUrl(file)).then((s) => { s.computeBoundingBox(); const { min, max } = s.boundingBox; s.translate(-(min.x + max.x) / 2, -(min.y + max.y) / 2, -min.z); s.computeBoundingBox(); return s; }, (e) => { files.delete(file); throw e; }));
    return files.get(file);
  };
  const paint = {}; let turn = 0;
  return {
    bed,
    async show(plate) { // false when another plate was asked for meanwhile
      const mine = ++turn; bed.visible = true; things.visible = false; const shapes = await Promise.all(plate.parts.map((p) => shape(p.file))); if (mine !== turn) return false;
      for (const o of things.children) for (const l of o.children) l.geometry.dispose(); things.clear(); const color = COLORS[plate.color] ?? plate.color; paint[color] ??= finish(new THREE.MeshPhysicalMaterial({ color, roughness: 0.56 }), { printed: true });
      plate.parts.forEach(({ x, y }, i) => { const o = new THREE.Mesh(shapes[i], paint[color]); o.rotation.x = -Math.PI / 2; o.position.set(x - BED / 2, 3.05, BED / 2 - y); o.castShadow = o.receiveShadow = true; things.add(o); });
      things.visible = true; return true;
    },
    lines(on) { for (const o of things.children) { const l = o.userData.line ??= on ? outline(o) : undefined; if (l) l.visible = on; } },
    hide() { turn++; bed.visible = false; },
    box: () => new THREE.Box3(V(-BED / 2, 0, -BED / 2), V(BED / 2, 60, BED / 2)),
  };
}
const V = (x, y, z) => new THREE.Vector3(x, y, z);
