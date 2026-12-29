"""Checks and exports. Run through build.py."""
import json, os, re, struct
import numpy as np
import build as B

UP = '0,0,0'; FLIP = '180,0,0'
# print rotation, how many to print, note
PRINT = {
    'Base_left': (UP, 'floor down'), 'Base_right': (UP, 'floor down'),
    'Display_clamp_L': ('90,0,0', 'flat'), 'Display_clamp_R': ('90,0,0', 'flat'),
    'Deck_left': (FLIP, 'top face down'), 'Deck_right': (FLIP, 'top face down'), 'Splice_bar': (UP, 'pins up'),
    'Strip_tray_tank': (UP, 'floor down'), 'Strip_tray_city_back': (UP, 'floor down'), 'Strip_tray_city_front': (UP, 'floor down'),
    'Data_hall': ('-90,0,0', 'back wall down'), 'Fan_cap_1': (FLIP, 'outer face down'), 'Fan_cap_2': (FLIP, 'outer face down'), 'Fan_cap_3': (FLIP, 'outer face down'),
    'Tank_foot': (UP, 'recess up'), 'Tank_lid': (FLIP, 'top face down'), 'Blade_rack': (UP, 'rails down'),
    'Tube_post': ('0,-90,0', 'on its left face'), 'Collar_red_L': ('0,-90,0', 'on its end'), 'Collar_red_R': ('0,-90,0', 'on its end'),
    'Collar_blue_L': ('0,-90,0', 'on its end'), 'Collar_blue_R': ('0,-90,0', 'on its end'),
    'Strip_carrier_red': ('90,0,0', 'flat face down'), 'Strip_carrier_blue': ('90,0,0', 'flat face down'),
    'Plant_room': (UP, 'open side down'), 'Exchanger_core': ('-90,0,0', 'back plate down'),
    'Street_pipe_amber': (UP, 'flat'), 'Street_pipe_blue': (UP, 'flat'),
    **{f'Building_{i}': (UP, 'open side down') for i in range(1, 7)},
}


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
assert slide_clear(Tube_red, Data_hall, dir=(-1,0,0), dist=30) >= 0, "red tube slides into the hall"
assert slide_clear(Tube_blue, Data_hall, dir=(-1,0,0), dist=30) >= 0, "blue tube slides into the hall"
assert slide_clear(Tube_red, Plant_room, dir=(-1,0,0), dist=30) >= 0, "red tube leaves the plant room"
assert slide_clear(Tube_blue, Plant_room, dir=(-1,0,0), dist=30) >= 0, "blue tube leaves the plant room"
_tr = Tube_red | move(-30,0,0)
_tb = Tube_blue | move(-30,0,0)
assert slide_clear(Tube_red, Data_hall, dir=(1,0,0), dist=20) >= 0, "red tube comes out of the hall to the right"
assert slide_clear(Tube_blue, Data_hall, dir=(1,0,0), dist=20) >= 0, "blue tube comes out of the hall to the right"
assert slide_clear(Plant_room, _tr, dir=(0,0,1), dist=130) >= 0, "plant room lowers past the red tube"
assert slide_clear(Plant_room, _tb, dir=(0,0,1), dist=130) >= 0, "plant room lowers past the blue tube"
assert slide_clear(_tr, Tank_foot, dir=(1,0,0), dist=30) >= 0, "red tube clears the tank foot"
assert slide_clear(_tb, Tank_foot, dir=(1,0,0), dist=30) >= 0, "blue tube clears the tank foot"
assert slide_clear(Tank_foot, Data_hall, dir=(0,0,1), dist=12) >= 0, "tank foot lifts over the hall rails"
assert slide_clear(Tube_red, Tank_foot, dir=(1,0,0), dist=1) >= 0, "tube clear of tank"
assert slide_clear(Deck_left, Display_clamp_L, dir=(0,0,1), dist=60) >= 0, "deck clears the displays"
assert slide_clear(Strip_tray_tank, Pico_board, dir=(0,0,1), dist=60) >= 0, "tray clears the Pico"
assert slide_clear(Tube_red, Plant_room, dir=(1,0,0), dist=10) < 0, "control: this one must collide"
assert slide_clear(Base_left, Base_right, dir=(-1,0,0), dist=10) >= 0, "base halves slide apart"
assert slide_clear(Deck_left, Base_left, dir=(0,0,1), dist=60) >= 0, "deck lifts off"
assert slide_clear(Deck_right, Base_right, dir=(0,0,1), dist=60) >= 0, "deck lifts off"
'''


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
    B.sculta(src + ASSERTS); print('assembly moves: all', ASSERTS.count('assert '), 'slide checks pass')
    missing = [n for n in PRINT if n not in names]; assert not missing, missing
    for n, (rot, note) in PRINT.items():
        B.sculta(src + f'\nExport = {n}\n', '--out', j('step', n + '.step'), name=n)
        B.sculta(src + f'\nExport = {n} | rot({rot}) | align_z0(0) | align(x,center,0) | align(y,center,0)\n', '--out', j('stl', n + '.stl'), name=n)
        v = read_stl(j('stl', n + '.stl')); s = v.reshape(-1, 3).max(0) - v.reshape(-1, 3).min(0)
        c = ceilings(v)
        rep['parts'][n] = dict(size=s.round(1).tolist(), fits=bool(s[0] <= 220 and s[1] <= 220 and s[2] <= 220), manifold=manifold(v), step_solids=open(j('step', n + '.step')).read().count('MANIFOLD_SOLID_BREP('),
                               volume_cm3=round(a['parts'][n]['volume'] / 1000, 1), print=note, widest_bridge=[float(x) for x in c[0]] if c else None)
        print(f'{n:22s}', rep['parts'][n])
    rep['overlaps'] = [dict(a=h[0], b=h[1], mm3=round(v, 3), intended=h in INTENDED) for h, v in vols.items()]
    rep['solids'] = len(names); rep['not_watertight'] = nw; rep['lift_mm'] = {k: round(v) for k, v in B.lifts().items()}
    json.dump(rep, open(j('check-report.json'), 'w'), indent=1)
    print('printed volume cm3', round(sum(p['volume_cm3'] for p in rep['parts'].values())), 'GLB MB', round(os.path.getsize(j('datacool-model.glb')) / 1e6, 2))
    print('ALL OK' if not bad and not nw and all(p['fits'] and p['manifold'] and p['step_solids'] == 1 for p in rep['parts'].values()) else 'PROBLEMS')
