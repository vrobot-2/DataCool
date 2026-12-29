"""DataCool printable model. Builds everything with Sculta (Node).

    python build.py            all: check, STEP, STL, GLB, wiring.csv, renders
    python build.py wires      only recompute wires and their clearances

Hand-written geometry: src/0..4*.sculta. This script writes src/5_wiring.sculta
(wires, LEDs, digits, beads, coil, snap keys) and wiring.csv, joins the files and runs Sculta.
Points here use the axes of model.js: x right, y up, z to the front, in mm.
"""
import csv, glob, json, math, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, 'tools', 'node_modules', 'sculta-3d', 'bin', 'sculta.mjs')
TMP = os.path.join(HERE, 'out')
P, LIFT, DH = 2.54, 10, 22      # LIFT and DH must match src/0_common.sculta
RGB = {'red': (.85, .22, .18), 'black': (.11, .12, .13), 'green': (.21, .66, .33), 'yellow': (.94, .76, .18), 'white': (.93, .94, .95),
       'blue': (.25, .44, .88), 'orange': (.94, .51, .19), 'purple': (.57, .35, .78), 'bare': (.79, .81, .83)}
wires = []


def path(pts, R):
    """Polyline with rounded corners: returns points, length, smallest bend radius."""
    pts = [np.array(p, float) for p in pts]
    out, rmin = [pts[0]], 1e9
    seg = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1:i + 2]
        u, v = (a - b) / seg[i - 1], (c - b) / seg[i]
        ang = math.acos(max(-1, min(1, float(u @ v))))
        turn = math.pi - ang
        if turn < .02: out.append(b); continue
        cap = min(seg[i - 1] - .8 if i == 1 else seg[i - 1] * .49, seg[i] - .8 if i == len(pts) - 2 else seg[i] * .49)
        t = min(R * math.tan(turn / 2), cap)
        r = t / math.tan(turn / 2); rmin = min(rmin, r)
        n = max(3, int(turn / .3) + 1)
        bis = (u + v) / np.linalg.norm(u + v); cen = b + bis * (r / math.sin(ang / 2))
        s, e = b + u * t - cen, b + v * t - cen
        for k in range(n + 1):
            f = k / n
            out.append(cen + (math.sin((1 - f) * turn) * s + math.sin(f * turn) * e) / math.sin(turn))
    out.append(pts[-1])
    keep = [out[0]]
    for p in out[1:]:
        if np.linalg.norm(p - keep[-1]) > .3: keep.append(p)
    if keep[-1] is not out[-1]: keep[-1] = out[-1]
    out = keep
    return out, sum(np.linalg.norm(b - a) for a, b in zip(out, out[1:])), rmin


def wire(name, net, a, b, color, awg, pts, R=4, od=1.4, side='Base', end=('dupont', 'dupont')):
    p, ln, r = path(pts, R)
    wires.append(dict(name=name, net=net, a=a, b=b, color=color, awg=awg, pts=p, len=ln, r=r, od=od, side=side, end=end))


# ---- shield pins: D2..D9, rows G V S ----
PX = {2: 56.94, 3: 54.4, 4: 49.42, 5: 46.88, 6: 44.34, 7: 41.8, 8: 36.92, 9: 34.38}
pin = lambda d, row: (-190.3 + PX[d], 37.25, -44 + 17.7 + 'GVS'.index(row) * P)
TOP = 40.6  # wires leave the plugs at this height

# displays: CLK, DIO, VCC, GND
FN, COL = ['CLK', 'DIO', 'VCC', 'GND'], ['yellow', 'green', 'red', 'black']
for tag, d in (('L', 2), ('R', 4)):
    for k, (dd, row) in enumerate([(d, 'S'), (d + 1, 'S'), (d, 'V'), (d, 'G')]):
        p = pin(dd, row); x, _, z = p; up = (x, TOP, z); yh = DH - 3.81 + (3 - k) * P
        if tag == 'L':
            xa, zl = -166.5 + 1.9 * k, 15 + 1.9 * k
            if k == 1: way = [up, (x, TOP, -17), (x, 33.5, -6), (x, 33.5, zl), (x, 7.75, zl)]
            else:
                xd = [-109, 0, -107.1, -105.2][k]
                way = [up, (-124, TOP, z), (-117, 30, z), (xd, 30, z), (xd, 7.75, z), (xd, 7.75, zl)]
            tail = [(xa, 7.75, zl), (xa, 7.75, 36), (-156.6, yh, 47.5), (-156.6, yh, 54.85)]
        else:
            zl = 30.6 + 1.9 * (3 - k)
            if k < 2: way = [up, (x, TOP, -17), (x, 33.5, -6), (x, 33.5, zl), (x, 7.75, zl)]
            else:
                zb, xd = [-28.6, -30.5][k - 2], [-101.4, -99.5][k - 2]
                way = [up, (-133.5 - 3.5 * (k - 2), TOP, zb), (-124, TOP, zb), (-117, 30, zb), (xd, 30, zb), (xd, 7.75, zb), (xd, 7.75, zl)]
            tail = [(100, 7.75, zl), (111, yh, zl), (119.4, yh, zl), (119.4, yh, 54.85)]
        net = f'D{dd}' if k < 2 else ['5V', 'GND'][k - 2]
        wire(f'Display_{tag}_{FN[k]}', net, f'Shield D{dd} {row}', f'Display {tag} {FN[k]}', COL[k], 26, [p] + way + tail, od=1.3, R=5)

# supply: each jack tab takes two wires
wire('Supply_deck_5v', '5V', 'DC jack centre tab', 'JST SM power pin 1', 'red', 22, [(-157.1, 18, -63.6), (-157.1, 18, -59), (-148, 7.85, -56.6), (-104, 7.85, -56.6), (-97, 10.3, -48.75), (-92.02, 10.3, -48.75)], od=1.6, end=('solder', 'crimp'))
wire('Supply_deck_gnd', 'GND', 'DC jack sleeve tab', 'JST SM power pin 2', 'black', 22, [(-151.1, 12, -63.6), (-151.1, 12, -60.5), (-145, 7.85, -59.2), (-104, 7.85, -59.2), (-97, 10.3, -51.25), (-92.02, 10.3, -51.25)], od=1.6, end=('solder', 'crimp'))
wire('Supply_shield_5v', '5V', 'DC jack centre tab', 'Shield terminal VCC', 'red', 22, [(-158.9, 18, -63.6), (-158.9, 18, -60), (-176, 20, -56), (-183, 23.6, -48), (-183, 23.6, 9.6), (-173, 23.6, 9.6)], od=1.4, end=('solder', 'screw'))
wire('Supply_shield_gnd', 'GND', 'DC jack sleeve tab', 'Shield terminal GND', 'black', 22, [(-152.9, 12, -63.6), (-152.9, 12, -60.8), (-159, 8, -60.8), (-173, 8, -57), (-179, 23.6, -48), (-179, 23.6, 4.4), (-173, 23.6, 4.4)], od=1.4, end=('solder', 'screw'))
wire('Capacitor_leg_plus', '5V', '1000 uF +', 'Shield terminal VCC', 'bare', 0, [(-179.5, 12, 19.98), (-179.5, 12, 16), (-179.5, 25.5, 14), (-179.5, 25.5, 9.6), (-173, 25.5, 9.6)], R=1.5, od=.6, end=('leg', 'leg'))
wire('Capacitor_leg_minus', 'GND', '1000 uF - (stripe)', 'Shield terminal GND', 'bare', 0, [(-184.5, 12, 19.98), (-184.5, 12, 16), (-184.5, 27.2, 14), (-184.5, 27.2, 4.4), (-180, 25.5, 4.4), (-173, 25.5, 4.4)], R=1.5, od=.6, end=('leg', 'leg'))

# ---- deck side ----
res, slack = [], []
YU = 28.85 + LIFT
L5 = lambda i: -88.25 + 5.6 * i   # lever connector, 5 V side
LG = lambda i: -48.25 + 5.6 * i   # ground side
def dk(name, net, a, b, col, pts, R=4, awg=24, od=1.4, end=('lever', 'solder'), anchor=None):
    wire(name, net, a, b, col, awg, pts, R=R, od=od, side='Deck', end=end)
    if anchor: slack.append((name, pts, *anchor))
def data(tag, d, before, xr, after, b, anchor):
    """Shield pin to strip, with the 330 ohm resistor in the line at x = xr. anchor = (points before it, x, y, z)"""
    p = pin(d, 'S'); y, z = before[-1][1:]; s = 1 if after[0][0] > xr else -1
    head = [p, (p[0], TOP, p[2])] + before
    dk(f'Data_{tag}_a', f'DATA_{tag}', f'Shield D{d} S', f'330 ohm ({tag})', 'green', head + [(xr - s * 3.2, y, z)], end=('dupont', 'solder'))
    dk(f'Data_{tag}_b', f'DATA_{tag}', f'330 ohm ({tag})', b, 'green', [(xr + s * 3.2, y, z)] + after, end=('solder', 'solder'))
    res.append((tag, xr, y, z)); slack.append((tag, head + [(xr, y, z)] + after, *anchor))
xd = lambda d: -190.3 + PX[d]
data('red', 6, [(xd(6), TOP, -39), (-44, TOP, -39), (-40, 30, -36), (-50, 26, -34), (-62, YU, -34)], -72,
     [(-110.3, YU, -34), (-110.3, 101, -34), (-110.3, 101, 12.15), (-101, 101, 12.15)], 'red strip DIN', (8, -98, YU, -34))
data('blue', 7, [(xd(7), TOP, -40.9), (-38, TOP, -40.9), (-34, 28, -36), (-42, 22, -28.3), (-62, YU, -28.3)], -72,
     [(-110.3, YU, -28.3), (-110.3, 73, -28.3), (-110.3, 73, 12.15), (-101, 73, 12.15)], 'blue strip DIN', (8, -98, YU, -28.3))
data('tank', 8, [(xd(8), TOP, -42.8), (-30, TOP, -42.8), (-24, 28, -36), (-28, 20, 0), (-44, 30, 8), (-62, YU, 8)], -72,
     [(-104, YU, 8), (-109, 41.15, 8), (-116.6, 41.15, 8)], 'tank strip DIN', (9, -98, YU, 8))
data('city', 9, [(xd(9), TOP, -44.7), (-24, TOP, -44.7), (-16, 31.5, -44.7), (14, 31.5, -44.7), (26, YU, -36)], 50,
     [(99, YU, -36), (104, 41.15, -36), (110.3, 41.15, -36)], 'city back strip DIN', (8, 84, YU, -36))
for k, up, u in ((0, 41.6, '5V'), (2, 36, 'GND')):
    n, col = u.lower(), ['red', '', 'black'][k]; X = L5 if k == 0 else LG
    src = lambda i: f'lever connector {u} port {i + 1}'
    go = lambda x: [(x, 39.5, 52), (x, 39.5, 41), (x, up, 37)]
    for tag, i, zu, xl, hh in (('tank', 0 if k == 0 else 1, [5, 0, 11][k], -97, 0), ('blue', 1 if k == 0 else 2, [-30.2, 0, -26.4][k], -90, [76, 0, 70][k]), ('red', 2 if k == 0 else 3, [-35.9, 0, -32.1][k], -90, [104, 0, 98][k])):
        x = X(i); xk = -108.4 - 1.9 * k
        mid = [(x, up, zu), (-93.5 if tag == 'tank' else -88 if k == 0 else -90, YU, zu)] if k == 0 else [(x, up, zu), (-82, up, zu), (-93, YU, zu)]
        end = [(-104, YU, zu), (-109, 41.15, zu), (-116.6, 41.15, zu)] if tag == 'tank' else [(xk, YU, zu), (xk, hh, zu), (xk, hh, 12.15), (-101, hh, 12.15)]
        dk(f'Lead_{tag}_{n}', u, src(i), f'{tag} strip {u}', col, go(x) + mid + end)
    x = X(4)
    if k == 0: way = [(x, up, 34.5), (-22, up, 34.5), (-15, 31.5, 34.5), (14, 31.5, 34.5), (24, YU, 34.5), (50, YU, 34.5), (76, YU, -33), (99, YU, -33), (104, 41.15, -33), (110.3, 41.15, -33)]
    else: way = [(x, up, 31), (-15, 31.5, 31), (14, 31.5, 31), (24, up, 31), (44, up, 31), (69, up, -39), (79, YU, -39), (99, YU, -39), (104, 41.15, -39), (110.3, 41.15, -39)]
    dk(f'Lead_city_{n}', u, src(4), f'city back strip {u}', col, go(x)[:2 if k == 0 else 3] + way)
for u, col, z, x1, x2, i, port, zt in (('5V', 'red', -48.75, -56, -40, L5(3), 4, 20), ('GND', 'black', -51.25, -54, -36, LG(0), 1, 22)):
    pts = [(-69.08, 10.3, z), (x1, 10.3, z), (x2, 10.3, -30), (x2, 10.3, zt), (i, 14, 30), (i, 30, 32), (i, 39.5, 40), (i, 39.5, 52)]
    dk(f'Trunk_{u.lower()}', u, f'JST SM power pin {1 if u == "5V" else 2}', f'lever connector {u} port {port}', col, pts, awg=22, od=1.6, end=('crimp', 'lever'), anchor=(7, i, 39.5, 45))
for k in range(3):
    zs, xk, zf = [-33, -36, -39][k], [105.4, 103, 100.6][k], [35, 38, 41][k]; u = ['5V', 'DATA', 'GND'][k]; q = ['5V', 'DOUT', 'GND'][k]
    dk(f'Link_city_{u.lower()}', u if k != 1 else 'DATA_city', f'city back strip {"DIN" if k == 1 else u} (same pads)', f'city front strip {"DIN" if k == 1 else u}', ['red', 'green', 'black'][k],
       [(110.3, 42.6, zs), (xk, 42.6, zs), (xk, 42.6, -20), (xk, YU, -11), (xk, YU, 14), (xk, 41.15, 24), (xk, 41.15, zf), (110.3, 41.15, zf)], R=3, end=('solder', 'solder'))

# every wire must clear every other wire
def check_wires():
    def dense(w):
        o = []
        for a, b in zip(w['pts'], w['pts'][1:]):
            n = max(1, int(np.linalg.norm(b - a) / .3)); o += [a + (b - a) * i / n for i in range(n)]
        return np.array(o + [w['pts'][-1]])
    D = [dense(w) for w in wires]; bad = []; low = 1e9
    for i in range(len(D)):
        for j in range(i):
            need = (wires[i]['od'] + wires[j]['od']) / 2
            if (D[i].min(0) - need > D[j].max(0)).any() or (D[j].min(0) - need > D[i].max(0)).any(): continue
            d = np.sqrt(((D[i][:, None] - D[j][None]) ** 2).sum(-1)); m = d.min() - need; low = min(low, m)
            if m < .02: q = np.unravel_index(d.argmin(), d.shape); bad.append((wires[i]['name'], wires[j]['name'], round(float(m), 2), D[i][q[0]].round(1).tolist()))
    return bad, low

# how high the deck lifts before each lead is tight. n = points before the anchor
def lifts():
    out = {}
    for tag, pts, n, *an in slack:
        ln = path(pts[:n] + [tuple(an)], 4)[1]; d = math.hypot(an[0] - pts[0][0], an[2] - pts[0][2])
        out[tag] = math.sqrt(max(0, ln * ln - d * d)) - (an[1] - pts[0][1])
    return out

# a base wire straight above a deck wire would be caught when the deck lifts
def lift_catches():
    bad = []
    for d in (w for w in wires if w['side'] == 'Deck'):
        D = np.array(d['pts'])
        for b in (w for w in wires if w['side'] == 'Base'):
            Q = np.array(b['pts']); need = (d['od'] + b['od']) / 2
            for p0, p1 in zip(Q, Q[1:]):
                for p in np.linspace(p0, p1, max(2, int(np.linalg.norm(p1 - p0) / .5))):
                    for q0, q1 in zip(D, D[1:]):
                        a, e = q0[[0, 2]], (q1 - q0)[[0, 2]]; t = np.clip(((p[[0, 2]] - a) @ e) / max(e @ e, 1e-9), 0, 1)
                        if np.linalg.norm(a + t * e - p[[0, 2]]) < need and p[1] > (q0 + t * (q1 - q0))[1]: bad.append((d['name'], b['name'], p.round(1).tolist())); break
                    else: continue
                    break
                else: continue
                break
    return bad

def fmt(p): return f'({p[0]:.3f},{-p[2]:.3f},{p[1]:.3f})'
def mat(n, c, r=.5, extra=''): return f'mat("{n}", color=({",".join(map(str, c))}), roughness={r}{extra})'

SEG = {'5': 'afgcd', '2': 'abged', '4': 'fgbc', '7': 'abc', 'o': 'abfg', 'C': 'afed'}
def digits(tag, text, dx):
    R = {'a': (14, 0, 44, 10), 'd': (14, 100, 44, 10), 'g': (14, 50, 44, 10), 'f': (2, 12, 10, 38), 'b': (60, 12, 10, 38), 'e': (2, 62, 10, 38), 'c': (60, 62, 10, 38)}
    q, k = [], 1 / 16
    for i, ch in enumerate(text):
        for s in SEG[ch]:
            x, y, w, h = R[s]; x += 28 + i * 108; y += 58
            q.append(f'bx({dx - 15 + x * k:.3f},{dx - 15 + (x + w) * k:.3f},{DH + 7 - (y + h) * k:.3f},{DH + 7 - y * k:.3f},81,81.1)')
    return f'Display_digits_{tag} = add([{", ".join(q)}]) | mat("digits", color=(1,0.33,0.25), roughness=0.5, emissive=(1,0.33,0.25)) | group("Base")'

# snap keys: kind (see src/0_common), place, node, the parts it joins. Deck heights include LIFT
U = 34 + LIFT
KEYS = [('v', (x, -47.2, U), 'Deck', ('Deck_left', 'Data_hall')) for x in (-170, -120)] + [('w', (x, z, U), 'Deck', ('Deck_left', 'Data_hall')) for x, z in ((-96.9, 30), (-183.2, 34))]
KEYS += [('v', (x, z, U), 'Deck', ('Deck_left', 'Tank_foot')) for x, z in ((-172, -19.8), (-124, 27.8))] + [('w', (-29.3, z, U), 'Deck', ('Deck_left', 'Tube_post')) for z in (-3, 27)]
KEYS += [('w', (x, z, U), 'Deck', ('Deck_right', 'Plant_room')) for x in (74.2, 95.8) for z in (-15.6, 19.6)]
KEYS += [('v', (x, z + s * 8.2, U), 'Deck', ('Deck_right', n)) for z, n in ((-36, 'City_row_back'), (38, 'City_row_front')) for x in (115.3, 184.7) for s in (-1, 1)]
KEYS += [('w', (x, 40, 25 + LIFT), 'Deck', ('Splice_bar', n)) for x, n in ((-4, 'Deck_left'), (4, 'Deck_right'))] + [('v', (-57, 54.3, 22.4 + LIFT), 'Deck', ('Connector_bar', 'Deck_left'))]
KEYS += [('r', (10, z, -3), 'Base', ('Base_left', 'Base_right')) for z in (-30, 20)]
KEYS += [('f', (dx + s * 27.5, DH, 69), 'Base', (f'Display_clamp_{t}', f'Base_{b}')) for dx, t, b in ((-138, 'L', 'left'), (138, 'R', 'right')) for s in (-1, 1)]

def generate():
    L = ['# Written by build.py. Do not edit by hand.']
    for w in wires:
        c = RGB[w['color']]
        L.append(f'{w["name"]} = tube([{", ".join(fmt(p) for p in w["pts"])}], r={w["od"] / 2}, segs=8) | {mat("wire_" + w["color"], c)} | smooth(50) | group("{w["side"]}")')
    for tag, x, h, z in res:
        L.append(f'Resistor_330_{tag} = cx({h},{z:.3f},1.2,{x - 3.15},{x + 3.15},24) | {mat("resistor", (.85, .75, .55))} | group("Deck")')
    pitch = 1000 / 60
    def strip(tag, n, xc, y, z, col, up, first=1):
        half = n * pitch / 2
        if up: L.append(f'Strip_{tag} = bx({xc - half:.3f},{xc + half:.3f},{y},{y + .4},{z - 5},{z + 5}) | {mat("strip", (.95, .95, .93))} | group("Deck") #UP')
        else: L.append(f'Strip_{tag} = bx({xc - half:.3f},{xc + half:.3f},{y - 5},{y + 5},{z},{z + .4}) | {mat("strip", (.95, .95, .93))} | group("Deck") #UP')
        for i in range(n):
            x = xc + (i - (n - 1) / 2) * pitch
            b = f'bx({x - 2.5:.3f},{x + 2.5:.3f},{y + .4},{y + 2},{z - 2.5},{z + 2.5})' if up else f'bx({x - 2.5:.3f},{x + 2.5:.3f},{y - 2.5},{y + 2.5},{z + .4},{z + 2})'
            L.append(f'LED_{tag}_{i + first:02d} = {b} | mat("led_{tag}", color=({col}), roughness=0.6, emissive=({col})) | group("Deck") #UP')
    strip('red', 12, -4, 91, 11, '1,0.23,0.14', False); strip('blue', 12, -4, 63, 11, '0.25,0.39,1', False)
    strip('tank', 4, -148, 30, 8, '0.56,0.66,1', True)
    strip('city_back', 5, 150, 30, -36, '1,0.68,0.29', True); strip('city_front', 5, 150, 30, 38, '1,0.68,0.29', True)
    L += [digits('L', '52oC', -138), digits('R', '47oC', 138)]
    n = 0
    for i in range(4):
        for c in range(2): L.append(f'Blade_chip_{i * 2 + c + 1} = bx({-169 + 14 * i - 2.5},{-169 + 14 * i + 2.5},{[48.5, 59.5][c]},{[53.5, 64.5][c]},3.7,5.3) | {mat("red", (.88, .33, .25), .7)} | group("Deck") #UP')
        for b in range(5):
            n += 1; r = .9 + (b % 3) * .45
            L.append(f'Bubble_{n:02d} = sphere({r},segs=16,rings=8, at=({-169 + 14 * i + [2.4, -2, 3, -3, .6][b]},{-(19.98 - r):.3f},{51 + b * 5.4:.2f})) | mat("bead", color=(1,1,1,0.75), alpha=0.75, roughness=0.05) | group("Deck") #UP')
    coil, _, _ = path([(-116, 98.5, 10), (-122, 98.5, 10), (-122, 80.5, 10), (-174, 80.5, 10), (-174, 80.5, 0), (-128, 80.5, 0), (-128, 86, 0), (-174, 86, 0), (-174, 86, 10), (-128, 86, 10), (-128, 104, 10), (-116, 104, 10)], 2.5)
    L.append(f'Condenser_coil = tube([{", ".join(fmt(p) for p in coil)}], r=1, segs=10) | mat("copper", color=(0.78,0.48,0.27), metallic=0.9, roughness=0.3) | smooth(50) | group("Deck") #UP')
    # diffusers, snap keys
    for i, (x, z, h) in enumerate([(122, -36, 74), (150, -36, 98), (178, -36, 60), (122, 38, 34), (150, 38, 50), (178, 38, 28)]):
        L.append(f'Window_paper_{i + 1} = bx({x - 10.3},{x + 10.3},43.6,{37 + h - .2},{z - 10.3},{z + 10.3}) | cut(bx({x - 10.1},{x + 10.1},43,{38 + h},{z - 10.1},{z + 10.1})) | mat("window_glow", color=(1,0.78,0.48), roughness=1, emissive=(1,0.62,0.2)) | group("Deck") #UP')
    L = [(l.replace(' | group("Deck") #UP', ' | move(0,0,LIFT) | group("Deck")')) for l in L]
    petg = 'mat("amber", color=(0.94,0.63,0.25), roughness=0.7)'
    for i, (kind, at, side, _) in enumerate(KEYS): L.append(f'Snap_key_{i + 1:02d} = key{kind}({",".join(map(str, at))}) | {petg} | group("{side}")')
    open(os.path.join(HERE, 'src', '5_wiring.sculta'), 'w', encoding='utf8', newline='\n').write('\n'.join(L) + '\n')

ADD = {'lever': 5, 'screw': 7, 'solder': 4, 'crimp': 6, 'dupont': 6, 'leg': 6}
def table():
    with open(os.path.join(HERE, 'wiring.csv'), 'w', newline='', encoding='utf8') as f:
        c = csv.writer(f)
        c.writerow(['wire', 'side', 'net', 'from', 'to', 'colour', 'wire_awg', 'insulation_od_mm', 'path_mm', 'cut_mm', 'min_bend_radius_mm', 'end_a', 'end_b'])
        for w in wires:
            cut = math.ceil((w['len'] + ADD[w['end'][0]] + ADD[w['end'][1]]) / 5) * 5
            leg = w['end'][0] == 'leg'
            c.writerow([w['name'], w['side'], w['net'], w['a'], w['b'], w['color'], 'component leg' if leg else w['awg'], w['od'], round(w['len'], 1), cut, round(w['r'], 1), *w['end']])

def sculta(text, *args, name='_run'):
    os.makedirs(TMP, exist_ok=True); f = os.path.join(TMP, name + '.sculta'); open(f, 'w', encoding='utf8', newline='\n').write(text)
    r = subprocess.run(['node', CLI, 'eval', '--strict', '--unit', 'mm', '--json', *args, f], capture_output=True, text=True, encoding='utf8')
    os.remove(f)
    try: d = json.loads(r.stdout)
    except Exception: raise SystemExit(r.stdout[:3000] + r.stderr[:3000])
    if not d.get('ok'): raise SystemExit(str(d)[:3000])
    return d

def source(): return ''.join(open(f, encoding='utf8').read() + '\n' for f in sorted(glob.glob(os.path.join(HERE, 'src', '*.sculta'))))

if __name__ == '__main__':
    bad, low = check_wires(); print(len(wires), 'wires; smallest wire-to-wire gap', round(float(low), 2)); [print('  WIRE CLASH', b) for b in bad]
    print('tightest bend', min((round(w['r'], 1), w['name']) for w in wires if w['od'] >= 1.3)); print('caught on lifting:', lift_catches() or 'none'); print('deck lift before leads are tight, mm', {k: round(v) for k, v in lifts().items()})
    generate(); table()
    if 'wires' not in sys.argv:
        import checks; checks.run()
