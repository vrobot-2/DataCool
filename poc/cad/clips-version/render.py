"""Preview pictures (Sculta's own renderer, CPU)."""
import os, re, sys
import build as B
os.makedirs(os.path.join(B.HERE, 'renders'), exist_ok=True)
src = B.source(); a = B.sculta(src); names = list(a['parts'])
deck = [m[1] for m in re.finditer(r'^(\w+) = .*group\("Deck"\)$', src, re.M) if m[1] in names]
base = [n for n in names if n not in deck]
def shot(name, text, view, size=1600): B.sculta(text, '--scene', '--render', os.path.join(B.HERE, 'renders', name + '.png'), '--view', view, '--size', str(size))
rm = lambda ns: '\n' + '\n'.join(f'del("{n}")' for n in ns) + '\n'
shot('assembly', src, 'iso'); shot('assembly-front', src, 'front'); shot('assembly-back', src, 'back')
shot('open-base', src + rm(deck), 'iso'); shot('open-base-top', src + rm(deck), 'top')
tank = re.compile(r'(Tank_|Blade|Bubble|Drop|Condenser|Collar_\w+_L|Tube_|Strip_carrier|Strip_(red|blue|tank)|LED_(red|blue|tank))')
rest = [n for n in names if not tank.match(n)]
shot('tank-front', src + rm(rest), 'front'); shot('tank', src + rm(rest), 'iso')
inside = [n for n in names if n not in ('Tank_front', 'Tank_liquid', 'Tank_lid', 'Tank_liquid_line', 'Tank_diffuser', 'Tank_blades') and (n.startswith(('Tank_body', 'Strip_tank', 'LED_tank', 'Link_tank', 'Lead_tank', 'Data_tank_b', 'Condenser')))]
shot('tank-lights', src + rm([n for n in names if n not in inside]), 'iso')
turn = '\n' + '\n'.join(f'{n} = {n} | rot(180,0,0)' for n in deck)
shot('deck-underside', src + rm(base) + turn, 'iso'); shot('deck-underside-top', src + rm(base) + turn, 'top')
# close-ups: coupon, Uno corner (deck off), one deck latch cut open with the deck on
cp = open(os.path.join(B.HERE, 'test-coupon.sculta'), encoding='utf8').read()
shot('test-coupon', src + rm(names) + cp, 'iso')
near = [n for n in base if re.match(r'(Uno|Shield|Plug|Supply|Capacitor|DC_jack|Base_left)', n)]
shot('uno-corner', src + rm([n for n in names if n not in near]) + 'Base_left = Base_left | cut(bx(-105,20,-5,60,-90,90)) | cut(bx(-210,-90,-5,60,40,90))', 'iso')
for name, x, z0, z1, ns in (('latch-section', -90, -90, -50, ['Base_left', 'Deck_left', 'Deck_latch_1']), ('hook-section', -90, 50, 90, ['Base_left', 'Deck_left'])):
    shot(name, src + rm([n for n in names if n not in ns]) + '\n'.join(f'{n} = {n} | intersect(bx({x},{x + 30},-5,60,{z0},{z1}))' for n in ns), 'left')
