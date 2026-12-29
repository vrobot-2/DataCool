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

# energy bars on D9: front lane on the floor, 330 ohm in the line, then through the frame. Boiling bar first
x9 = -190.3 + PX[9]; res, slack = [], []
wire('Data_bar_a', 'DATA_bar', 'Shield D9 S', '330 ohm (bar)', 'green', 26, [pin(9, 'S'), (x9, TOP, -21.2), (x9, TOP, -17), (x9, 33.5, -6), (x9, 33.5, 38.2), (x9, 7.75, 38.2), (-81.2, 7.75, 38.2)], od=1.3, end=('dupont', 'solder'))
wire('Data_bar_b', 'DATA_bar', '330 ohm (bar)', 'Boiling bar strip DIN', 'green', 26, [(-74.8, 7.75, 38.2), (-49, 7.75, 38.2), (-38.3, 12, 47), (-38.3, 12, 70.2), (-50.3, 12, 70.2)], od=1.3, end=('solder', 'solder'))
res.append(('bar', -78, 7.75, 38.2, 'Base'))

# supply: jack, base levers, shield, capacitor, deck plug. One wire per tab and per port
B5 = lambda i: 1.75 + 5.6 * i      # base lever ports, 5 V side (z)
BG = lambda i: -38.25 + 5.6 * i    # ground side
b5 = lambda i: f'base lever 5V port {i + 1}'
bg = lambda i: f'base lever GND port {i + 1}'
XL, YL = -56, 7.2
wire('Supply_jack_5v', '5V', 'DC jack centre tab', b5(1), 'red', 22, [(-158, 18, -63.6), (-158, 18, -58.5), (-146, 7.85, -49), (-104, 7.85, -49), (-95, 7.85, -44), (-95, 7.85, 7.35), (-88, YL, 7.35), (XL, YL, 7.35)], od=1.6, end=('solder', 'lever'))
wire('Supply_jack_gnd', 'GND', 'DC jack sleeve tab', bg(1), 'black', 22, [(-152, 12, -63.6), (-152, 12, -60), (-142, 7.85, -52), (-86, 7.85, -52), (-74, YL, -44), (-74, YL, BG(1)), (XL, YL, BG(1))], od=1.6, end=('solder', 'lever'))
wire('Supply_deck_5v', '5V', b5(2), 'JST SM power pin 1', 'red', 22, [(XL, YL, B5(2)), (-68.5, YL, B5(2)), (-68.5, 17, 4), (-68.5, 17, -36), (-58, 17, -46), (-50, 10.3, -49.75), (-44.02, 10.3, -49.75)], od=1.6, end=('lever', 'crimp'))
wire('Supply_deck_gnd', 'GND', bg(0), 'JST SM power pin 2', 'black', 22, [(XL, YL, BG(0)), (-67, YL, BG(0)), (-67, 8, -47), (-60, 10.3, -52.25), (-44.02, 10.3, -52.25)], od=1.6, end=('lever', 'crimp'))
wire('Supply_shield_5v', '5V', b5(4), 'Shield terminal VCC', 'red', 22, [(XL, YL, B5(4)), (-70, YL, B5(4)), (-77, 3.9, B5(4)), (-181, 3.9, B5(4)), (-181, 24.4, 17), (-181, 24.4, 9.6), (-173, 24.4, 9.6)], od=1.4, end=('lever', 'screw'))
wire('Supply_shield_gnd', 'GND', bg(3), 'Shield terminal GND', 'black', 22, [(XL, YL, BG(3)), (-66, YL, BG(3)), (-66, 3.9, -14), (-66, 3.9, 14), (-72, 3.9, 22), (-184, 3.9, 22), (-184, 24.4, 12), (-184, 24.4, 4.4), (-173, 24.4, 4.4)], od=1.4, end=('lever', 'screw'))
wire('Capacitor_leg_plus', '5V', '1000 uF +', b5(0), 'bare', 0, [(-71, 9, -4.5), (-68.5, 9, -4.5), (-64, YL, 1.75), (XL, YL, 1.75)], R=2, od=.6, end=('leg', 'leg'))
wire('Capacitor_leg_minus', 'GND', '1000 uF - (stripe)', bg(4), 'bare', 0, [(-71, 9, -9.5), (-68.5, 9, -9.5), (-64, YL, BG(4)), (XL, YL, BG(4))], R=2, od=.6, end=('leg', 'leg'))
wire('Supply_bar_5v', '5V', b5(3), 'Boiling bar strip 5V', 'red', 24, [(XL, YL, B5(3)), (-70, YL, B5(3)), (-70, 13, 27), (-70, 13, 51), (-45.3, 9, 51), (-45.3, 9, 70.2), (-50.3, 9, 70.2)], end=('lever', 'solder'))
wire('Supply_bar_gnd', 'GND', bg(2), 'Boiling bar strip GND', 'black', 24, [(XL, YL, BG(2)), (-64.5, YL, BG(2)), (-64.5, 13, -19), (-64.5, 13, 47.5), (-41.8, 15, 47.5), (-41.8, 15, 70.2), (-50.3, 15, 70.2)], end=('lever', 'solder'))
for n, u, col, y0, y1, xk in (('5v', '5V', 'red', 9, 29, -73.7), ('data', 'DATA_bar', 'green', 12, 26, -71.5), ('gnd', 'GND', 'black', 15, 23, -69.3)):
    q = {'5v': ('5V', '5V'), 'data': ('DOUT', 'DIN'), 'gnd': ('GND', 'GND')}[n]
    wire(f'Link_bar_{n}', u, f'Boiling bar strip {q[0]}', f'Air bar strip {q[1]}', col, 28, [(-64.8, y0, 70.2), (xk, y0, 70.2), (xk, y1, 70.2), (-64.8, y1, 70.2)], R=2.5, od=1.2, end=('solder', 'solder'))

# ---- deck side ----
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
    res.append((tag, xr, y, z, 'Deck')); slack.append((tag, head + [(xr, y, z)] + after, *anchor))
xd = lambda d: -190.3 + PX[d]
# tubes: all six leads go up inside the cooler and into the right tube ends. x of the riser, z under the deck
RED, BLUE, ZT = 126 + LIFT, 105 + LIFT, 2.15
rise = lambda k, z, y: [(104.1 + 1.5 * k, YU, z), (104.1 + 1.5 * k, y, z), (104.1 + 1.5 * k, y, ZT), (86.3, y, ZT)]
data('red', 6, [(xd(6), TOP, -39), (-23, TOP, -39), (-17, 31.5, -39), (17, 31.5, -39), (28, 15, -35), (36, 15, -35)], 50,
     [(62, 15, -35), (76, YU, -24.3)] + rise(1, -24.3, RED), 'red strip DIN', (10, 89, YU, -24.3))
data('blue', 7, [(xd(7), TOP, -40.9), (-23, TOP, -40.9), (-17, 31.5, -40.9), (17, 31.5, -40.9), (28, 15, -40), (36, 15, -40)], 50,
     [(62, 15, -40), (76, YU, -26.5)] + rise(0, -26.5, BLUE), 'blue strip DIN', (10, 89, YU, -26.5))
data('tank', 8, [(xd(8), TOP, -42.8), (-37, TOP, -42.8), (-30, 28, -36), (-26, 20, -26), (-32, 20, -26)], -37,
     [(-45, 20, -26), (-51, YU, -30), (-66.25, YU, -30), (-66.25, YU, -24.5), (-66.25, 53, -24.5), (-66.25, 55.5, -26.4), (-66.25, 59.5, -26.4)], 'tank strip 4 DIN', (9, -58, YU, -30))
src = lambda u, i: f'deck lever {u} port {i + 1}'
for u, col, x, xr in (('5V', 'red', L5(4), -68.75), ('GND', 'black', LG(0), -63.75)):
    dk(f'Lead_tank_{u.lower()}', u, src(u, 4 if u == '5V' else 0), f'tank strip 4 {u}', col, [(x, 39.5, 52), (x, 39.5, 41), (x, YU, 34), (x, YU, 10), (xr, YU, -1), (xr, YU, -24.5), (xr, 53, -24.5), (xr, 55.5, -26.4), (xr, 59.5, -26.4)])
for tag, u, col, i, lane, xt, zt, k, y in (('red', '5V', 'red', 3, 30, 69, -15.5, 5, RED + 3), ('blue', '5V', 'red', 2, 26, 66, -17.7, 4, BLUE + 3), ('blue', 'GND', 'black', 4, 22, 63, -19.9, 3, BLUE - 3), ('red', 'GND', 'black', 3, 18, 60, -22.1, 2, RED - 3)):
    x = (L5 if u == '5V' else LG)(i); yy = 34 if u == '5V' else YU
    dk(f'Lead_{tag}_{u.lower()}', u, src(u, i), f'{tag} strip {u}', col, [(x, 39.5, 52), (x, 39.5, 41), (x, yy, 35), (x, yy, lane), (-20 if u == '5V' else -19, 34 if u == '5V' else 33, lane), (-15, 31.5, lane), (17, 31.5, lane), (29, YU, lane), (xt, YU, lane), (xt, YU, zt)] + rise(k, zt, y))
for u, col, z, x1, x, yl, zl, port in (('5V', 'red', -49.75, -17.5, L5(1), 19.5, 12, 1), ('GND', 'black', -52.25, -13.5, LG(2), 22.5, 15, 2)):
    loop = [] if u == '5V' else [(x1, yl, -8), (x1 - 8, yl, 2), (-58, yl, 2), (-58, yl, zl)]   # spare length, so the deck lifts high enough
    pts = [(-21.08, 10.3, z), (x1, 10.3, z), (x1, yl, -34)] + (loop or [(x1, yl, zl - 8), (x1 - 8, yl, zl)]) + [(x, yl, zl), (x, 28, 31), (x, 39.5, 41), (x, 39.5, 52)]
    dk(f'Trunk_{u.lower()}', u, f'JST SM power pin {1 if u == "5V" else 2}', src(u, port), col, pts, awg=22, od=1.6, end=('crimp', 'lever'), anchor=(8 + 2 * (u != '5V'), x, 39.5, 45))
# tank light columns: one chain, column 4 up, 3 down, 2 up, 1 down. Links behind the diffuser
CX = [-157.75, -127.25, -96.75, -66.25]
for a, b, top in ((3, 2, True), (2, 1, False), (1, 0, True)):
    for n, off, h in (('5v', -2.5, 0 if top else 2), ('data', 0, 1), ('gnd', 2.5, 2 if top else 0)):
        up_a = a in (3, 1); xa, xb = CX[a] + (off if up_a else -off), CX[b] + (-off if up_a else off)
        y0, y1 = (121, 127 + 2.4 * h) if top else (59.5, 55.4 - 2 * h)
        dk(f'Link_tank_{a + 1}{b + 1}_{n}', {'5v': '5V', 'gnd': 'GND', 'data': 'DATA_tank'}[n], f'tank strip {a + 1} ' + {'5v': '5V', 'gnd': 'GND', 'data': 'DOUT'}[n], f'tank strip {b + 1} ' + {'5v': '5V', 'gnd': 'GND', 'data': 'DIN'}[n],
           {'5v': 'red', 'gnd': 'black', 'data': 'green'}[n], [(xa, y0, -26.4), (xa, y1, -26.4), (xb, y1, -26.4), (xb, y0, -26.4)], R=2.5, awg=28, od=1.2, end=('solder', 'solder'))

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
KEYS = [('v', (x, -11, U), 'Deck', ('Deck_left', 'Tank_blades')) for x in (-173, -142.5, -81.5, -51)]
KEYS += [('w', (x, z, U), 'Deck', ('Deck_right', 'Cooler_body')) for x in (99.2, 180.8) for z in (-20, 10)]
KEYS += [('v', (x, -4, 136 + LIFT), 'Deck', ('Cooler_body', f'Cooler_fan_core_{i}')) for i, x in ((1, 117), (2, 163))]
KEYS += [('h', (-112, 136.3 + LIFT, -30), 'Deck', ('Tank_body', 'Tank_lid'))]
KEYS += [('w', (x, 40, 25 + LIFT), 'Deck', ('Splice_bar', n)) for x, n in ((-4, 'Deck_left'), (4, 'Deck_right'))] + [('v', (-57, 54.3, 22.4 + LIFT), 'Deck', ('Connector_bar_1', 'Deck_left'))]
KEYS += [('e', (-50.7, -7, 14.4), 'Base', ('Connector_bar_2', 'Base_left'))]
KEYS += [('r', (10, z, -3), 'Base', ('Base_left', 'Base_right')) for z in (-30, 20)]
KEYS += [('f', (dx + s * 27.5, DH, 69), 'Base', (f'Display_clamp_{t}', f'Base_{b}')) for dx, t, b in ((-138, 'L', 'left'), (138, 'R', 'right')) for s in (-1, 1)]
KEYS += [('f', (x, 12, 67), 'Base', ('Bar_frame', f'Base_{b}')) for x, b in ((-20, 'left'), (40, 'right'))]

def generate():
    L = ['# Written by build.py. Do not edit by hand.']
    for w in wires:
        c = RGB[w['color']]
        L.append(f'{w["name"]} = tube([{", ".join(fmt(p) for p in w["pts"])}], r={w["od"] / 2}, segs=8) | {mat("wire_" + w["color"], c)} | smooth(50) | group("{w["side"]}")')
    for tag, x, h, z, side in res:
        L.append(f'Resistor_330_{tag} = cx({h},{z:.3f},1.2,{x - 3.15},{x + 3.15},24) | {mat("resistor", (.85, .75, .55))} | group("{side}")')
    pitch = 1000 / 60
    tail = {'Deck': ' | group("Deck") #UP', 'Base': ' | group("Base")'}
    def strip(name, x0, x1, y0, y1, z, side): L.append(f'Strip_{name} = bx({x0:.3f},{x1:.3f},{y0:.3f},{y1:.3f},{z},{z + .4}) | {mat("strip", (.95, .95, .93))}' + tail[side])
    def led(name, m, x, y, z, col, side): L.append(f'LED_{name} = bx({x - 2.5:.3f},{x + 2.5:.3f},{y - 2.5:.3f},{y + 2.5:.3f},{z + .4},{z + 2}) | mat("led_{m}", color=({col}), roughness=0.6, emissive=({col}))' + tail[side])
    for tag, h, col in (('red', 126, '1,0.23,0.14'), ('blue', 105, '0.25,0.39,1')):   # numbered left to right, chain runs right to left
        strip(tag, 29.5 - 3.5 * pitch, 29.5 + 3.5 * pitch, h - 5, h + 5, 1, 'Deck')
        for i in range(7): led(f'{tag}_{i + 1:02d}', tag, 29.5 + (i - 3) * pitch, h, 1, col, 'Deck')
    for c, x in enumerate(CX):   # tank columns, left to right, bottom to top
        strip(f'tank_{c + 1}', x - 5, x + 5, 47, 47 + 4 * pitch, -27.6, 'Deck')
        for r in range(4): led(f'tank_{c * 4 + r + 1:02d}', 'tank', x, 47 + (r + .5) * pitch, -27.6, '0.56,0.66,1', 'Deck')
    strip('bar_boil', -58.333 - pitch / 2, -58.333 + pitch / 2, 7, 17, 69.05, 'Base'); led('bar_boil_1', 'bar_boil', -58.333, 12, 69.05, '0.25,0.75,0.45', 'Base')
    strip('bar_air', -58.333 - pitch / 2, -58.333 + 7.5 * pitch, 21, 31, 69.05, 'Base')
    for i in range(8): led(f'bar_air_{i + 1}', 'bar_air', -58.333 + i * pitch, 26, 69.05, '1,0.55,0.15', 'Base')
    win = lambda name, m, x, y, col: L.append(f'Bar_window_{name} = bx({x - 7:.3f},{x + 7:.3f},{y - 6},{y + 6},76.55,76.85) | mat("bar_window_{m}", color=({col}), roughness=1, emissive=({col})) | group("Base")')
    for i in range(8): win(f'air_{i + 1}', 'air', -58.333 + i * pitch, 26, '1,0.62,0.25')
    win('boil_1', 'boil', -58.333, 12, '0.35,0.85,0.5')
    L += [digits('L', '52oC', -138), digits('R', '47oC', 138)]
    bl = [-173, -142.5, -112, -81.5, -51]; n = 0
    for i, x in enumerate(bl):
        for c in range(2): L.append(f'Blade_chip_{i * 2 + c + 1:02d} = bx({x - 5},{x + 5},{49.5 + 18 * c},{58.5 + 18 * c},-4.2,-1.8) | {mat("red", (.88, .33, .25), .7)} | group("Deck") #UP')
    def bubble(x, y, r):
        nonlocal n; n += 1
        L.append(f'Bubble_{n:02d} = sphere({r},segs=16,rings=8, at=({x:.2f},{-(14.5 - r):.3f},{y:.2f})) | mat("bead", color=(1,1,1,0.95), alpha=0.95, roughness=0.05) | group("Deck") #UP')
    for i, x in enumerate(bl):      # over the blades: off the chips and up
        for k, (dx, y, r) in enumerate(((3.2, 60.5, 1.7), (-3.4, 64.5, 2.1), (3.6, 77.5, 2), (-2, 82.5, 2.4), (2.6, 89, 2.8))): bubble(x + dx * (1 if i % 2 else -1), y + (i * 7 % 3) - 1, r)
    for i, x in enumerate(CX):      # in front of the light columns, bigger towards the liquid line
        for k, (dx, y, r) in enumerate(((-1.6, 53, 1.7), (2.1, 62, 2.2), (-2, 72, 2.6), (1.8, 82, 3), (-1.6, 89.3, 3))): bubble(x + dx * (1 if i % 2 else -1), y + (i * 5 % 4) - 2, r)
    coil, _, _ = path([(-39.5, 105, 2), (-176, 105, 2), (-176, 112, 2), (-50, 112, 2), (-50, 119, 2), (-176, 119, 2), (-176, 126, 2), (-39.5, 126, 2)], 3.4)
    L.append(f'Condenser_coil = tube([{", ".join(fmt(p) for p in coil)}], r=1.5, segs=12) | mat("copper", color=(0.78,0.48,0.27), metallic=0.9, roughness=0.3) | smooth(50) | group("Deck") #UP')
    for i, x in enumerate((-165, -152, -133, -120, -104, -92, -71, -58)):
        L.append(f'Drop_{i + 1} = revolve([(0,-2.1),(1.05,-1.82),(1.82,-1.05),(2.1,0),(1.9,0.9),(1.2,2.1),(0.4,3.5),(0,3.7)],segs=20) | move({x},-2,99.7) | mat("drop", color=(0.45,0.72,1,0.85), alpha=0.85, roughness=0.05) | group("Deck") #UP')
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
