"""Checks and exports. Run through build.py."""
import json, os, re, struct
import numpy as np
import build as B

UP = '0,0,0'; FLIP = '180,0,0'
# print rotation, how many to print, note
PRINT = {
    'Base_left': (UP, 'floor down', 1), 'Base_right': (UP, 'floor down', 1),
    'Display_clamp_L': ('90,0,0', 'flat', 1), 'Display_clamp_R': ('90,0,0', 'flat', 1),
    'Bar_frame': ('-90,0,0', 'plate down, cells up', 1), 'Connector_bar_2': (UP, 'flat', 1),
    'Deck_left': (FLIP, 'top face down', 1), 'Deck_right': (FLIP, 'top face down', 1), 'Splice_bar': (UP, 'channel up', 1), 'Connector_bar_1': (UP, 'flat', 1),
    'Tank_body': ('-90,0,0', 'back wall down', 1), 'Tank_blades': ('-90,0,0', 'on its back', 1), 'Tank_lid': (FLIP, 'top face down', 1),
    'Tank_diffuser': ('-90,0,0', 'flat, white, 0.8 thick', 1), 'Tank_liquid_line': ('-90,0,0', 'rear face down', 1),
    'Blade_chip_01': ('-90,0,0', 'flat, red', 10),
    'Collar_red_L': ('0,-90,0', 'on its end', 2), 'Collar_blue_L': ('0,-90,0', 'on its end', 2),
    'Strip_carrier_red': ('90,0,0', 'flat face down', 2),
    'Cooler_body': ('-90,0,0', 'back wall down', 1), 'Cooler_fins': ('-90,0,0', 'plate down, fins up', 1), 'Cooler_fan_1': (UP, 'printed in place, core and rotor together', 2),
    'Deck_latch_1': ('0,90,0', 'lying flat, PETG', 4), 'Uno_latch_1': ('90,0,0', 'lying flat, PETG', 2), 'Snap_key_01': ('90,0,0', 'lying flat, PETG', len(B.KEYS)),
}
SAME = {'Blade_chip_01': 'Blade_chip', 'Deck_latch_1': 'Deck_latch', 'Uno_latch_1': 'Uno_latch', 'Snap_key_01': 'Snap_key', 'Collar_red_L': 'Collar_red', 'Collar_blue_L': 'Collar_blue', 'Strip_carrier_red': 'Strip_carrier', 'Cooler_fan_1': 'Cooler_fan'}   # file names of repeated parts
EXPR = {'Cooler_fan_1': 'add([Cooler_fan_1, Cooler_fan_core_1])'}   # printed as one job, two bodies
BODIES = {'Cooler_fan_1': 2}

# straight arm, length L, pushed at a, tip moves d: strain = 3 t d / (a (3L - a)). With a = L this is 1.5 t d / L^2
# force = 6 E I d / (a^2 (3L - a)), I = b t^3 / 12, E = 1500 MPa (Prusament PETG, printed flat)
LIMIT = {'often': 1.5, 'once': 2.5}
CLIPS = [  # name, arm thickness, width, free length, pushed at, tip push, use, hook overlap
    ('Snap key, each arm', 1.2, 2.4, 5.9, 5.9, .45, 'once', .45),
    ('Deck latch, deck pressed on', 2.6, 8, 25, 25, 1.0, 'often', 1.0),
    ('Deck latch, finger on the pad', 2.6, 8, 25, 13, 1.3, 'often', 1.0),
    ('Uno latch, hanging arm', 1.6, 8, 12.8, 12.8, .98, 'often', .98),
    ('Latch foot, Deck latch', 1.2, 8, 5.4, 5.4, .35, 'once', .35),
    ('Latch foot, Uno latch', 1.2, 8, 6.4, 6.4, .35, 'once', .35),
]


def read_stl(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return a['v'].astype(float)


def manifold(v):
    """Independent mesh check: every edge used once in each direction."""
    key = np.round(v.reshape(-1, 3) * 1e4).astype(np.int64)
    _, idx = np.unique(key, axis=0, return_inverse=True); t = idx.reshape(-1, 3)
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    u, c = np.unique(e, axis=0, return_counts=True); s = set(map(tuple, u))
    return bool((c == 1).all() and all((b, a) in s for a, b in s))


def pieces(v):
    """Number of separate bodies in a mesh."""
    _, t = np.unique(np.round(v.reshape(-1, 3) * 1e4).astype(np.int64), axis=0, return_inverse=True); t = t.reshape(-1, 3); lab = np.arange(t.max() + 1)
    while True:
        m = lab[t].min(1); new = lab.copy(); np.minimum.at(new, t.ravel(), np.repeat(m, 3))
        if (new == lab).all(): return int(len(np.unique(lab)))
        lab = new


def ceilings(v):
    """Flat areas and steep overhangs above the bed. Returns [(short side, long side, height)]."""
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); ar = np.linalg.norm(n, axis=1); ok = ar > 1e-9
    v, n = v[ok], n[ok] / ar[ok, None]
    d = v[(n[:, 2] < -.75) & (v[:, :, 2].min(1) > .15)]
    if not len(d): return []
    key = np.round(d.reshape(-1, 3) * 100).astype(int); _, idx = np.unique(key, axis=0, return_inverse=True); t = idx.reshape(-1, 3)
    par = list(range(idx.max() + 1))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a, b, c in t: par[f(a)] = f(b); par[f(b)] = f(c)
    g = {}
    for q, tri in zip(d, t): g.setdefault(f(tri[0]), []).append(q)
    out = []
    for q in g.values():
        q = np.array(q).reshape(-1, 3); s = q.max(0) - q.min(0); out.append((round(min(s[:2]), 1), round(max(s[:2]), 1), round(q[:, 2].min(), 1)))
    return sorted(out, reverse=True)


# overlaps that are meant to be there
INTENDED = {('Collar_blue_L', 'Tube_blue'), ('Collar_blue_R', 'Tube_blue'), ('Collar_red_L', 'Tube_red'), ('Collar_red_R', 'Tube_red')}
# slide_clear returns the smallest gap on the way, below zero when it collides
ASSERTS = '''
# base halves and splice bar
assert slide_clear(Base_right, Base_left, dir=(0,0,1), dist=50) >= 0, "right base half lowers onto the dovetails"
assert slide_clear(Base_right, Base_left, dir=(1,0,0), dist=2) < 0, "control: dovetails stop the halves pulling apart"
assert slide_clear(Splice_bar, Deck_left, dir=(0,-1,0), dist=150) >= 0, "splice bar slides on, left"
assert slide_clear(Splice_bar, Deck_right, dir=(0,-1,0), dist=150) >= 0, "splice bar slides on, right"
assert slide_clear(Splice_bar, Deck_left, dir=(0,0,-1), dist=2) < 0, "control: the bar cannot drop off"
# deck latches: pushed 1.3 the deck comes off, not pushed it is held
_L1 = platch(-90,1,1.3)
_L2 = platch(-90,-1,1.3)
_L3 = platch(90,1,1.3)
_L4 = platch(90,-1,1.3)
assert clearance(_L1, Base_left) >= 0, "pushed latch clears the base"
assert clearance(_L4, Base_right) >= 0, "pushed latch clears the base"
assert slide_clear(Deck_left, _L1, dir=(0,0,1), dist=80) >= 0, "deck passes pushed latch 1"
assert slide_clear(Deck_left, _L2, dir=(0,0,1), dist=80) >= 0, "deck passes pushed latch 2"
assert slide_clear(Deck_right, _L3, dir=(0,0,1), dist=80) >= 0, "deck passes pushed latch 3"
assert slide_clear(Deck_right, _L4, dir=(0,0,1), dist=80) >= 0, "deck passes pushed latch 4"
assert slide_clear(Deck_left, Deck_latch_1, dir=(0,0,1), dist=2) < 0, "control: latch 1 holds"
assert slide_clear(Deck_left, Deck_latch_2, dir=(0,0,1), dist=2) < 0, "control: latch 2 holds"
assert slide_clear(Deck_right, Deck_latch_3, dir=(0,0,1), dist=2) < 0, "control: latch 3 holds"
assert slide_clear(Deck_right, Deck_latch_4, dir=(0,0,1), dist=2) < 0, "control: latch 4 holds"
assert slide_clear(Deck_left, Base_left, dir=(0,0,1), dist=80) >= 0, "deck lifts off the base, left"
assert slide_clear(Deck_right, Base_right, dir=(0,0,1), dist=80) >= 0, "deck lifts off the base, right"
assert slide_clear(Deck_left, Display_clamp_L, dir=(0,0,1), dist=80) >= 0, "deck clears the displays"
# latches push in from under the base with the foot prong bent
_F1 = platch(-90,1,0,0.37)
_F2 = ulatch(-19,0,0.37)
assert slide_clear(_F1, Base_left, dir=(0,0,-1), dist=48) >= 0, "deck latch goes in from below"
assert slide_clear(_F2, Base_left, dir=(0,0,-1), dist=30) >= 0, "Uno latch goes in from below"
assert slide_clear(Deck_latch_1, Base_left, dir=(0,0,-1), dist=2) < 0, "control: the foot prong holds"
assert slide_clear(Uno_latch_1, Base_left, dir=(0,0,-1), dist=2) < 0, "control: the foot prong holds"
# Uno: left edge under the lip, then down past the bent latches
_uno = add([Uno_board, Uno_usb, Uno_jack, Uno_headers])
_U1 = ulatch(-19,1.05)
_U2 = ulatch(-5,1.05)
assert swing_clear(_uno, Base_left, origin=(-190.3,0,6.5), axis=(0,1,0), deg=-15) >= 0, "Uno tilts down into the base"
assert swing_clear(_uno, _U1, origin=(-190.3,0,6.5), axis=(0,1,0), deg=-15) >= 0, "Uno passes bent latch 1"
assert swing_clear(_uno, _U2, origin=(-190.3,0,6.5), axis=(0,1,0), deg=-15) >= 0, "Uno passes bent latch 2"
assert swing_clear(_uno, Uno_latch_1, origin=(-190.3,0,6.5), axis=(0,1,0), deg=-15) < 0, "control: latch 1 holds the Uno"
_ut = _uno | move(190.3,0,-6.5) | rot(0,-15,0) | move(-190.3,0,6.5)
assert slide_clear(_ut, Base_left, dir=(0.966,0,0.259), dist=12) >= 0, "tilted Uno slides out from the lip"
_sh = add([Shield_board, Shield_headers, Shield_button, Shield_power_terminal])
assert slide_clear(_sh, Uno_latch_1, dir=(0,0,1), dist=30) >= 0, "shield lifts off past latch 1"
assert slide_clear(_sh, Uno_usb, dir=(0,0,1), dist=30) >= 0, "shield clears the USB port"
# plugs
_usb = bx(-235,-196.75,7.6,19.6,-34.35,-22.85)
assert clearance(_usb, Base_left) >= 0.45, "12 x 11.5 USB plug body fits the wall opening"
assert slide_clear(_usb, Base_left, dir=(-1,0,0), dist=40) >= 0, "USB plug goes in and out"
assert clearance(cx(14.6,UZ+46,2.75,-230,-196), Base_left) < 0, "control: the wall blocks the Uno barrel jack"
assert clearance(Plug_shield_D2, Deck_left) >= 5, "room above the shield plugs, deck on"
assert clearance(Plug_data_D8, Deck_left) >= 5, "room above the data plugs, deck on"
assert clearance(Display_L_CLK, Deck_left) >= 1.2, "display wires clear the deck"
assert clearance(Display_L_GND, Deck_left) >= 1.2, "display wires clear the deck"
assert clearance(Display_R_VCC, Deck_left) >= 1.2, "display wires clear the deck"
assert clearance(Display_R_CLK, Deck_left) >= 1.2, "display wires clear the deck"
assert slide_clear(Plug_shield_D2, Shield_headers, dir=(0,0,1), dist=12) >= 0, "display plug pulls off"
assert slide_clear(Plug_data_D6_D7, Shield_headers, dir=(0,0,1), dist=12) >= 0, "data plug pulls off"
# energy bars and base levers
assert slide_clear(Bar_frame, Base_left, dir=(0,0,1), dist=60) >= 0, "bar frame lifts straight up, left"
assert slide_clear(Bar_frame, Base_right, dir=(0,0,1), dist=60) >= 0, "bar frame lifts straight up, right"
assert slide_clear(Bar_frame, Display_plug_R, dir=(0,0,1), dist=60) >= 0, "bar frame clears the display plug on the way"
assert slide_clear(Strip_bar_air, Bar_frame, dir=(-1,0,0), dist=140) >= 0, "air strip slides in from the left end"
assert slide_clear(Strip_bar_boil, Bar_frame, dir=(-1,0,0), dist=40) >= 0, "boiling strip slides in from the left end"
assert clearance(Bar_frame, Deck_left) >= 5, "bar frame clears the deck"
assert clearance(Bar_frame, Deck_latch_3) >= 5, "bar frame clears the front right latch"
assert clearance(Bar_frame, Deck_latch_1) >= 5, "bar frame clears the front left latch"
assert clearance(Bar_frame, Display_plug_R) >= 5, "bar frame clears the display plug"
assert slide_clear(Lever_connector_base_5V, Base_left, dir=(0,0,1), dist=60) >= 0, "base lever 5V drops in"
assert slide_clear(Lever_connector_base_GND, Base_left, dir=(0,0,1), dist=60) >= 0, "base lever GND drops in"
assert slide_clear(Connector_bar_2, Base_left, dir=(0,0,1), dist=60) >= 0, "base connector bar lifts off"
assert slide_clear(Connector_bar_1, Deck_left, dir=(0,0,-1), dist=30) >= 0, "deck connector bar comes off"
assert slide_clear(Display_clamp_L, Base_left, dir=(0,1,0), dist=20) >= 0, "display clamp goes on from inside"
assert slide_clear(Plug_shield_D9, Shield_headers, dir=(0,0,1), dist=12) >= 0, "bar plug pulls off"
# tank, in the order it is built
assert slide_clear(Tank_diffuser, Tank_body, dir=(0,0,1), dist=100) >= 0, "diffuser slides in from the top"
assert slide_clear(add([Link_tank_43_5v, Link_tank_43_data, Link_tank_43_gnd, Strip_tank_3, Strip_tank_4]), Tank_body, dir=(0,0,1), dist=100) >= 0, "light columns 3 and 4 drop in as a soldered pair"
assert slide_clear(add([Link_tank_21_5v, Link_tank_21_data, Link_tank_21_gnd, Strip_tank_1, Strip_tank_2]), Tank_body, dir=(0,0,1), dist=100) >= 0, "light columns 1 and 2 drop in as a soldered pair"
_rk = Tank_blades | move(0,0,8)
assert slide_clear(Tank_blades, Tank_body, dir=(0,0,1), dist=8) >= 0, "blade rack drops its feet into the floor"
assert slide_clear(_rk, Tank_body, dir=(0,-1,0), dist=60) >= 0, "blade rack goes in from the front"
_cl = Condenser_coil | move(0,0,1.45)
assert slide_clear(Condenser_coil, Tank_body, dir=(0,0,1), dist=1.4) >= 0, "coil drops into its hooks"
assert slide_clear(_cl, Tank_body, dir=(0,-1,0), dist=40) >= 0, "coil goes in from the front"
assert slide_clear(Condenser_coil, Tank_body, dir=(0,-1,0), dist=4) < 0, "control: the hooks hold the coil"
assert slide_clear(Tank_liquid, Tank_body, dir=(0,0,1), dist=110) >= 0, "tinted sheet drops in"
assert slide_clear(Tank_front, Tank_body, dir=(0,0,1), dist=110) >= 0, "front sheet drops in"
assert slide_clear(Tank_liquid_line, Tank_body, dir=(0,0,1), dist=60) >= 0, "liquid line drops in with the tinted sheet"
assert slide_clear(Tank_lid, Tank_body, dir=(0,-1,0), dist=60) >= 0, "lid slides in from the front"
assert slide_clear(Tank_lid, Tank_front, dir=(0,-1,0), dist=60) >= 0, "lid passes over the front sheet"
assert slide_clear(Tank_lid, Tank_diffuser, dir=(0,-1,0), dist=60) >= 0, "lid passes over the diffuser"
assert slide_clear(Tank_lid, Tank_body, dir=(0,0,1), dist=2) < 0, "control: the lid cannot lift"
assert slide_clear(Tank_body, Deck_left, dir=(0,0,1), dist=60) >= 0, "tank lowers onto the deck"
# tubes wait inside the cooler, the cooler goes down, then the tubes slide into the tank
_t1 = add([Tube_red, Strip_carrier_red, Strip_red]) | move(7,0,0)
_t2 = add([Tube_blue, Strip_carrier_blue, Strip_blue]) | move(7,0,0)
assert slide_clear(_t1, Tank_body, dir=(0,0,1), dist=120) >= 0, "red tube passes the tank, cooler going down"
assert slide_clear(_t2, Tank_body, dir=(0,0,1), dist=120) >= 0, "blue tube passes the tank, cooler going down"
assert slide_clear(_t1, Cooler_body, dir=(-1,0,0), dist=7) >= 0, "red tube slides in the cooler wall"
assert slide_clear(_t2, Cooler_body, dir=(-1,0,0), dist=7) >= 0, "blue tube slides in the cooler wall"
assert slide_clear(_t1, Tank_body, dir=(-1,0,0), dist=7) >= 0, "red tube slides into the tank wall"
assert slide_clear(_t2, Tank_body, dir=(-1,0,0), dist=7) >= 0, "blue tube slides into the tank wall"
assert slide_clear(Condenser_coil, _t1, dir=(-1,0,0), dist=1) >= 0, "coil end clears the red tube"
assert slide_clear(Tube_red, Condenser_coil, dir=(1,0,0), dist=7) >= 0, "red tube slides over the coil end"
assert slide_clear(Tube_blue, Condenser_coil, dir=(1,0,0), dist=7) >= 0, "blue tube slides over the coil end"
assert slide_clear(Cooler_fins, Cooler_body, dir=(0,0,-1), dist=110) >= 0, "fins slide in from below"
assert slide_clear(Cooler_body, Deck_right, dir=(0,0,1), dist=60) >= 0, "cooler lowers onto the deck"
_f1 = add([Cooler_fan_1, Cooler_fan_core_1])
assert slide_clear(_f1, Cooler_body, dir=(0,0,1), dist=20) >= 0, "fan sits on from above"
assert clearance(Cooler_fan_1, Cooler_fan_core_1) >= 0.3, "fan bearing gap"
assert slide_clear(Cooler_fan_1, Cooler_fan_core_1, dir=(0,0,1), dist=3) < 0, "control: the rotor cannot lift off"
assert swing_clear(Cooler_fan_1, Cooler_body, origin=(117,4,150), axis=(0,0,1), deg=360) >= 0.3, "fan turns freely over the roof"
'''
OUT = {'v': '(0,0,-1)', 'w': '(0,0,-1)', 'f': '(0,1,0)', 'r': '(-1,0,0)', 'h': '(0,1,0)', 'e': '(0,0,1)'}


def key_asserts():
    """Every snap key: pressed arms slide in and out of both parts; free arms do not."""
    t = ''
    for i, (kind, at, _, parts) in enumerate(B.KEYS):
        a = ','.join(map(str, at)); t += f'_K{i} = key{kind}({a}, K_D + 0.03)\n'
        for p in parts: t += f'assert slide_clear(_K{i}, {p}, dir={OUT[kind]}, dist=10) >= 0, "key {i + 1} goes in, {p}"\n'
        t += f'assert slide_clear(Snap_key_{i + 1:02d}, {parts[1]}, dir={OUT[kind]}, dist=1) < 0, "control: key {i + 1} holds {parts[1]}"\n'
    return t


DIRS = {'left': (-1, 0, 0), 'right': (1, 0, 0), 'up': (0, 0, 1), 'down': (0, 0, -1), 'front': (0, -1, 0), 'back': (0, 1, 0)}
def held(src, names):
    """Move each printed part 1 mm each way and list what it hits."""
    fixed = [n for n in names if n not in {w['name'] for w in B.wires} and not re.match(r'(Bubble|Drop|Resistor|Strip_(tank|bar|red|blue)|LED_)', n)]
    out = {}
    for n in [m for m in PRINT if not m.startswith('Snap')]:
        t = src + ''.join(f'\nMV_{d} = {n} | move({v[0]},{v[1]},{v[2]})' for d, v in DIRS.items())
        r = B.sculta(t, '--scene', '--critique', '--no-strict', name='held'); hit = {d: [] for d in DIRS}
        for c in r['lint']['contacts']:
            if c['kind'] != 'Intersecting': continue
            for a, b in ((c['a'], c['b']), (c['b'], c['a'])):
                if a.startswith('MV_') and b in fixed and b != n: hit[a[3:]].append(b)
        out[n] = hit
    return out


def run():
    src = B.source(); rep = {'parts': {}}
    for d in ('step', 'stl', 'out', 'renders'): os.makedirs(os.path.join(B.HERE, d), exist_ok=True)
    j = lambda *p: os.path.join(B.HERE, *p)
    a = B.sculta(src, '--scene', '--critique', '--out', j('datacool-model.glb'))
    names = list(a['parts']); lint = a['lint']
    nw = [n for n, p in a['parts'].items() if not p['watertight'] or p['non_manifold_edges']]
    print(len(names), 'solids in the assembly; not watertight:', nw or 'none', '; approximate booleans:', a['boolean_approximate'])
    hits = [(c['a'], c['b']) for c in lint['contacts'] if c['kind'] == 'Intersecting']
    vols = {}
    if hits:
        q = src + ''.join(f'\nXV_{i} = {x} | intersect({y})' for i, (x, y) in enumerate(hits))
        r = B.sculta(q, '--no-strict')
        vols = {h: r['parts'].get(f'XV_{i}', {}).get('volume', 0) for i, h in enumerate(hits)}
    bad = [h for h in hits if h not in INTENDED]
    print('pairs that overlap:', len(hits), '; intended:', len(hits) - len(bad)); [print('  ', 'INTENDED' if h in INTENDED else 'BAD', h, round(v, 3), 'mm3') for h, v in vols.items()]
    ka = key_asserts(); B.sculta(src + ASSERTS); B.sculta(src + '\n' + ka)
    print('assembly moves: all', ASSERTS.count('assert '), 'part checks and', ka.count('assert '), 'snap key checks pass')
    rep['clips'] = []
    for n, t, b, L, at, d, use, hook in CLIPS:
        k = at * (3 * L - at); e = 300 * t * d / k; f = 1500 * b * t ** 3 * d / (2 * at * k); ok = e <= LIMIT[use]
        rep['clips'].append(dict(clip=n, thickness=t, width=b, length=L, pushed_at=at, push=d, strain_pct=round(e, 2), limit_pct=LIMIT[use], used=use, hook_overlap=hook, push_force_N=round(f, 1), ok=ok)); print('  clip', rep['clips'][-1])
    rep['held'] = held(src, names)
    for n, h in rep['held'].items(): print('  held', n, '; free:', [d for d in h if not h[d]] or 'none')
    missing = [n for n in PRINT if n not in names]; assert not missing, missing
    for n, (rot, note, count) in PRINT.items():
        out = SAME.get(n, n)
        B.sculta(src + f'\nExport = {EXPR.get(n, n)}\n', '--out', j('step', out + '.step'), name=n)
        B.sculta(src + f'\nExport = {EXPR.get(n, n)} | rot({rot}) | align_z0(0) | align(x,center,0) | align(y,center,0)\n', '--out', j('stl', out + '.stl'), name=n)
        v = read_stl(j('stl', out + '.stl')); s = v.reshape(-1, 3).max(0) - v.reshape(-1, 3).min(0)
        c = ceilings(v)
        rep['parts'][n] = dict(size=s.round(1).tolist(), fits=bool(s[0] <= 220 and s[1] <= 220 and s[2] <= 220), manifold=manifold(v), step_solids=open(j('step', out + '.step')).read().count('MANIFOLD_SOLID_BREP('),
                               volume_cm3=round(a['parts'][n]['volume'] / 1000, 1), print=note, count=count, widest_bridge=[float(x) for x in c[0]] if c else None)
        print(f'{n:22s}', rep['parts'][n])
    cp = open(j('test-coupon.sculta'), encoding='utf8').read(); B.sculta(src + '\n' + cp + '\nExport = Coupon | align_z0(0)\n', '--out', j('stl', 'test-coupon.stl'), name='Coupon')
    v = read_stl(j('stl', 'test-coupon.stl')); s = v.reshape(-1, 3).max(0) - v.reshape(-1, 3).min(0); rep['coupon'] = dict(bodies=pieces(v), size=s.round(1).tolist(), manifold=manifold(v)); print('test coupon', rep['coupon'])
    rep['overlaps'] = [dict(a=h[0], b=h[1], mm3=round(v, 3), intended=h in INTENDED) for h, v in vols.items()]
    rep['solids'] = len(names); rep['not_watertight'] = nw; rep['lift_mm'] = {k: round(v) for k, v in B.lifts().items()}
    json.dump(rep, open(j('check-report.json'), 'w'), indent=1)
    print('printed volume cm3', round(sum(p['volume_cm3'] * p['count'] for p in rep['parts'].values())), 'GLB MB', round(os.path.getsize(j('datacool-model.glb')) / 1e6, 2))
    print('ALL OK' if not bad and not nw and rep['coupon']['manifold'] and rep['coupon']['bodies'] == 15 and all(c['ok'] for c in rep['clips']) and all(p['fits'] and p['manifold'] and p['step_solids'] == BODIES.get(n, 1) for n, p in rep['parts'].items()) else 'PROBLEMS')
