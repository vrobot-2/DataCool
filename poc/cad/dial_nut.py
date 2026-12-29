"""Printed nut for the load dial, only for a potentiometer that came without one.

    python dial_nut.py       checks it in the model, writes stl/Dial_nut_print.stl, step/Dial_nut_print.step, renders/dial-nut.png

Three plain rings to try; the metal M7 x 0.75 neck cuts its own thread. 1, 2 or 3 notches tell them apart, tightest first.
"""
import numpy as np, os
import build as B
from meshcheck import read_stl, manifold, pieces, overhangs

HOLES = [6.7, 6.8, 6.9]   # wide. The neck is 7.0 over its thread, about 6.1 in its grooves
HEIGHT = 3.0              # the neck stands 3.5 above the deck in the model, and the knob starts at 3.6
FLATS = 12                # outside width across the flats: fits a 12 mm spanner and stays hidden under the knob
LEAD = 0.5                # 45 degree lead-in at the bottom of the hole

def ring(hole, notches, x):   # stands on z 0, clamping face down
    r, c = hole / 2, f'at=({x},0,'
    spots = [f'box(1.2,1,{HEIGHT + 1},at=(0,{FLATS / 2 - .3},{HEIGHT / 2})) | rot(0,0,{60 * k}) | move({x},0,0)' for k in range(notches)]
    return (f'cyl({FLATS / 2}/cos(3.14159265/6),{HEIGHT},segs=6,{c}{HEIGHT / 2})) | cut(cyl({r}/cos(3.14159265/64),{HEIGHT + 1},segs=64,{c}{HEIGHT / 2})))'
            f' | cut(cone({r + LEAD + .1},{r},{LEAD + .1},segs=64,{c}{(LEAD - .1) / 2}))) | cut([{", ".join(spots)}])')

if __name__ == '__main__':
    j = lambda *p: os.path.join(B.HERE, *p); src = B.source()
    t = ''
    for i, h in enumerate(HOLES):
        t += f'''
_n{i} = {ring(h, i + 1, 0)} | move(DIAL[0],-DIAL[1],BH+0.15)
assert clearance(_n{i}, Dial_knob) >= 0.3, "the knob clears the printed nut, sticker underneath included"
assert clearance(_n{i}, add([Tank, Base_shell])) >= 0.1, "the printed nut lies on the deck and clears the tank"
assert clearance(_n{i}, Dial_pot) < 0, "control: the neck bites into the nut"
assert clearance(cv(DIAL[0],DIAL[1],DIAL_R+1,BH,BH+0.16) | cut(cv(DIAL[0],DIAL[1],4.1,BH-1,BH+1)), _n{i}) < 0, "it covers the hole in the deck"
assert clearance(_n{i}, cv(DIAL[0],DIAL[1],20,BH,BH+10) | cut(cv(DIAL[0],DIAL[1],7.5,BH-1,BH+11))) >= 0.4, "it stays hidden under the knob"'''
    B.sculta(src + t); print(t.count('assert'), 'checks pass')
    three = 'units("mm")\nDial_nut_print = add([' + ', '.join(f'({ring(h, i + 1, 17 * (i - 1))})' for i, h in enumerate(HOLES)) + ']) | mat("nut", color=(0.95,0.95,0.94), roughness=0.7)\n'
    for d, e in (('stl', 'stl'), ('step', 'step')): B.sculta(three, '--out', j(d, 'Dial_nut_print.' + e))
    B.sculta(three.replace('| mat(', '| rot(180,0,0) | mat('), '--scene', '--render', j('renders', 'dial-nut.png'), '--view', 'iso', '--size', '1200')   # seen from below, lead-in on top
    v = read_stl(j('stl', 'Dial_nut_print.stl')); print(np.ptp(v.reshape(-1, 3), 0).round(1).tolist(), 'mm; watertight', manifold(v), '; bodies', pieces(v), '; undersides', overhangs(v))
