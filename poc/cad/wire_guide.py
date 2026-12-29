"""Printable bending guide for the coil wire: a one-time tool, not part of the model.

    python wire_guide.py       writes stl/Wire_guide.stl, step/Wire_guide.step, renders/wire-guide*.png

Drawn flat: x along the runs, y across, z up. The wire lies on the plate. It starts at the stop on the right,
goes left, round bar 1 (bend 1), back to the right, round bar 2 (bend 2), and left again to the cut line.
"""
import math, os
import numpy as np
import build as B
from meshcheck import read_stl, manifold, pieces, overhangs

# ==== change these if the coil does not come out right ====
SPRING = 1.5     # degrees each bend is made too far, because the wire springs back. Runs spread apart: raise. Runs close up: lower
GAP = 0.25       # extra channel width over 3.0 mm wire
SPARE = 10       # extra wire to trim, mm
# ==== from the coil in build.py ====
WR, PITCH, SPAN, RUN1, RUN3 = 1.5, 7.8, 88.2, 93.1, 92.1    # wire radius, run spacing, bend centre to bend centre, bend centre to each end
RC, RF = PITCH / 2, PITCH / 2 - WR - .04                          # bend radius at the wire centre, radius of the formers
T, H = 2.4, 4.0                                             # plate, height of the bars above it
a = math.radians(SPRING); d = np.array([math.cos(a), -math.sin(a)]); n = np.array([math.sin(a), math.cos(a)])
C1 = np.array([0, RC]); C2 = C1 + 2 * RC * n + SPAN * d
arc = lambda c, r, t0, t1, k=24: [c + r * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(t0, t1, k + 1)]
q = math.pi / 2
def centre(over=True):
    """Wire centre line, as bent (over) or after it has sprung back."""
    s = a if over else 0; dd = np.array([math.cos(s), -math.sin(s)]); nn = np.array([math.sin(s), math.cos(s)]); c2 = C1 + 2 * RC * nn + SPAN * dd
    return [np.array([RUN1, 0])] + arc(C1, RC, 3 * q, q - s) + arc(c2, RC, -q - s, q) + [np.array([c2[0] - RUN3, c2[1] + RC])]
P = lambda l: '[' + ','.join(f'({x:.4f},{y:.4f})' for x, y in l) + ']'
FONT = {'S': '111100111001111', 'T': '111010010010010', 'A': '111101111101101', 'R': '110101110101101', 'C': '111100100100111', 'U': '101101101101111', '1': '010110010010111', '2': '111001111100111'}
def text(s, x, y, k=.9):
    return [f'box({k + .1},{k + .1},2,at=({x + (4 * i + c) * k:.3f},{y + (4 - r) * k:.3f},{T + .4}))' for i, ch in enumerate(s) for r in range(5) for c in range(3) if FONT[ch][3 * r + c] == '1']

def text_model():
    e2 = C1 + RC * n                                    # run 2 passes here, heading along d
    XB = 38                                                 # bar 2 starts here, so bend 1 only has to lift the wire over its far end
    end = 86
    b1 = arc(C1, RF, 3 * q, q - a) + [e2 - (WR + .3) * n + d * 4, e2 - (WR + .3) * n + d * end, np.array([end, RC - RF])]
    b2 = [e2 + (RC - RF) * n + d * XB] + arc(C2, RF, -q - a, q) + [np.array([XB, C2[1] + RF])]
    y3 = C2[1] + RC; w = centre()
    y0, y1 = -13, y3 + 12
    lift = [f'extrude2d({P([(-14, 0), (-3.4, 0), (-3.4, 7.8), (-14, 7.8)])},-1,{T + 1})', f'extrude2d({P([(C2[0] + 3.4, C2[1] - 3.9), (110, C2[1] - 3.9), (110, C2[1] + 3.9), (C2[0] + 3.4, C2[1] + 3.9)])},-1,{T + 1})']
    L = ['units("mm")', f'_g = extrude2d({P([(-9, y0), (RUN1 + 9, y0), (RUN1 + 9, y1), (-9, y1)])},0,{T})',
         f'_g = _g | cut([{", ".join(lift)}])',
         f'_b2 = extrude2d({P(b2)},{T - .6},{T + H + .1:.2f})',
         f'_g = _g | add(_b2) | add(extrude2d({P(b1)},{T - .5},{T + H}))',
         f'_g = _g | add([box({RUN1 - 8:.3f},3,{H + .5},at=({(RUN1 + 8) / 2:.3f},{-WR - GAP - 1.5:.3f},{T + H / 2 - .25})), box(3,{2 * WR + GAP + 3:.3f},{H + .5},at=({RUN1 + 1.6},{-1.5 - GAP / 2:.3f},{T + H / 2 - .25}))])',
         f'_m = [box(0.8,{y1 - y3 - 2.5:.3f},2,at=({C2[0] - RUN3:.3f},{(y1 + y3 + 2.5) / 2:.3f},{T + .4}))]',
         f'_g = _g | cut(_m + [{", ".join(text("START", RUN1 - 17, -11.5) + text("1", -5.5, 13) + text("2", C2[0] + 3, C2[1] + 9) + text("CUT", C2[0] - RUN3 + 2, y3 + 5))}])',
         'Wire_guide = _g | mat("guide", color=(0.94,0.55,0.2), roughness=0.7)',
         f'Coil_wire = tube([{", ".join(f"({x:.3f},{y:.3f},{T + WR + .01:.3f})" for x, y in w)}], r={WR}, segs=24) | mat("copper", color=(0.78,0.48,0.27), metallic=0.9, roughness=0.3) | smooth(50)']
    return '\n'.join(L) + '\n', w

if __name__ == '__main__':
    j = lambda *p: os.path.join(B.HERE, *p); src, w = text_model()
    ln = sum(np.linalg.norm(q - p) for p, q in zip(w, w[1:]))
    # sprung-back wire against the coil in the model: same points, coil corner x -106, h 49.15
    f = centre(False); print('wire length in the coil', round(ln, 1), 'mm; cut', math.ceil((ln + SPARE) / 5) * 5, 'mm; inside bend radius', round(RC - WR, 2), '; runs after spring back at y', round(f[0][1], 2), round(f[len(f) // 2][1], 2), round(f[-1][1], 2), '; ends x', round(f[0][0] - 102.1, 1), round(f[-1][0] - 102.1, 1))
    chk = f'''
assert clearance(Coil_wire, Wire_guide) >= 0, "wire lies in the guide"
assert slide_clear(Coil_wire, Wire_guide, dir=(0,0,1), dist=15) >= 0, "coil lifts straight out"
_thick = tube([({RUN1 - .1},{-GAP / 2 + .01},{T + 1.57}),(-150,{-GAP / 2 + .01},{T + 1.57})], r=1.55, segs=24)
assert clearance(_thick, Wire_guide) >= 0, "straight 3.1 mm wire fits the first channel and points out to the left"
assert slide_clear(_thick, Wire_guide, dir=(0,0,1), dist=15) >= 0, "and drops in from above"
assert slide_clear(Coil_wire, Wire_guide, dir=(1,0,0), dist=1) < 0, "control: the stop and bar 1 hold the start"
'''
    B.sculta(src + chk)
    del_ = '\ndel("Coil_wire")\n'
    r = B.sculta(src + del_, '--out', j('stl', 'Wire_guide.stl')); B.sculta(src + del_, '--out', j('step', 'Wire_guide.step'))
    B.sculta(src + '\ndel("Wire_guide")\n', '--out', j('guide-wire.stl'))   # the bent wire, only for the picture on the site
    v = read_stl(j('stl', 'Wire_guide.stl')); vol = r['parts']['Wire_guide']['volume']
    print('guide', np.ptp(v.reshape(-1, 3), 0).round(1).tolist(), 'mm;', round(vol / 1000 * 1.24, 1), 'g solid; watertight', manifold(v), '; bodies', pieces(v), '; undersides', overhangs(v))
    for view in ('iso', 'top'): B.sculta(src, '--scene', '--render', j('renders', 'wire-guide' + ('' if view == 'iso' else '-top') + '.png'), '--view', view, '--size', '1600')
    B.sculta(src + del_, '--scene', '--render', j('renders', 'wire-guide-empty.png'), '--view', 'iso', '--size', '1600')
