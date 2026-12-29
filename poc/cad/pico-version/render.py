"""Preview pictures (Sculta's own renderer, CPU)."""
import os, re, sys
import build as B
os.makedirs(os.path.join(B.HERE, 'renders'), exist_ok=True)
src = B.source(); a = B.sculta(src); names = list(a['parts'])
deck = [m[1] for m in re.finditer(r'^(\w+) = .*group\("Deck"\)$', src, re.M) if m[1] in names]
base = [n for n in names if n not in deck]
def shot(name, text, view, size=1600): B.sculta(text, '--scene', '--render', os.path.join(B.HERE, 'renders', name + '.png'), '--view', view, '--size', str(size))
rm = lambda ns: '\n' + '\n'.join(f'del("{n}")' for n in ns) + '\n'
shot('assembly', src, 'iso'); shot('assembly-front', src, 'front')
shot('open-base', src + rm(deck), 'iso'); shot('open-base-top', src + rm(deck), 'top')
turn = '\n' + '\n'.join(f'{n} = {n} | rot(180,0,0)' for n in deck)
shot('deck-underside', src + rm(base) + turn, 'iso'); shot('deck-underside-top', src + rm(base) + turn, 'top')
