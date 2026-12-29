"""Preview pictures (Sculta's own renderer, CPU)."""
import os, re
import build as B
src = B.source(); names = list(B.sculta(src)['parts'])
def shot(name, text, view, size=1600): B.sculta(text, '--scene', '--render', os.path.join(B.HERE, 'renders', name + '.png'), '--view', view, '--size', str(size))
rm = lambda ns: '\n' + '\n'.join(f'del("{n}")' for n in ns) + '\n'
turn = lambda r, ns=names: '\n' + '\n'.join(f'{n} = {n} | rot({r})' for n in ns)
for v in ('iso', 'front', 'back', 'top'): shot('assembly' if v == 'iso' else 'assembly-' + v, src, v)
shot('assembly-back-iso', src + turn('0,0,180'), 'iso')
shot('underneath', src + turn('180,0,0'), 'iso'); keep = [n for n in names if n[:4] in ('Base', 'Disp', 'Uno_', 'Plug')]
shot('underneath-plugs', src + rm([n for n in names if n not in keep]) + turn('180,0,0', keep), 'iso')
shot('underneath-flat', src + turn('180,0,0'), 'top')
for p, r in (('Base_shell', '180,0,0'), ('Scene', '0,0,0')):
    one = src + rm([n for n in names if n != p])
    shot('part-' + p, one + (turn(r, [p]) if r != '0,0,0' else ''), 'iso')
shot('part-Scene-bottom', src + rm([n for n in names if n != 'Scene']) + turn('180,0,0', ['Scene']), 'iso')
shot('part-Scene-back', src + rm([n for n in names if n != 'Scene']) + turn('0,0,180', ['Scene']), 'iso')
