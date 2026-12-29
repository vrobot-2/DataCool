"""Checks and exports. Run through build.py."""
import json, os, re, struct
import numpy as np
import build as B

UP = '0,0,0'; FLIP = '180,0,0'
# print rotation, how many to print, note
PRINT = {
    'Base_left': (UP, 'floor down', 1), 'Base_right': (UP, 'floor down', 1),
    'Display_clamp_L': ('90,0,0', 'flat', 1), 'Display_clamp_R': ('90,0,0', 'flat', 1),
    'Deck_left': (FLIP, 'top face down', 1), 'Deck_right': (FLIP, 'top face down', 1), 'Splice_bar': (UP, 'channel up', 1), 'Connector_bar': (UP, 'flat', 1),
    'Data_hall': ('-90,0,0', 'back wall down', 1), 'Tank_foot': (UP, 'blades up', 1), 'Tank_lid': (FLIP, 'top face down', 1),
    'Tube_post': ('0,-90,0', 'on its left face', 1), 'Collar_red_L': ('0,-90,0', 'on its end', 1), 'Collar_red_R': ('0,-90,0', 'on its end', 1),
    'Collar_blue_L': ('0,-90,0', 'on its end', 1), 'Collar_blue_R': ('0,-90,0', 'on its end', 1),
    'Strip_carrier_red': ('90,0,0', 'flat face down', 1), 'Strip_carrier_blue': ('90,0,0', 'flat face down', 1),
    'Plant_room': (UP, 'open side down', 1), 'Exchanger_core': ('-90,0,0', 'back plate down', 1),
    'Street_pipe_amber': (UP, 'flat', 1), 'Street_pipe_blue': (UP, 'flat', 1), 'City_row_back': (UP, 'open side down', 1), 'City_row_front': (UP, 'open side down', 1),
    'Deck_latch_1': ('0,90,0', 'lying flat, PETG', 4), 'Uno_latch_1': ('90,0,0', 'lying flat, PETG', 2), 'Snap_key_01': ('90,0,0', 'lying flat, PETG', len(B.KEYS)),
}
SAME = {'Deck_latch_1': 'Deck_latch', 'Uno_latch_1': 'Uno_latch', 'Snap_key_01': 'Snap_key'}   # file names of repeated parts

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
assert clearance(Plug_data_D8_D9, Deck_left) >= 5, "room above the data plugs, deck on"
assert clearance(Display_L_CLK, Deck_left) >= 1.2, "display wires clear the deck"
assert clearance(Display_L_GND, Deck_left) >= 1.2, "display wires clear the deck"
assert clearance(Display_R_VCC, Deck_left) >= 1.2, "display wires clear the deck"
assert clearance(Display_R_CLK, Deck_left) >= 1.2, "display wires clear the deck"
assert slide_clear(Plug_shield_D2, Shield_headers, dir=(0,0,1), dist=12) >= 0, "display plug pulls off"
assert slide_clear(Plug_data_D6_D7, Shield_headers, dir=(0,0,1), dist=12) >= 0, "data plug pulls off"
# scenery
assert slide_clear(Tube_red, Data_hall, dir=(-1,0,0), dist=30) >= 0, "red tube slides into the hall"
assert slide_clear(Tube_blue, Data_hall, dir=(-1,0,0), dist=30) >= 0, "blue tube slides into the hall"
assert slide_clear(Tube_red, Plant_room, dir=(-1,0,0), dist=30) >= 0, "red tube leaves the plant room"
assert slide_clear(Tube_blue, Plant_room, dir=(-1,0,0), dist=30) >= 0, "blue tube leaves the plant room"
_tr = Tube_red | move(-30,0,0)
_tb = Tube_blue | move(-30,0,0)
assert slide_clear(Plant_room, _tr, dir=(0,0,1), dist=130) >= 0, "plant room lowers past the red tube"
assert slide_clear(Plant_room, _tb, dir=(0,0,1), dist=130) >= 0, "plant room lowers past the blue tube"
assert slide_clear(Exchanger_core, Plant_room, dir=(0,0,-1), dist=70) >= 0, "exchanger core slides up into the plant room"
_tf = Tank_foot | move(0,0,8)
assert slide_clear(_tf, Tube_red, dir=(0,-1,0), dist=80) >= 0, "tank foot goes in after the red tube"
assert slide_clear(_tf, Tube_blue, dir=(0,-1,0), dist=80) >= 0, "tank foot goes in after the blue tube"
assert slide_clear(Tank_foot, Data_hall, dir=(0,0,1), dist=8) >= 0, "tank foot lifts inside the hall"
assert slide_clear(_tf, Data_hall, dir=(0,-1,0), dist=80) >= 0, "tank foot slides out to the front"
assert slide_clear(Tank_front, Tank_foot, dir=(0,0,1), dist=60) >= 0, "front acrylic drops into its groove"
assert slide_clear(Tank_left, Tank_foot, dir=(0,0,1), dist=60) >= 0, "side acrylic drops into its groove"
assert slide_clear(Tank_lid, Tank_front, dir=(0,0,1), dist=10) >= 0, "lid lifts off"
assert slide_clear(City_row_back, Street_pipe_amber, dir=(0,0,1), dist=20) >= 0, "back row lowers over the pipes"
assert slide_clear(City_row_front, Street_pipe_blue, dir=(0,0,1), dist=20) >= 0, "front row lowers over the pipes"
assert slide_clear(Strip_tank, Deck_left, dir=(1,0,0), dist=10) >= 0, "tank strip slides in its tunnel"
assert slide_clear(Strip_city_back, Deck_right, dir=(-1,0,0), dist=20) >= 0, "city strip slides in its tunnel"
assert slide_clear(Display_clamp_L, Base_left, dir=(0,1,0), dist=20) >= 0, "display clamp goes on from inside"
assert slide_clear(Connector_bar, Deck_left, dir=(0,0,-1), dist=30) >= 0, "connector bar comes off"
'''
OUT = {'v': '(0,0,-1)', 'w': '(0,0,-1)', 'f': '(0,1,0)', 'r': '(-1,0,0)'}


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
    fixed = [n for n in names if n not in {w['name'] for w in B.wires} and not re.match(r'(Bubble|Resistor|Strip_(tank|city|red|blue)|LED_)', n)]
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
        B.sculta(src + f'\nExport = {n}\n', '--out', j('step', out + '.step'), name=n)
        B.sculta(src + f'\nExport = {n} | rot({rot}) | align_z0(0) | align(x,center,0) | align(y,center,0)\n', '--out', j('stl', out + '.stl'), name=n)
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
    print('ALL OK' if not bad and not nw and rep['coupon']['manifold'] and rep['coupon']['bodies'] == 9 and all(c['ok'] for c in rep['clips']) and all(p['fits'] and p['manifold'] and p['step_solids'] == 1 for p in rep['parts'].values()) else 'PROBLEMS')
