# DataCool showcase

DataCool is two-phase immersion cooling: PFAS-free, low-GWP fluid blends in a sealed
vapour-recovery tank. `app2d/` is the site (run with `bun run dev`; it reloads when you save the page, the 3D design files in `poc/cad/src`, the sticker, the wiring diagram or the Arduino program). Its
front page is the 3D tabletop mock-up; the earlier scrolling story is kept at `app2d/story.html`
and opens at `/story.html` under `bun run dev`, but is not part of the build.

The mock-up is a printable model made with Sculta. `poc/cad/README.md` has print settings, the shopping list
and assembly steps; parts are in `poc/cad/stl/` and the cut list is `poc/cad/wiring.csv`. After changing the CAD,
run `node poc/build.mjs` to update the site's copy and the one-file version, `poc/mockup.html`.
`poc/print/datacool-p2s.3mf` is a Bambu Studio project with all parts on five plates for a P2S; `sim/.env/python.exe poc/plates.py` makes it again after a CAD change, checks it, and updates the plate list on the site.
`poc/CHECKLIST.md` is the build checklist. `node poc/labels.mjs` redraws the sticker and `node poc/wiring.mjs` the wiring diagram.

`app/` and the SolidCraft → Blender pipeline below still show the earlier direct-to-chip
heat-recovery concept and have not been converted.

## Where things are

| Path | What |
| --- | --- |
| `docs/production-plan.md` | **Authoritative** asset, pipeline and web contracts |
| `docs/solidcraft-blender.md` | SolidCraft → STEP → Blender fast path and traps |
| `docs/plan.md` | Story, phase/camera plan, perf budget |
| `docs/workstreams.md` | Current split of work and owners |
| `assets/rack/` | Server rack, cold plates, rear manifold |
| `assets/exchanger/` | Plate exchanger, split into frame / core / ports |
| `assets/district/` | 240 m city plot, plant, underground mains |
| `pipeline/` | Blender stitching, bake, GLB export, stills, encoding |
| `app/` | Vite + React + TS Spec Sheet site with R3F viewer |
| `site/variants.html` | The three UI directions (Spec Sheet is chosen) |
| `proof/` | Original single-piece exchanger proof and clay render |

## Run

```powershell
# model a piece (independent process, parallel-safe)
C:\Users\vivaa\Downloads\solidcraft\solidcraft-cli.exe run assets\rack\build_rack.json `
  --out assets\rack\rack.step --out assets\rack\rack.obj --save assets\rack\rack.sc --quality fine

# Blender pipeline
C:\Users\vivaa\Downloads\blender\blender.exe -b --factory-startup -P pipeline\assemble.py
C:\Users\vivaa\Downloads\blender\blender.exe -b --factory-startup -P pipeline\render_stills.py

# site
cd app
npm install
npm run dev
npm run build
```

## Rules

- mm in SolidCraft, metres in Blender/web. Z up, −Y front.
- Modeling uses separate `solidcraft-cli` processes; never the shared MCP session.
- STEP import needs `read_factory_settings` first, then
  `addon_enable("bl_ext.user_default.step_importer")`, then `import_scene.step`.
- The Spec Sheet is locked: Archivo + IBM Plex Mono, graphite base, bottom spec strip.
