"""Checks and exports. Run through build.py."""
import json, os, re
import numpy as np
import build as B
from meshcheck import read_stl, manifold, pieces, overhangs

PRINT = {'Base_shell': ('180,0,0', 'upside down, deck on the bed'), 'Scene': ('0,0,0', 'upright')}
# the crush ribs are meant to bite, on the display bodies and on the foot
INTENDED = {('Base_shell', 'Display_face_L'), ('Base_shell', 'Display_face_R'), ('Base_shell', 'Scene')}
# slide_clear returns the smallest gap on the way, below zero when it collides
ASSERTS = '''
# Uno: up onto the posts from below, USB end first through the wall
_uno = add([Uno_board, Uno_usb, Uno_jack, Uno_headers])
_u1 = _uno | move(0,0,-1.7)
_u2 = _u1 | move(0,-8,0)
assert slide_clear(_uno, Base_shell, dir=(0,0,-1), dist=1.7) >= 0, "Uno drops off its pins"
assert slide_clear(_u1, Base_shell, dir=(0,-1,0), dist=8) >= 0, "USB socket slides out of the wall"
assert slide_clear(_u2, Base_shell, dir=(0,0,-1), dist=45) >= 0, "Uno leaves through the open bottom"
assert slide_clear(_uno, Base_shell, dir=(0,-1,0), dist=1) < 0, "control: the pins stop the Uno moving forward"
assert slide_clear(_uno, Base_shell, dir=(0,1,0), dist=1) < 0, "control: the pins stop the Uno moving back"
assert slide_clear(_uno, Base_shell, dir=(0,0,1), dist=1) < 0, "control: the posts take the push of the plugs"
_usb = bx(UX+9.4,UX+21.4,18.75,30.25,-95,-56.6)
assert clearance(_usb, Base_shell) >= 0.4, "12 x 11.5 mm USB plug clears the wall"
# displays with their plugs already on: straight back out of the window, then down
_dl = add([Display_board_L, Display_face_L, Display_chip_L, Display_pins_L, Display_plug_L]) | move(0,3,0)
_dr = add([Display_board_R, Display_face_R, Display_chip_R, Display_pins_R, Display_plug_R]) | move(0,3,0)
_body = add([Display_face_L, Display_face_R]) | cut([bx(dx+s*15.1-0.2,dx+s*15.1+0.2,0,40,40,56) for dx in [-DX,DX] for s in [-1,1]])
assert slide_clear(_body, Base_shell, dir=(0,1,0), dist=11) >= 0, "display bodies slide in, only the crush ribs touch"
_back = add([Display_board_L, Display_chip_L, Display_pins_L, Display_plug_L, Display_board_R, Display_chip_R, Display_pins_R, Display_plug_R])
assert slide_clear(_back, Base_shell, dir=(0,1,0), dist=11) >= 0, "boards with plugs on go in from behind"
_dl2 = _dl | move(0,8,0)
_dr2 = _dr | move(0,8,0)
assert slide_clear(_dl2, Base_shell, dir=(0,0,-1), dist=45) >= 0, "left display leaves through the bottom"
assert slide_clear(_dr2, Base_shell, dir=(0,0,-1), dist=45) >= 0, "right display leaves through the bottom"
assert slide_clear(add([_dl2, _dr2]), _uno, dir=(0,0,-1), dist=45) >= 0, "displays pass the Uno"
assert slide_clear(Display_plug_L, add([Base_shell, Display_pins_L, Display_board_L, Display_chip_L]), dir=(1,0,0), dist=7) >= 0, "left plug also goes on in place"
assert slide_clear(Display_plug_R, add([Base_shell, Display_pins_R, Display_board_R, Display_chip_R]), dir=(1,0,0), dist=7) >= 0, "right plug also goes on in place"
# room for other boards. Boxes: board 43 x 25; plugs in front with pin height 2 to 5; plugs behind; solder joints; straight pins; each on both edges
def both(dx,a,b,h0,h1,z0,z1) = add([bx(dx+a,dx+b,h0,h1,z0,z1), bx(dx-b,dx-a,h0,h1,z0,z1)])
_front = add([both(dx,18.3,36,13.4,24.6,BB+0.05,BB+6.3) for dx in [-DX,DX]])
_rear = add([both(dx,18,36,13.4,24.6,28,45) for dx in [-DX,DX]])
_big = add([bx(dx-21.5,dx+21.5,DH-12.5,DH+12.5,44.9,BB-0.02) for dx in [-DX,DX]])
assert clearance(_front, Base_shell) >= 0.8, "front header and plugs, left or right edge"
assert clearance(_rear, Base_shell) >= 1, "rear header, straight pins or solder joints, left or right edge"
assert clearance(_big, Base_shell) >= 0, "boards up to 43 x 25"
assert clearance(add([_front, _rear]), add([_uno, Plug_D2, Plug_ICSP_5V, Plug_GND_R])) >= 5, "clear of the Uno and its plugs"
assert slide_clear(Display_face_L, Base_shell, dir=(0,0,-1), dist=1) < 0, "control: the window carries the display"
assert slide_clear(Display_board_L, Base_shell, dir=(0,-1,0), dist=1) < 0, "control: the ribs stop the board"
# scene: straight down into the deck. _core is the scene without its crush ribs
assert slide_clear(_core, Base_shell, dir=(0,0,1), dist=60) >= 0, "scene lowers straight into the deck"
assert slide_clear(Scene, Base_shell, dir=(0,0,1), dist=1) < 0, "control: the ribs bite"
assert slide_clear(_core, Base_shell, dir=(0,0,-1), dist=0.3) < 0, "control: the seat stops the scene"
assert slide_clear(_core, Base_shell, dir=(1,0,0), dist=0.5) < 0, "control: located in x"
assert slide_clear(_core, Base_shell, dir=(0,1,0), dist=0.5) < 0, "control: located in z"
assert clearance(Scene, Uno_board) >= 3, "foot stays 3 mm above the Uno, room for solder tails"
assert clearance(Base_shell, bx(UX+1.3,UX+3.8,UY+0.1,UY+2.2,-31.7,14.3) | add([bx(UX+49.5,UX+52.1,UY+0.1,UY+2.2,-23.6,14.5), bx(UX+21,UX+30,UY+0.1,UY+2.2,12,17.8)])) >= 0, "header solder tails clear the frame"
# tubes: up and back along the slots
assert slide_clear(Tube_red, Scene, dir=(0,0.70711,0.70711), dist=40) >= 0, "red tube slides in from the back"
assert slide_clear(Tube_blue, Scene, dir=(0,0.70711,0.70711), dist=40) >= 0, "blue tube slides in from the back"
assert slide_clear(Tube_blue, Tube_red, dir=(0,0.70711,0.70711), dist=40) >= 0, "blue tube passes the red tube"
assert slide_clear(Tube_red, Scene, dir=(0,1,0), dist=3) < 0, "control: a straight pull back does not free the tube"
assert slide_clear(Tube_red, Scene, dir=(0,0,-1), dist=1) < 0, "control: tube carried"
assert slide_clear(Tube_red, Scene, dir=(1,0,0), dist=1) < 0, "control: tube stopped on the right"
assert slide_clear(Tube_red, Scene, dir=(-1,0,0), dist=1) < 0, "control: tube stopped on the left"
# strips
_t1 = add([Strip_tank_1, LED_tank_01, LED_tank_02, LED_tank_03, LED_tank_04]) | move(0.5,0,0)
assert slide_clear(_t1, Scene, dir=(0,1,0), dist=20) >= 0, "tank strip 1 goes in from the back, then 0.5 to the left"
_t2 = add([Strip_tank_2, LED_tank_05, LED_tank_06, LED_tank_07, LED_tank_08]) | move(0.5,0,0)
assert slide_clear(_t2, Scene, dir=(0,1,0), dist=20) >= 0, "tank strip 2 goes in from the back, then 0.5 to the left"
_t3 = add([Strip_tank_3, LED_tank_09, LED_tank_10, LED_tank_11, LED_tank_12]) | move(0.5,0,0)
assert slide_clear(_t3, Scene, dir=(0,1,0), dist=20) >= 0, "tank strip 3 goes in from the back, then 0.5 to the left"
_led = add([LED_tank_01, LED_tank_02, LED_tank_03, LED_tank_04, LED_tank_05, LED_tank_06, LED_tank_07, LED_tank_08, LED_tank_09, LED_tank_10, LED_tank_11, LED_tank_12])
_led5 = _led | move(0.5,0,0)
assert slide_clear(_led, Scene, dir=(0,-1,0), dist=0.55) >= 0, "LEDs can sit in the thin spots"
assert slide_clear(_led5, Scene, dir=(0,-1,0), dist=0.55) >= 0, "also while the strip is 0.5 to the right, going in"
assert slide_clear(_led, Scene, dir=(0,-1,0), dist=0.75) < 0, "control: white is left in front of the LEDs"
assert slide_clear(Strip_tank_2, Scene, dir=(0,1,0), dist=1) < 0, "control: the lip holds the strip"
assert slide_clear(Link_12_5v, Scene, dir=(0,1,0), dist=25) >= 0, "link 12 5v drops in from the back"
assert slide_clear(Link_12_data, Scene, dir=(0,1,0), dist=25) >= 0, "link 12 data drops in from the back"
assert slide_clear(Link_12_gnd, Scene, dir=(0,1,0), dist=25) >= 0, "link 12 gnd drops in from the back"
assert slide_clear(Link_23_5v, Scene, dir=(0,1,0), dist=25) >= 0, "link 23 5v drops in from the back"
assert slide_clear(Link_23_data, Scene, dir=(0,1,0), dist=25) >= 0, "link 23 data drops in from the back"
assert slide_clear(Link_23_gnd, Scene, dir=(0,1,0), dist=25) >= 0, "link 23 gnd drops in from the back"
assert slide_clear(Strip_red, Tube_red, dir=(-1,0,0), dist=80) >= 0, "strip slides into its tube"
# coil
_cl = Condenser_coil | move(0,0,2.1)
assert slide_clear(Condenser_coil, Scene, dir=(0,0,1), dist=2.1) >= 0, "coil lifts out of its hooks"
assert slide_clear(_cl, Scene, dir=(0,-1,0), dist=20) >= 0, "coil comes out to the front"
assert slide_clear(Condenser_coil, Scene, dir=(0,-1,0), dist=3) < 0, "control: the hooks hold the coil"
# wires stay inside the base
assert clearance(add([Display_L_CLK, Display_L_DIO, Display_L_VCC, Display_L_GND]), Base_shell) >= 0.8, "left display wires clear the base"
assert clearance(add([Display_R_CLK, Display_R_DIO, Display_R_VCC, Display_R_GND]), Base_shell) >= 0.8, "right display wires clear the base"
assert clearance(Lead_5v, _core) >= 0.05, "LED wires pass the hole in the foot and lie on its floor"
assert clearance(Data_b, _core) >= 0.05, "LED wires pass the hole in the foot and lie on its floor"
assert clearance(Lead_gnd, _core) >= 0.05, "LED wires pass the hole in the foot and lie on its floor"
'''
PLUGS = [('Uno_headers', p, d) for p, d in (('Plug_D2', '(0,0,-1)'), ('Plug_D6', '(0,0,-1)'), ('Plug_IOREF', '(0,0,-1)'), ('Plug_5V', '(0,0,-1)'))] + [('Base_shell', p, '(0,0,-1)') for p in ('Plug_D2', 'Plug_D3', 'Plug_D4', 'Plug_D5', 'Plug_D6', 'Plug_GND_L', 'Plug_IOREF', 'Plug_5V', 'Plug_GND_LED', 'Plug_GND_R', 'Plug_ICSP_5V')]


def run():
    j = lambda *p: os.path.join(B.HERE, *p); rep = {'parts': {}}; src = B.source()
    for d in ('step', 'stl', 'renders'): os.makedirs(j(d), exist_ok=True)
    a = B.sculta(src, '--scene', '--critique', '--out', j('datacool-model.glb')); names = list(a['parts'])
    nw = [n for n, p in a['parts'].items() if not p['watertight'] or p['non_manifold_edges']]
    print(len(names), 'solids; not watertight:', nw or 'none', '; approximate booleans:', a['boolean_approximate'])
    hits = [(c['a'], c['b']) for c in a['lint']['contacts'] if c['kind'] == 'Intersecting']; vols = {}
    if hits:
        r = B.sculta(src + ''.join(f'\nXV_{i} = {x} | intersect({y})' for i, (x, y) in enumerate(hits)), '--no-strict')
        vols = {h: r['parts'].get(f'XV_{i}', {}).get('volume', 0) for i, h in enumerate(hits)}
    bad = [h for h in hits if h not in INTENDED]
    for h, v in vols.items(): print('  overlap', 'BAD' if h in bad else 'intended', h, round(v, 3), 'mm3')
    t = ASSERTS + ''.join(f'assert slide_clear({p}, {o}, dir={d}, dist=20) >= 0, "{p} pulls off"\n' for o, p, d in PLUGS)
    B.sculta(src + t); print('assembly moves: all', t.count('assert '), 'checks pass')
    for n, (rot, note) in PRINT.items():
        B.sculta(src + f'\nExport = {n}\n', '--out', j('step', n + '.step'), name=n)
        B.sculta(src + f'\nExport = {n} | rot({rot}) | align_z0(0) | align(x,center,0) | align(y,center,0)\n', '--out', j('stl', n + '.stl'), name=n)
        v = read_stl(j('stl', n + '.stl')); s = np.ptp(v.reshape(-1, 3), 0); p = a['parts'][n]
        rep['parts'][n] = dict(size=s.round(1).tolist(), fits_245=bool(s.max() <= 245), manifold=manifold(v), bodies=pieces(v), step_solids=open(j('step', n + '.step')).read().count('MANIFOLD_SOLID_BREP('),
                               volume_cm3=round(p['volume'] / 1000, 1), grams_if_solid=round(p['volume'] / 1000 * 1.24), print=note, overhangs=overhangs(v))
        q = rep['parts'][n]; print(n, {k: x for k, x in q.items() if k != 'overhangs'}); [print('   flat or steep underside', o) for o in q['overhangs']]
    ok = not bad and not nw and all(p['fits_245'] and p['manifold'] and p['bodies'] == 1 and p['step_solids'] == 1 for p in rep['parts'].values())
    rep.update(solids=len(names), not_watertight=nw, overlaps=[dict(a=h[0], b=h[1], mm3=round(v, 3), intended=h in INTENDED) for h, v in vols.items()], assembly_checks=t.count('assert '), wire_gap_mm=round(float(B.check_wires()[1]), 2), ok=ok)
    json.dump(rep, open(j('check-report.json'), 'w'), indent=1)
    print('GLB MB', round(os.path.getsize(j('datacool-model.glb')) / 1e6, 2)); print('ALL OK' if ok else 'PROBLEMS')
