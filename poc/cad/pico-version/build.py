"""DataCool printable model. Builds everything with Sculta (Node).

    python build.py            all: check, STEP, STL, GLB, wiring.csv, renders
    python build.py wires      only recompute wires and their clearances

Hand-written geometry: src/0..4*.sculta. This script writes src/5_wiring.sculta
(wires, LEDs, digits, beads, coil) and wiring.csv, joins the files and runs Sculta.
Points here use the axes of model.js: x right, y up, z to the front, in mm.
"""
import csv, glob, json, math, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, 'tools', 'node_modules', 'sculta-3d', 'bin', 'sculta.mjs')
TMP = os.path.join(HERE, 'out')
P, BX, BZ, S = 2.54, -155.3, -24, 12.3
hx = lambda row: BX + (row - 14.5) * P
hole = lambda row, col: (hx(row), S + .02, BZ + col * P)
GNDb, V5b, GNDf, V3f = -8, -9, 8, 9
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


def wire(name, net, a, b, color, awg, pts, R=4, od=1.4, side='Base', end=('breadboard', 'breadboard'), R_ok=None):
    p, ln, r = path(pts, R)
    wires.append(dict(name=name, net=net, a=a, b=b, color=color, awg=awg, pts=p, len=ln, r=r, od=od, side=side, end=end))


def hop(name, net, r1, c1, r2, c2, color, up, a, b):
    p, q = hole(r1, c1), hole(r2, c2); y = S + up
    wire(name, net, a, b, color, 24, [p, (p[0], y, p[2]), (q[0], y, q[2]), q], R=3, od=1.3)


F, B = 4.5, -4.5
hop('Jumper_gnd_pico_back', 'GND', 2, B, 2, GNDb, 'black', 4, 'Pico GND pin 38', 'GND rail back')
hop('Jumper_gnd_pico_front', 'GND', 2, F, 2, GNDf, 'black', 4, 'Pico GND pin 3', 'GND rail front')
hop('Jumper_3v3', '3V3', 4, B, 1, V3f, 'orange', 8.2, 'Pico 3V3 OUT pin 36', '3V3 rail front')
hop('Jumper_buffer_5v', '5V', 22, -2.5, 22, V5b, 'red', 5, 'Buffer VCC pin 14', '5V rail back')
hop('Jumper_buffer_gnd', 'GND', 28, 2.5, 28, GNDf, 'black', 3, 'Buffer GND pin 7', 'GND rail front')
hop('Jumper_oe1', 'GND', 22, 2.5, 22, GNDf, 'black', 4, 'Buffer 1OE pin 1', 'GND rail front')
hop('Jumper_oe2', 'GND', 25, 2.5, 25, GNDf, 'black', 4, 'Buffer 2OE pin 4', 'GND rail front')
hop('Jumper_oe3', 'GND', 26, -2.5, 26, GNDb, 'black', 3, 'Buffer 3OE pin 10', 'GND rail back')
hop('Jumper_oe4', 'GND', 23, -2.5, 24, GNDb, 'black', 4, 'Buffer 4OE pin 13', 'GND rail back')
for row, (r2, c2), col, up, gp, pin in [(8, (23, 3.5), 'yellow', 14, 'GP6', '1A pin 2'), (9, (26, 3.5), 'green', 12, 'GP7', '2A pin 5'),
                                        (10, (27, -3.5), 'blue', 10, 'GP8', '3A pin 9'), (11, (24, -3.5), 'purple', 8, 'GP9', '4A pin 12')]:
    p, q, y = hole(row, F), hole(r2, c2), S + up
    lane = p[2]
    if c2 > 0: pts = [p, (p[0], y, lane), (q[0] - 6, y, lane), (q[0], y, q[2]), q]
    else: pts = [p, (p[0], y, lane), (hx(18.4), y, lane), (hx(20.4), y, q[2]), (q[0], y, q[2]), q]
    wire(f'Jumper_{gp}', gp, f'Pico {gp} pin {row + 1}', f'Buffer {pin}', col, 24, pts, od=1.3)

# 1N5817 leads, capacitor leads (bare component legs)
a, b, c = hole(1, V5b), hole(1, B), BZ - 6.75 * P
wire('Diode_leg_5v', '5V', '5V rail back', '1N5817 anode', 'bare', 0, [a, (a[0], 18.3, a[2]), (a[0], 18.3, c - 2.62)], R=1.5, od=.7, end=('leg', 'leg'))
wire('Diode_leg_vsys', 'VSYS', '1N5817 cathode (band)', 'Pico VSYS pin 39', 'bare', 0, [(b[0], 18.3, c + 2.62), (b[0], 18.3, b[2]), b], R=1.5, od=.7, end=('leg', 'leg'))
a, b = hole(24, V5b), hole(25, GNDb)
wire('Capacitor_leg_plus', '5V', '1000 uF +', '5V rail back', 'bare', 0, [(-124.02, 9.2, -57.5), (a[0], 9.2, -57.5), (a[0], 15.5, -56), (a[0], 15.5, a[2]), a], R=1.5, od=.6, end=('leg', 'leg'))
wire('Capacitor_leg_minus', 'GND', '1000 uF - (stripe)', 'GND rail back', 'bare', 0, [(-124.02, 9.2, -62.5), (b[0], 9.2, -62.5), (b[0], 18.3, -61), (b[0], 18.3, b[2]), b], R=1.5, od=.6, end=('leg', 'leg'))

# supply from the jack
a, b = hole(0, V5b), hole(0, GNDb)
wire('Supply_5v', '5V', 'DC jack centre tab', '5V rail back', 'red', 20, [(-158, 18, -63.6), (-158, 18, -58), (-164, 7.95, -55.7), (-178, 7.95, -55.7), (a[0], 17, -55.7), (a[0], 17, a[2]), a], od=1.8, end=('solder', 'breadboard'))
wire('Supply_gnd', 'GND', 'DC jack sleeve tab', 'GND rail back', 'black', 20, [(-152, 12, -63.6), (-152, 12, -60), (-162, 7.95, -59.2), (-180, 7.95, -59.2), (b[0], 21, -59.2), (b[0], 21, b[2]), b], od=1.8, end=('solder', 'breadboard'))

# displays: CLK, DIO, 3V3, GND
for i, (srcs, tag) in enumerate([([(3, F), (4, F), (7, V3f), (8, GNDf)], 'L'), ([(5, F), (6, F), (10, V3f), (12, GNDf)], 'R')]):
    names = [['GP2', 'GP3', '3V3', 'GND'], ['GP4', 'GP5', '3V3', 'GND']][i]
    for k, (r, c) in enumerate(srcs):
        p = hole(r, c); col = ['yellow', 'green', 'red', 'black'][k]; fn = ['CLK', 'DIO', 'VCC', 'GND'][k]
        yh = 17 - 3.81 + (3 - k) * P
        if i == 0:
            xa = -166.5 + 1.9 * k
            pts = [p, (p[0], 17.2, p[2]), (p[0], 17.2, 9), (xa, 7.75, 23), (xa, 7.75, 36), (-156.6, yh, 47.5), (-156.6, yh, 54.85)]
        else:
            z1, z2 = 8.2 + 1.9 * (3 - k), 30.6 + 1.9 * (3 - k)
            pts = [p, (p[0], 22.5, p[2]), (p[0] + 6, 22.5, z1), (-116, 22.5, z1), (-98, 7.75, z2), (100, 7.75, z2), (111, yh, z2), (119.4, yh, z2), (119.4, yh, 54.85)]
        src = f'Pico {names[k]} pin {r + 1}' if c == F else f'{names[k]} rail front'
        wire(f'Display_{tag}_{fn}', names[k], src, f'Display {tag} {fn}', col, 26, pts, od=1.3, R=6, end=('breadboard', 'dupont'))

# strip leads, base side: 5 V, data, GND
res = []
PIN = [-2.5, 0, 2.5]
def base_lead(tag, r5, rg, data, H, HD, zc, pin, xr):
    for k, (src, h, col, net, a) in enumerate([(hole(r5, V5b), H, 'red', '5V', '5V rail back'), (hole(*data), HD, 'green', f'DATA_{tag}', f'Buffer {pin}'), (hole(rg, GNDb), H, 'black', 'GND', 'GND rail back')]):
        if tag != 'city':
            z = zc + PIN[k]
            sx = 3 if k < 2 else 0  # keeps the pair apart in the diagonal
            tail = [(-108 + sx, h, src[2]), (-92 + sx, h, z), (-80, 10.3, z), (-72.02, 10.3, z)]
        else:
            z = [-52, -50, -48][k]; xo = [106, 104, 102][k]; ze = -36 - PIN[k]
            tail = [(-108, h, src[2]), (-96, h, z), (-83, 7.75, z), (xo, 7.75, z), (xo, 10.3, ze), (94.92, 10.3, ze)]
        head = [src, (src[0], h, src[2])]
        if k == 1:  # 330 ohm resistor in the data line
            res.append((tag, xr, h, src[2]))
            wire(f'Lead_{tag}_data_a', net, a, f'330 ohm ({tag})', col, 24, head + [(xr - 3.2, h, src[2])], end=('breadboard', 'solder'))
            wire(f'Lead_{tag}_data_b', net, f'330 ohm ({tag})', f'JST SM {tag} pin 2', col, 24, [(xr + 3.2, h, src[2])] + tail, end=('solder', 'crimp'))
        else:
            wire(f'Lead_{tag}_{["5v", "", "gnd"][k]}', net, a, f'JST SM {tag} pin {k + 1}', col, 24, head + tail, end=('breadboard', 'crimp'))
base_lead('red', 15, 16, (24, F), 26, 20, -34, '1Y pin 3', -118)
base_lead('blue', 18, 19, (27, F), 24, 17.5, -18, '2Y pin 6', -114)
base_lead('tank', 20, 21, (28, B), 22, 15.5, -2, '3Y pin 8', -113)
base_lead('city', 27, 28, (25, B), 20, 18, -36, '4Y pin 11', -118)

# strip leads, deck side
slack = []
def deck_lead(tag, k, pts, R=4, a=None, b=None, anchor=None):
    net = ['5V', f'DATA_{tag}', 'GND'][k]
    wire(f'Pigtail_{tag}_{["5v", "data", "gnd"][k]}', net, a or f'JST SM {tag} pin {k + 1}', b or f'{tag} strip {["5V", "DIN", "GND"][k]}', ['red', 'green', 'black'][k], 24, pts, R, side='Deck', end=('crimp', 'solder') if not a else ('solder', 'solder'))
    if anchor: slack.append((tag, k, pts, anchor))
YU = 28.85
for k in range(3):
    zu, xk = [-35.9, -34, -32.1][k], -108.4 - 1.9 * k
    ze = -34 + PIN[k]
    deck_lead('red', k, [(-49.08, 10.3, ze), (-42, 10.3, ze), (-22, 10.3, zu), (-22, YU, zu), (xk, YU, zu), (xk, [94, 91, 88][k], zu), (xk, [94, 91, 88][k], 12.15), (-101, [94, 91, 88][k], 12.15)], anchor=(-84, YU, zu))
    zu, ze = [-30.2, -28.3, -26.4][k], -18 + PIN[k]
    deck_lead('blue', k, [(-49.08, 10.3, ze), (-42, 10.3, ze), (-22, 10.3, zu), (-22, YU, zu), (xk, YU, zu), (xk, [66, 63, 60][k], zu), (xk, [66, 63, 60][k], 12.15), (-101, [66, 63, 60][k], 12.15)], anchor=(-84, YU, zu))
    zs, ze = [5, 8, 11][k], -2 + PIN[k]
    deck_lead('tank', k, [(-49.08, 10.3, ze), (-42, 10.3, ze), (-22, 10.3, zs), (-22, YU, zs), (-104, YU, zs), (-109, 31.15, zs), (-116.6, 31.15, zs)], anchor=(-98, YU, zs))
    zs, ze = [-33, -36, -39][k], -36 - PIN[k]
    deck_lead('city', k, [(71.98, 10.3, ze), (64, 10.3, ze), (24, 10.3, zs), (24, YU, zs), (99, YU, zs), (104, 31.15, zs), (110.3, 31.15, zs)], anchor=(92, YU, zs))
    xk, zf = [105.4, 103, 100.6][k], [35, 38, 41][k]
    deck_lead('city', k, [(110.3, 32.6, zs), (xk, 32.6, zs), (xk, 32.6, -20), (xk, YU, -11), (xk, YU, 14), (xk, 31.15, 24), (xk, 31.15, zf), (110.3, 31.15, zf)], R=3, a=f'city back strip {["5V", "DIN", "GND"][k]} (same pads)', b=f'city front strip {["5V", "DIN", "GND"][k]}')
    wires[-1]['name'] = f'Link_city_{["5v", "data", "gnd"][k]}'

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

# how high the deck lifts before the shortest pigtail in each lead is tight
def lifts():
    out = {}
    for tag, k, pts, an in slack:
        i = next(n for n in range(len(pts) - 1) if abs(pts[n][1] - an[1]) < .1 and abs(pts[n + 1][1] - an[1]) < .1)
        ln = path(pts[:i + 1] + [an], 4)[1]
        d = math.hypot(an[0] - pts[0][0], an[2] - pts[0][2])
        out[tag] = min(out.get(tag, 1e9), math.sqrt(ln * ln - d * d) - (an[1] - pts[0][1]))
    return out

def fmt(p): return f'({p[0]:.3f},{-p[2]:.3f},{p[1]:.3f})'
def mat(n, c, r=.5, extra=''): return f'mat("{n}", color=({",".join(map(str, c))}), roughness={r}{extra})'

SEG = {'5': 'afgcd', '2': 'abged', '4': 'fgbc', '7': 'abc', 'o': 'abfg', 'C': 'afed'}
def digits(tag, text, dx):
    R = {'a': (14, 0, 44, 10), 'd': (14, 100, 44, 10), 'g': (14, 50, 44, 10), 'f': (2, 12, 10, 38), 'b': (60, 12, 10, 38), 'e': (2, 62, 10, 38), 'c': (60, 62, 10, 38)}
    q, k = [], 1 / 16
    for i, ch in enumerate(text):
        for s in SEG[ch]:
            x, y, w, h = R[s]; x += 28 + i * 108; y += 58
            q.append(f'bx({dx - 15 + x * k:.3f},{dx - 15 + (x + w) * k:.3f},{17 + 7 - (y + h) * k:.3f},{17 + 7 - y * k:.3f},81,81.1)')
    return f'Display_digits_{tag} = add([{", ".join(q)}]) | mat("digits", color=(1,0.33,0.25), roughness=0.5, emissive=(1,0.33,0.25)) | group("Base")'

def generate():
    L = ['# Written by build.py. Do not edit by hand.']
    for w in wires:
        c = RGB[w['color']]
        L.append(f'{w["name"]} = tube([{", ".join(fmt(p) for p in w["pts"])}], r={w["od"] / 2}, segs=8) | {mat("wire_" + w["color"], c)} | smooth(50) | group("{w["side"]}")')
    for tag, x, h, z in res:
        L.append(f'Resistor_330_{tag} = cx({h},{z:.3f},1.2,{x - 3.15},{x + 3.15},24) | {mat("resistor", (.85, .75, .55))} | group("Base")')
    pitch = 1000 / 60
    def strip(tag, n, xc, y, z, col, up, first=1):
        half = n * pitch / 2
        if up: L.append(f'Strip_{tag} = bx({xc - half:.3f},{xc + half:.3f},{y},{y + .4},{z - 5},{z + 5}) | {mat("strip", (.95, .95, .93))} | group("Deck")')
        else: L.append(f'Strip_{tag} = bx({xc - half:.3f},{xc + half:.3f},{y - 5},{y + 5},{z},{z + .4}) | {mat("strip", (.95, .95, .93))} | group("Deck")')
        for i in range(n):
            x = xc + (i - (n - 1) / 2) * pitch
            b = f'bx({x - 2.5:.3f},{x + 2.5:.3f},{y + .4},{y + 2},{z - 2.5},{z + 2.5})' if up else f'bx({x - 2.5:.3f},{x + 2.5:.3f},{y - 2.5},{y + 2.5},{z + .4},{z + 2})'
            L.append(f'LED_{tag}_{i + first:02d} = {b} | mat("led_{tag}", color=({col}), roughness=0.6, emissive=({col})) | group("Deck")')
    strip('red', 12, -4, 91, 11, '1,0.23,0.14', False); strip('blue', 12, -4, 63, 11, '0.25,0.39,1', False)
    strip('tank', 4, -148, 30, 8, '0.56,0.66,1', True)
    strip('city_back', 5, 150, 30, -36, '1,0.68,0.29', True); strip('city_front', 5, 150, 30, 38, '1,0.68,0.29', True)
    L += [digits('L', '52oC', -138), digits('R', '47oC', 138)]
    n = 0
    for i in range(4):
        for c in range(2): L.append(f'Blade_chip_{i * 2 + c + 1} = bx({-169 + 14 * i - 2.5},{-169 + 14 * i + 2.5},{[48.5, 59.5][c]},{[53.5, 64.5][c]},3.7,5.3) | {mat("red", (.88, .33, .25), .7)} | group("Deck")')
        for b in range(5):
            n += 1; r = .9 + (b % 3) * .45
            L.append(f'Bubble_{n:02d} = sphere({r},segs=16,rings=8, at=({-169 + 14 * i + [2.4, -2, 3, -3, .6][b]},{-(19.98 - r):.3f},{51 + b * 5.4:.2f})) | mat("bead", color=(1,1,1,0.75), alpha=0.75, roughness=0.05) | group("Deck")')
    coil, _, _ = path([(-116, 98.5, 10), (-122, 98.5, 10), (-122, 80.5, 10), (-174, 80.5, 10), (-174, 80.5, 0), (-128, 80.5, 0), (-128, 86, 0), (-174, 86, 0), (-174, 86, 10), (-128, 86, 10), (-128, 104, 10), (-116, 104, 10)], 2.5)
    L.append(f'Condenser_coil = tube([{", ".join(fmt(p) for p in coil)}], r=1, segs=10) | mat("copper", color=(0.78,0.48,0.27), metallic=0.9, roughness=0.3) | smooth(50) | group("Deck")')
    # diffusers, screws
    for i, (x, z, h) in enumerate([(122, -36, 74), (150, -36, 98), (178, -36, 60), (122, 38, 34), (150, 38, 50), (178, 38, 28)]):
        L.append(f'Window_paper_{i + 1} = bx({x - 10.3},{x + 10.3},43.6,{37 + h - .2},{z - 10.3},{z + 10.3}) | cut(bx({x - 10.1},{x + 10.1},43,{38 + h},{z - 10.1},{z + 10.1})) | mat("window_glow", color=(1,0.78,0.48), roughness=1, emissive=(1,0.62,0.2)) | group("Deck")')
    deck = [(sx * a, z) for sx in (-1, 1) for a in (191.5, 7) for z in (-71.5, 71.5)]
    spl = [(sx * 9, z) for sx in (-1, 1) for z in (-52, -18, 49.5)]
    for name, at in (('Screw_deck', deck), ('Screw_splice', spl)):
        for i, (x, z) in enumerate(at):
            L.append(f'{name}_{i + 1} = add([cv({x},{z},2.8,37,38.65,24), cv({x},{z},1.5,29,37.5,16)]) | cut(cv({x},{z},1.15,37.7,39,6)) | {mat("steel", (.79, .81, .83), .3, ", metallic=0.9")} | group("Deck")')
    # M2 self-tapping screws from below (8 or 6 long), clamp screws, seam screws, inserts
    m2 = lambda x, z, l, y=34: f'add([cv({x},{z},1.9,{y - 1.4},{y},16), cv({x},{z},0.8,{y - .5},{y + l},12)])'
    st = mat('steel', (.79, .81, .83), .3, ', metallic=0.9'); br = mat('brass', (.8, .62, .3), .35, ', metallic=0.9')
    B6 = [(122, -36), (150, -36), (178, -36), (122, 38), (150, 38), (178, 38)]
    long = [(-170, -47.3), (-120, -47.3), (-97, 30), (-183.3, 34), (-29.3, -3), (-29.3, 27), (74.4, -16.6), (95.6, -16.6), (74.4, 28.6), (95.6, 28.6)]
    long += [(x + s * 7.9, z - s * 7.9) for x, z in B6 for s in (-1, 1)]
    for i, (x, z) in enumerate(long): L.append(f'Screw_M2x8_{i + 1} = {m2(x, z, 8)} | {st} | group("Deck")')
    short = [(x, z, 34) for x in (-176, -120) for z in (-11, 19)] + [(x + s * -14, z + s * 9.6, 28.4) for x, z in [(-148, 8), (150, -36), (150, 38)] for s in (1, -1)]
    for i, (x, z, y) in enumerate(short): L.append(f'Screw_M2x6_{i + 1} = {m2(x, z, 6, y)} | {st} | group("Deck")')
    for i, x in enumerate((-165.5, -110.5, 110.5, 165.5)): L.append(f'Screw_clamp_{i + 1} = add([cz({x},17,1.9,67.6,69,16), cz({x},17,0.8,68.5,77,12)]) | {st} | group("Base")')
    for i, z in enumerate((-61, -7, 52)):
        L.append(f'Screw_seam_{i + 1} = add([cx(10,{z},2.75,-7,-4,24), cx(10,{z},1.5,-4.5,6,16)]) | {st} | group("Base")')
        L.append(f'Insert_seam_{i + 1} = cx(10,{z},2.05,0,5.7,24) | cut(cx(10,{z},1.55,-1,7,24)) | {br} | group("Base")')
    for tag, at, y, g in (('deck', deck, 34, 'Base'), ('splice', spl, 34, 'Deck')):
        for i, (x, z) in enumerate(at): L.append(f'Insert_{tag}_{i + 1} = cv({x},{z},2.05,{y - 5.7},{y},24) | cut(cv({x},{z},1.55,{y - 6},{y + 1},24)) | {br} | group("{g}")')
    open(os.path.join(HERE, 'src', '5_wiring.sculta'), 'w', encoding='utf8', newline='\n').write('\n'.join(L) + '\n')

ADD = {'breadboard': 7, 'solder': 4, 'crimp': 6, 'dupont': 6, 'leg': 6}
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
    print('tightest bend', min((round(w['r'], 1), w['name']) for w in wires if w['od'] >= 1.3)); print('deck lift before leads are tight, mm', {k: round(v) for k, v in lifts().items()})
    generate(); table()
    if 'wires' not in sys.argv:
        import checks; checks.run()
