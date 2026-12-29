import { useEffect, useRef, type MutableRefObject } from 'react';
import { Application } from 'pixi.js';
import { cameraAt } from '../camera';
import { buildWorld, type World } from './world';

/**
 * WebGL (PixiJS v8) renderer for the schematic in film/scene.ts. If it cannot start,
 * `onFail` lets the app fall back to the SVG renderer.
 */
export function PixiFilm({ cameraT, onFail }: { cameraT: MutableRefObject<number>; onFail: () => void }) {
  const host = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = host.current;
    if (!el) return;
    let disposed = false;
    let app: Application | null = null;
    let world: World | null = null;

    (async () => {
      try {
        // make sure the fonts used by Pixi text are ready before drawing
        await Promise.race([
          Promise.all([
            document.fonts.load('600 12px "IBM Plex Mono"'),
            document.fonts.load('700 18px Archivo'),
          ]),
          new Promise((r) => setTimeout(r, 1800)),
        ]).catch(() => undefined);

        const a = new Application();
        await a.init({
          background: '#0b0e13',
          antialias: true,
          resolution: Math.min(2, window.devicePixelRatio || 1),
          autoDensity: true,
          resizeTo: el,
          preference: 'webgl',
          powerPreference: 'high-performance',
        });
        if (disposed) {
          a.destroy(true, { children: true });
          return;
        }
        app = a;
        el.appendChild(a.canvas);
        a.canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block';

        world = buildWorld();
        a.stage.addChild(world.root);

        let t = 0;
        let time = 0;
        a.ticker.add((tk) => {
          const dt = Math.min(0.1, tk.deltaMS / 1000);
          time += dt;
          t += (cameraT.current - t) * 0.14;
          if (Math.abs(cameraT.current - t) < 0.0005) t = cameraT.current;

          const W = a.screen.width;
          const H = a.screen.height;
          const cam = cameraAt(t, W < H);
          const h = cam.w * 0.5625; // keep the landscape vertical framing
          const s = H / h;
          world!.root.scale.set(s);
          world!.root.position.set(W / 2 - cam.x * s, H / 2 - cam.y * s);
          world!.update(t, time);
        });
        el.dataset.renderer = 'pixi';
      } catch (err) {
        console.warn('[film] PixiJS failed, using the SVG film:', err);
        if (!disposed) onFail();
      }
    })();

    return () => {
      disposed = true;
      world?.destroy();
      app?.destroy(true, { children: true });
      app = null;
      world = null;
    };
  }, [cameraT, onFail]);

  return <div ref={host} className="film film--pixi" aria-label="Schematic of the DataCool loop: immersion tanks, heat exchanger, district heating" role="img" />;
}
