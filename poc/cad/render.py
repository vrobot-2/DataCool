"""Preview pictures (Sculta's own renderer, CPU)."""
import os, re, sys
import build as B
src = B.source(); names = list(B.sculta(src)['parts'])
only = sys.argv[1:]   # e.g. python render.py part- close-   makes only pictures whose names start so
def shot(name, text, view, size=1600):
    if not only or name.startswith(tuple(only)): B.sculta(text, '--scene', '--render', os.path.join(B.HERE, 'renders', name + '.png'), '--view', view, '--size', str(size))
rm = lambda ns: '\n' + '\n'.join(f'del("{n}")' for n in ns) + '\n'
turn = lambda r, ns=names: '\n' + '\n'.join(f'{n} = {n} | rot({r})' for n in ns)
for v in ('iso', 'front', 'back', 'top'): shot('assembly' if v == 'iso' else 'assembly-' + v, src, v)
shot('assembly-back-iso', src + turn('0,0,180'), 'iso')
shot('underneath-covered', src + turn('180,0,0'), 'iso'); src += rm(['Bottom_plate']); names.remove('Bottom_plate'); shot('underneath', src + turn('180,0,0', names), 'iso'); keep = [n for n in names if n[:4] in ('Base', 'Disp', 'Uno_', 'Plug')]
shot('underneath-plugs', src + rm([n for n in names if n not in keep]) + turn('180,0,0', keep), 'iso')
shot('underneath-flat', src + turn('180,0,0', names), 'top')
for p, r in (('Base_shell', '180,0,0'), ('Tank', '0,0,0'), ('Cooler', '0,0,0')):
    one = src + rm([n for n in names if n != p])
    shot('part-' + p, one + (turn(r, [p]) if r != '0,0,0' else ''), 'iso')
shot('part-Tank-bottom', src + rm([n for n in names if n != 'Tank']) + turn('180,0,0', ['Tank']), 'iso')
shot('part-Tank-back', src + rm([n for n in names if n != 'Tank']) + turn('0,0,180', ['Tank']), 'iso')
# close-ups: everything outside a box is cut away
def close(name, keep, x, h, z, r='0,0,0', view='iso', hide=()):
    ks = [n for n in names if any(n.startswith(k) for k in keep) and n not in hide]
    t = src + rm([n for n in names if n not in ks]) + ''.join(f'\n{n} = {n} | intersect(bx({x[0]},{x[1]},{h[0]},{h[1]},{z[0]},{z[1]})) | rot({r})' for n in ks)
    shot(name, t, view, 1400)
close('close-coil-slots', ('Tank', 'Condenser'), (-85, -31), (82, 118.5), (-6, 22.5))
close('close-coil-side', ('Tank', 'Condenser'), (-73, -64.5), (82, 118.5), (-6, 24), view='right')
close('close-servers', ('Tank', 'Condenser'), (-112, -4), (40, 118.5), (-6, 23))
close('close-display-hold-empty', ('Base_shell',), (45, 119), (-1, 34), (26, 56), r='0,0,150')
close('close-display-hold', ('Base_shell', 'Display_board_R', 'Display_face_R', 'Display_chip_R', 'Display_pins_R', 'Display_plug_R'), (45, 119), (-1, 34), (26, 56), r='0,0,150')
close('close-tube-latch', ('Cooler', 'Tube'), (62, 80), (48, 118), (-24, 4), r='0,0,-120')
close('close-sleeve', ('Sleeve_red', 'Tube_red', 'Strip_red', 'LED_red_02', 'LED_red_03', 'LED_red_04'), (18, 72), (80, 106), (-26, -3), r='0,0,-60')
close('close-back-panel', ('Panel_tank',), (-113, -3), (39, 119), (-30, 0), r='0,0,0')
close('close-uno-snap', ('Base_shell', 'Uno_board', 'Uno_headers', 'Uno_icsp'), (-2, 53), (15, 41), (-6, 20), r='180,0,0')
close('close-uno-snap-side', ('Base_shell', 'Uno_board', 'Uno_headers'), (25, 53), (15, 41), (0, 20), view='left')
close('close-joint-cover', ('Joint_cover_1',), (-10, 0), (39, 119), (-24, 2), r='0,0,120')
src = B.source(); names = list(B.sculta(src)['parts'])
close('close-bottom-plate', ('Bottom_plate',), (-120, 120), (0, 20), (-55, 55))
close('close-cable-slots', ('Base_shell', 'Display_R', 'Lead', 'Data_a', 'Display_L'), (-45, 70), (0, 41), (-20, 34), r='180,0,0')
