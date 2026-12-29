"""DataCool printable model. Builds everything with Sculta (Node).

    python build.py            all: check, STEP, STL, GLB, wiring.csv, renders
    python build.py wires      only recompute wires and their clearances

Hand-written geometry: src/0..3*.sculta. This script writes src/4_wiring.sculta
(wires, LEDs, digits, coil, red chip faces) and wiring.csv, joins the files and runs Sculta.
Points here use the axes of model.js: x right, y up, z to the front, in mm.
"""
import csv, glob, json, math, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, 'tools', 'node_modules', 'sculta-3d', 'bin', 'sculta.mjs')
TMP = os.path.join(HERE, 'out')
P, DH, DX, SZ, BH = 2.54, 19, 75, 13, 40      # must match src/0_common.sculta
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


# ---- Uno pins, seen in place: the board hangs upside down. u from the USB edge, v from the digital edge ----
UX, UZ, UY = -8, -54.4, 31.6
pin = lambda u, v, y=12: (UX + v, y, UZ + u)      # y = inside the Dupont housing
LOW = 5                                           # wires run at this height
D = {2: 58.42, 3: 55.88, 4: 53.34, 5: 50.8, 6: 48.26}
FN = ['CLK', 'DIO', 'VCC', 'GND']; YH = [22.91 - k * P for k in range(4)]      # seen from the front, top to bottom, from the seller's photos
ZP, ZD, HOP = 50.6, [29, 31.4, 33.8, 36.2], 8.5   # plug wires, where they come down, height for crossing other wires
# the plugs point right. Each wire turns to the back, comes down, then runs through a cable slot to the Uno.
# xc = its place in the slots. EH = heights there: one step per wire, so they cross without touching
EH = [10.4, 8.6, 6.8, 5]
def disp(tag, k, net, a, col, p, xc, *via):
    dx = -DX if tag == 'L' else DX; xt = dx + 38.6; e = EH[k]
    via = via or ((xc, LOW, p[2]), (xc, LOW, p[2] + 4.5), (xc, e, p[2] + 6 + e - LOW))
    wire(f'Display_{tag}_{FN[k]}', net, a, f'Display {tag} {FN[k]}', col, 26, [p, (p[0], LOW, p[2]), *via, (xc, e, ZD[k]), (xt, e, ZD[k]), (xt, YH[k], ZD[k]), (xt, YH[k], ZP), (dx + 30, YH[k], ZP)], od=1.3, R=3)
disp('L', 0, 'D2', 'Uno D2', 'yellow', pin(D[2], 2.54), -21)
disp('L', 1, 'D3', 'Uno D3', 'green', pin(D[3], 2.54), -24)
disp('L', 2, '5V', 'Uno IOREF', 'red', pin(30.48, 50.8), -27, (42.8, LOW, UZ + 22.8), (9.5, LOW, UZ + 22.8), (9.5, LOW, UZ + 30.48), (-19, LOW, UZ + 30.48), (-22, 7.5, UZ + 30.48), (-27, 7.5, UZ + 30.48), (-27, 7.5, 5), (-27, 6.8, 11))
disp('L', 3, 'GND', 'Uno GND (digital side)', 'black', pin(26.42, 2.54), -30, (-21, LOW, UZ + 26.42), (-25, HOP, UZ + 26.42), (-30, HOP, UZ + 26.42), (-30, HOP, 5), (-30, LOW, 11))
disp('R', 0, 'D4', 'Uno D4', 'yellow', pin(D[4], 2.54), 58, (-.5, LOW, UZ + D[4]), (-.5, LOW, 5.5), (-.5, EH[0], 12), (-.5, EH[0], 20.8), (58, EH[0], 20.8))
disp('R', 1, 'D5', 'Uno D5', 'green', pin(D[5], 2.54), 61, (3, LOW, UZ + D[5]), (3, LOW, 4), (3, EH[1], 10), (3, EH[1], 18.4), (61, EH[1], 18.4))
disp('R', 2, '5V', 'Uno ICSP pin 2 (5V)', 'red', pin(66.17, 22.86, 18), 55, (44, LOW, UZ + 66.17), (48, EH[2], UZ + 66.17), (55, EH[2], UZ + 66.17))
disp('R', 3, 'GND', 'Uno GND (power side, 2nd)', 'black', pin(43.18, 50.8), 64, (64, LOW, UZ + 43.18))

# ---- dial: its ends are fed from two pins, D8 high and D7 low, so no 5 V or GND wire has to be split.
# Pins to the back: seen from the front, the left pin is the clockwise end ----
DZ, DY = 26.2, 32.5                               # where the wires meet the pins of the dial
wire('Dial_high', 'D8', 'Uno D8', 'dial, left pin', 'red', 26, [pin(41.66, 2.54), (-5.46, LOW, UZ + 41.66), (-10, LOW, UZ + 43.18), (-45, LOW, UZ + 43.18), (-49, 8, UZ + 43.18), (-65, 8, UZ + 43.18), (-65, 8, 16), (-113.2, 8, 16), (-113.2, 8, DZ), (-113.2, DY, DZ)], od=1.3, R=3, end=('dupont', 'solder'))
wire('Dial_low', 'D7', 'Uno D7', 'dial, right pin', 'black', 26, [pin(45.72, 2.54), (-5.46, LOW, UZ + 45.72), (-45, LOW, UZ + 45.72), (-49, 8, UZ + 45.72), (-60, 8, UZ + 45.72), (-60, 8, 18.5), (-103.2, 8, 18.5), (-103.2, 8, DZ), (-103.2, DY, DZ)], od=1.3, R=3, end=('dupont', 'solder'))
wire('Dial_wiper', 'A5', 'Uno A5', 'dial, middle pin', 'yellow', 26, [pin(63.5, 50.8), (42.8, LOW, UZ + 63.5), (-6, LOW, UZ + 63.5), (-14, 13, UZ + 63.5), (-108.2, 13, UZ + 63.5), (-108.2, 13, DZ), (-108.2, DY, DZ)], od=1.3, R=3, end=('dupont', 'solder'))

# ---- LED chain. s(): scene axes to model axes ----
s = lambda pts: [(x, y + BH, z + SZ) for x, y, z in pts]
COL, HOT, COLD, TZ, pitch = [-88, -58, -28], 53, 25, -27, 1000 / 60
Y0 = 4.7; Y1 = Y0 + 4 * pitch; ZF = -9.9; SF = TZ + .15 - .98; ZS = SF + 1.1   # strip ends; wire height over the tank pads; back of the tube strips, on the flat of the sleeve (see SA in 2b_sleeve.sculta); wire height over them
def leds(name, net, a, b, col, pts, R=2, od=1.2, awg=28, end=('solder', 'solder')): wire(name, net, a, b, col, awg, pts, R=R, od=od, side='Deck', end=end)
RES = (-50, LOW, UZ + D[6])
ROUND = {'5v': (40, UZ + 25.2, 12), 'gnd': (37.5, UZ + 27.6, 14.5)}    # behind the window under the LED matrix: right lane, depth, left lane
hole = lambda x: s([(x, 7.6, -19), (x, 7.6, -14.8), (x, 2.75, -14.8), (x, 2.75, ZF), (x, 6.5, ZF)])
for n, net, a, st, x, col in (('5v', '5V', 'Uno 5V', pin(38.1, 50.8), -90.5, 'red'), ('gnd', 'GND', 'Uno GND (power side, 1st)', pin(40.64, 50.8), -85.5, 'black')):
    leds(f'Lead_{n}', net, a, 'tank strip 1 ' + net, col, [st, (st[0], LOW, st[2]), (ROUND[n][0], LOW, st[2]), (ROUND[n][0], LOW, ROUND[n][1]), (ROUND[n][2], LOW, ROUND[n][1]), *([(ROUND[n][2], LOW, st[2])] if n == '5v' else [(ROUND[n][2], LOW, UZ + 39.9), (-12, LOW, UZ + 39.9), (-16, LOW, st[2])]), (x, LOW, st[2]), (x, LOW, -6)] + hole(x), R=3, od=1.3, awg=26, end=('dupont', 'solder'))
p6 = pin(D[6], 2.54)
leds('Data_a', 'D6', 'Uno D6', '330 ohm', 'green', [p6, (p6[0], LOW, p6[2]), (RES[0] + 3.2, LOW, p6[2])], R=3, od=1.3, awg=26, end=('dupont', 'solder'))
leds('Data_b', 'DATA1', '330 ohm', 'tank strip 1 DIN', 'green', [(RES[0] - 3.2, LOW, p6[2]), (-75, LOW, p6[2]), (-78.5, LOW, -2.2), (-88, LOW, -2.2), (-88, LOW, -6)] + hole(-88), R=3, od=1.3, awg=26)
NET = [('5v', '5V', '5V', '5V', 'red'), ('data', None, 'DOUT', 'DIN', 'green'), ('gnd', 'GND', 'GND', 'GND', 'black')]
for i, (n, net, qa, qb, col) in enumerate(NET):
    off, zk = (i - 1) * 2.5, -15 - 2.2 * i
    for a, b, d, yo, yl in ((0, 1, 1, 73.3, 46), (1, 2, -1, 3, 6.4)):      # through the notches in the fins
        e = Y1 - 2 if a == 0 else Y0 + 2
        leds(f'Link_{a + 1}{b + 1}_{n}', net or f'DATA{a + 2}', f'tank strip {a + 1} {qa}', f'tank strip {b + 1} {qb}', col, s([(COL[a] + d * off, e, ZF), (COL[a] + d * off, yo, ZF), (COL[a] + d * off, yo, zk), (COL[a] + d * off, yl, zk), (COL[b] - d * off, yl, zk), (COL[b] - d * off, yo, zk), (COL[b] - d * off, yo, ZF), (COL[b] - d * off, e, ZF)]))
    x, yu, yd = COL[2] + off, HOT - off, COLD + off
    leds(f'Link_3_red_{n}', net or 'DATA4', f'tank strip 3 {qa}', f'red strip {qb}', col, s([(x, Y1 - 2, ZF), (x, 73.3, ZF), (x, 73.3, -34.4 - zk), (x, yu, -34.4 - zk), (-19 + off, yu, ZS), (-1.5, yu, ZS)]))
    xu = 77 - 2.5 * i
    leds(f'Link_red_blue_{n}', net or 'DATA5', f'red strip {qa}', f'blue strip {qb}', col, s([(61.5, yu, ZS), (xu, yu, ZS), (xu, yd, ZS), (61.5, yd, ZS)]))

# every wire must clear every other wire
def check_wires():
    def dense(w):
        o = []
        for a, b in zip(w['pts'], w['pts'][1:]):
            n = max(1, int(np.linalg.norm(b - a) / .3)); o += [a + (b - a) * i / n for i in range(n)]
        return np.array(o + [w['pts'][-1]])
    D = [dense(w) for w in wires]; bad = []; low = 1e9
    for w, d in zip(wires, D):      # the LED matrix must stay in view: WIN in src/0_common.sculta
        if w['side'] == 'Base' or w['name'].startswith(('Lead', 'Data')):
            m = w['od'] / 2; hit = (d[:, 0] > 16.3 - m) & (d[:, 0] < 36.1 + m) & (d[:, 2] > -24 - m) & (d[:, 2] < 7 + m)
            if hit.any(): bad.append((w['name'], 'window', 0, d[hit][0].round(1).tolist()))
    for i in range(len(D)):
        for j in range(i):
            need = (wires[i]['od'] + wires[j]['od']) / 2
            if (D[i].min(0) - need > D[j].max(0)).any() or (D[j].min(0) - need > D[i].max(0)).any(): continue
            d = np.sqrt(((D[i][:, None] - D[j][None]) ** 2).sum(-1)); m = d.min() - need; low = min(low, m)
            if m < .02: q = np.unravel_index(d.argmin(), d.shape); bad.append((wires[i]['name'], wires[j]['name'], round(float(m), 2), D[i][q[0]].round(1).tolist()))
    return bad, low

def fmt(p): return f'({p[0]:.3f},{-p[2]:.3f},{p[1]:.3f})'
def mat(n, c, r=.5, extra=''): return f'mat("{n}", color=({",".join(map(str, c))}), roughness={r}{extra})'

SEG = {'5': 'afgcd', '2': 'abged', '4': 'fgbc', '7': 'abc', 'o': 'abfg', 'C': 'afed'}
def digits(tag, text, dx):
    R = {'a': (14, 0, 44, 10), 'd': (14, 100, 44, 10), 'g': (14, 50, 44, 10), 'f': (2, 12, 10, 38), 'b': (60, 12, 10, 38), 'e': (2, 62, 10, 38), 'c': (60, 62, 10, 38)}
    q, k = [], 1 / 16
    for i, ch in enumerate(text):
        for s in SEG[ch]:
            x, y, w, h = R[s]; x += 28 + i * 108; y += 58
            q.append(f'bx({dx - 15 + x * k:.3f},{dx - 15 + (x + w) * k:.3f},{DH + 6.95 - (y + h) * k:.3f},{DH + 6.95 - y * k:.3f},55,55.1)')
    return f'Display_digits_{tag} = add([{", ".join(q)}]) | mat("digits", color=(1,0.33,0.25), roughness=0.5, emissive=(1,0.33,0.25)) | group("Base")'

def generate():
    L = ['# Written by build.py. Do not edit by hand.']
    for w in wires:
        L.append(f'{w["name"]} = tube([{", ".join(fmt(p) for p in w["pts"])}], r={w["od"] / 2}, segs=8) | {mat("wire_" + w["color"], RGB[w["color"]])} | smooth(50) | group("{w["side"]}")')
    L.append(f'Resistor_330 = cx({RES[1]},{RES[2]:.3f},1.2,{RES[0] - 3.15},{RES[0] + 3.15},24) | {mat("resistor", (.85, .75, .55))} | group("Deck")')
    up = f' | move(0,{-SZ},{BH}) | group("Deck")'
    led = lambda n, x, y, z, m, c: L.append(f'LED_{n} = bx({x - 2.5:.3f},{x + 2.5:.3f},{y - 2.5:.3f},{y + 2.5:.3f},{z},{z + 1.6}) | mat("led_{m}", color=({c}), roughness=0.6, emissive=({c}))' + up)
    white = mat('strip', (.95, .95, .93))
    for c, x in enumerate(COL):
        L.append(f'Strip_tank_{c + 1} = bx({x - 5},{x + 5},{Y0},{Y1:.3f},-11.05,-10.65) | {white}' + up)
        for r in range(4): led(f'tank_{c * 4 + r + 1:02d}', x, Y0 + (r + .5) * pitch, -10.65, 'tank', '0.56,0.66,1')
        # not a part: the soft dot that each LED makes on the front of the light wall
        for r in range(4): L.append(f'Glow_tank_{c * 4 + r + 1:02d} = cz({x},{Y0 + (r + .5) * pitch:.3f},SPOT_R,-7.98,-7.88,32) | mat("led_tank", color=(0.56,0.66,1), roughness=0.6, emissive=(0.56,0.66,1))' + up)
    for t, h, c in (('red', HOT, '1,0.23,0.14'), ('blue', COLD, '0.25,0.39,1')):
        L.append(f'Strip_{t} = bx({30 - 2 * pitch:.3f},{30 + 2 * pitch:.3f},{h - 5},{h + 5},{SF:.3f},{SF + .4:.3f}) | {white}' + up)
        for i in range(4): led(f'{t}_{i + 1:02d}', 30 + (i - 1.5) * pitch, h, round(SF + .4, 3), t, c)
    zc = lambda y: 2.6
    coil, ln, _ = path([(-9, 49.15, zc(49.15)), (-106, 49.15, zc(49.15)), (-106, 56.95, zc(56.95)), (-10, 56.95, zc(56.95)), (-10, 64.75, zc(64.75)), (-106, 64.75, zc(64.75))], 3.8)
    cop = 'mat("copper", color=(0.78,0.48,0.27), metallic=0.9, roughness=0.3) | smooth(50)'
    L.append(f'Condenser_coil = tube([{", ".join(fmt(p) for p in coil)}], r=1.5, segs=16) | {cop}' + up)
    L += [digits('L', '52oC', -DX), digits('R', '47oC', DX)]
    open(os.path.join(HERE, 'src', '4_wiring.sculta'), 'w', encoding='utf8', newline='\n').write('\n'.join(L) + '\n')
    return round(ln)

ADD = {'solder': 4, 'dupont': 6}
def table():
    with open(os.path.join(HERE, 'wiring.csv'), 'w', newline='', encoding='utf8') as f:
        c = csv.writer(f)
        c.writerow(['wire', 'side', 'net', 'from', 'to', 'colour', 'wire_awg', 'insulation_od_mm', 'path_mm', 'cut_mm', 'min_bend_radius_mm', 'end_a', 'end_b'])
        for w in wires:
            cut = math.ceil((w['len'] + ADD[w['end'][0]] + ADD[w['end'][1]]) / 5) * 5
            c.writerow([w['name'], w['side'], w['net'], w['a'], w['b'], w['color'], w['awg'], w['od'], round(w['len'], 1), cut, round(w['r'], 1), *w['end']])

def sculta(text, *args, name='_run'):
    os.makedirs(TMP, exist_ok=True); f = os.path.join(TMP, f'{name}-{os.getpid()}.sculta'); open(f, 'w', encoding='utf8', newline='\n').write(text)
    r = subprocess.run(['node', CLI, 'eval', '--strict', '--unit', 'mm', '--json', *args, f], capture_output=True, text=True, encoding='utf8')
    os.remove(f)
    try: d = json.loads(r.stdout)
    except Exception: raise SystemExit(r.stdout[:3000] + r.stderr[:3000])
    if not d.get('ok'): raise SystemExit(str(d)[:3000])
    return d

def source(): return ''.join(open(f, encoding='utf8').read() + '\n' for f in sorted(glob.glob(os.path.join(HERE, 'src', '*.sculta'))))

if __name__ == '__main__':
    bad, low = check_wires(); print(len(wires), 'wires; smallest wire-to-wire gap', round(float(low), 2)); [print('  WIRE CLASH', b) for b in bad]
    print('tightest bend', min((round(float(w['r']), 1), w['name']) for w in wires)); print('coil wire, mm', generate()); table()
    if 'wires' not in sys.argv:
        import checks; checks.run()
