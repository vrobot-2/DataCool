"""Printed tube: an option that replaces the clear tube and its sleeve.

    python light_tube.py       checks it in the model, writes stl/Light_tube.stl, step/Light_tube.step, renders/light-tube*.png

The shape is ltube() in src/2b_sleeve.sculta, its settings are LT_... at the top of src/0_common.sculta.
"""
import os
import numpy as np
import build as B
from meshcheck import read_stl, manifold, pieces, overhangs

def checks(names):
    near = [n for n in names if n.startswith(('Strip_red', 'Strip_blue', 'LED_red', 'LED_blue', 'Link_red', 'Link_3_red'))]
    t = 'Light_red = ltube(HOT)\nLight_blue = ltube(COLD)\n_lit = add([Strip_red, LED_red_01, LED_red_02, LED_red_03, LED_red_04])\n_bump = add([Tank, Cooler]) | cut(_core)\n'
    for c in ('red', 'blue'):
        t += ''.join(f'assert clearance(Light_{c}, {n}) >= 0, "{n} fits in the {c} printed tube"\n' for n in near)
        t += f'assert slide_clear(Light_{c}, _core, dir=(0,0.70711,0.70711), dist=40) >= 0, "{c} printed tube goes in from the back"\n'
        t += f'assert clearance(Light_{c}, _bump) < 0, "control: the spring arms press on the {c} printed tube"\n'
        t += f'assert clearance(Light_{c}, Base_shell) >= 1, "{c} printed tube clears the base"\n'
    return t + '''assert slide_clear(Light_blue, Light_red, dir=(0,0.70711,0.70711), dist=40) >= 0, "blue passes red"
assert slide_clear(_lit, Light_red, dir=(1,0,0), dist=85) >= 0, "strip with its LEDs slides right through"
assert slide_clear(_lit, Light_red, dir=(0,-1,0), dist=1) < 0, "control: the lips hold the strip on the flat"
assert slide_clear(_lit, Light_red, dir=(0,0,1), dist=1) < 0, "control: the strip cannot shift up"
'''

if __name__ == '__main__':
    j = lambda *p: os.path.join(B.HERE, *p); src = B.source(); names = list(B.sculta(src)['parts'])
    t = checks(names); B.sculta(src + t); print(t.count('assert'), 'checks pass')
    rm = lambda ns: '\n' + '\n'.join(f'del("{n}")' for n in ns) + '\n'
    one = src + '\nLight_tube = ltube(HOT)\n' + rm(names); out = one + 'Light_tube = Light_tube | rot(0,90,0)\n'
    r = B.sculta(out, '--out', j('stl', 'Light_tube.stl')); B.sculta(out, '--out', j('step', 'Light_tube.step'))
    v = read_stl(j('stl', 'Light_tube.stl')); vol = r['parts']['Light_tube']['volume']
    print('tube', np.ptp(v.reshape(-1, 3), 0).round(1).tolist(), 'mm;', round(vol / 1000 * 1.24, 1), 'g; watertight', manifold(v), '; bodies', pieces(v), '; undersides', overhangs(v))
    pic = lambda n, s, view='iso': B.sculta(s, '--scene', '--render', j('renders', n + '.png'), '--view', view, '--size', '1400')
    pic('light-tube', one + 'Light_tube = Light_tube | intersect(bx(18,72,80,106,-26,-3)) | rot(0,0,-60)\n')
    pic('light-tube-model', src + rm([n for n in names if n.startswith(('Tube_', 'Sleeve_'))]) + 'Light_red = ltube(HOT)\nLight_blue = ltube(COLD)\n')
