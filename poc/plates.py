"""Lays all printed parts out on Bambu Lab P2S plates. Bambu Studio's own command line writes the project (no window opens),
then opens it again and slices every plate as a test. Run after cad/build.py: sim/.env/python.exe poc/plates.py   (about a minute)
Writes print/datacool-p2s.3mf (not sliced, so it stays small and can be changed in the app), and for the site a copy of it,
plates.json with time and weight, and a picture of each plate. If a check fails nothing is written and it ends with an error."""
import collections, itertools, json, os, re, shutil, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); STL = os.path.join(HERE, 'cad', 'stl'); BS = 'C:/Program Files/Bambu Studio'
sys.path.insert(0, os.path.join(HERE, 'cad')); from meshcheck import read_stl
PROFILES = f'{BS}/resources/profiles/BBL'; OUT = os.path.join(HERE, 'print', 'datacool-p2s.3mf'); SITE = os.path.join(HERE, '..', 'app2d', 'public', 'mockup')
BASE = '0.20mm Standard @BBL P2S'; WHITE, GREY = 1, 2; COLOURS = ['#F3F4F5', '#80868D']   # filament 1 and 2
fine = dict(layer_height='0.16', seam_position='back', ironing_type='topmost')
solid = dict(wall_loops='8', sparse_infill_density='100%')
brim = dict(brim_type='outer_only', brim_width='5')
# name, note, filament, [(file, x, y of its middle on the 256 x 256 bed, settings for this part)]
COUNT = dict(Base_shell=1, Bottom_plate=1, Stand=1, Tube_sleeve=2, Wire_guide=1, Tank=1, Cooler=1, Panel_tank=1, Panel_cooler=1, Joint_cover=2, Grip_cover=4, Light_tube=2, Dial_nut_print=1)   # the nut file holds three rings
HEIGHT = dict(Base_shell=40, Bottom_plate=12, Stand=80, Tube_sleeve=78, Wire_guide=6.5, Tank=83, Cooler=83, Panel_tank=11.4, Panel_cooler=11.4, Joint_cover=4.8, Grip_cover=10.9, Light_tube=79, Dial_nut_print=3)   # as printed, so no part lies the wrong way
PLATES = [
    ('White 1: base and bottom plate', '', WHITE, [('Base_shell', 128, 71, {}), ('Bottom_plate', 128, 187, dict(wall_loops='4'))]),
    ('White 2: stand, sleeves, bending guide', 'Skip the sleeves if you print the tubes', WHITE, [('Stand', 90, 90, dict(layer_height='0.16')), ('Tube_sleeve', 172, 80, brim), ('Tube_sleeve', 204, 80, brim), ('Wire_guide', 90, 155, {})]),
    ('Grey 1: tank and cooler', 'Print a light test first. Cut the 4 small tabs before you fit the tubes', GREY, [('Tank', 96, 128, fine), ('Cooler', 196, 128, fine)]),
    ('Grey 2: panels and covers', '', GREY, [('Panel_tank', 78, 165, {}), ('Panel_cooler', 172, 165, {}), ('Joint_cover', 50, 95, {}), ('Joint_cover', 130, 95, {})] + [('Grip_cover', 182 + 16 * i, 95, dict(brim, brim_width='3')) for i in range(4)]),
    ('Optional: printed tubes and dial nut', 'Tubes: only instead of clear tubes and sleeves. Nut: only if the dial came without one', WHITE, [('Light_tube', 110, 128, brim), ('Light_tube', 146, 128, brim), ('Dial_nut_print', 128, 90, solid)]),
]
# what differs from Bambu's own profile. The project must list these, or the app may put the old values back when it opens the file
PROCESS = dict(wall_loops='3', wall_generator='arachne', outer_wall_speed='60')
title = lambda name: name.replace(':', ' -')   # Bambu Studio drops a plate name that has a colon

def profile(kind, name):   # a system profile with everything it inherits, as one file
    p = json.load(open(f'{PROFILES}/{kind}/{name}.json', encoding='utf8')); up = p.get('inherits'); base = profile(kind, up) if up else {}
    for inc in p.get('include', []): base.update(profile(kind, inc))
    return {**base, **p}

def studio(tmp, log, *args):
    r = subprocess.run([f'{BS}/bambu-studio.exe', '--debug', '2', '--arrange', '0', '--outputdir', tmp, *args], capture_output=True, text=True, errors='replace', timeout=600)
    text = r.stdout + r.stderr
    if r.returncode: raise SystemExit(f'Bambu Studio failed on {log}, code {r.returncode}\n{text[-3000:]}')
    return text

def on_bed(tmp, name):   # a copy that stands on the bed, centred
    v = read_stl(os.path.join(STL, name + '.stl')).astype('<f4'); q = v.reshape(-1, 3); lo, hi = q.min(0), q.max(0); v = v - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]], '<f4')
    d = np.zeros(len(v), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); d['v'] = v; k = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); d['n'] = k / np.maximum(np.linalg.norm(k, axis=1), 1e-12)[:, None]
    f = os.path.join(tmp, name + '.stl')
    with open(f, 'wb') as o: o.write(b' ' * 80 + np.uint32(len(v)).tobytes() + d.tobytes())
    return f, hi - lo

def annotate(src, dst):   # the layout list cannot carry these two, so add them, then let Bambu Studio open and save the project itself
    with zipfile.ZipFile(src) as i, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as o:
        for n in i.namelist():
            b = i.read(n)
            if n == 'Metadata/project_settings.config': c = json.loads(b); c['different_settings_to_system'][0] = ';'.join(sorted(PROCESS)); b = json.dumps(c, indent=4).encode()
            if n == 'Metadata/model_settings.config':
                names = iter(PLATES); b = re.sub(r'(key="plater_name" value=")"', lambda m: m[1] + title(next(names)[0]) + '"', b.decode()); b = re.sub(r'(key="name" value="\w+?)_1"', r'\1"', b).encode()
            o.writestr(n, b)

def extent(gcode):   # box round everything printed, from the first real line on, brims included
    x = y = 0; box = [1e9, 1e9, -1e9, -1e9]; on = False
    for l in gcode.splitlines():
        if l.startswith('; FEATURE'): on = 'Custom' not in l
        if l.startswith('; MACHINE_END'): break
        if not l.startswith(('G1 ', 'G2 ', 'G3 ')): continue
        w = {k[0]: k[1:] for k in l.split(';')[0].split()[1:]}; px, py = x, y; x, y = float(w.get('X', x)), float(w.get('Y', y))
        if on and float(w.get('E', 0) or 0) > 0 and ('X' in w or 'Y' in w): box = [min(box[0], px, x), min(box[1], py, y), max(box[2], px, x), max(box[3], py, y)]
    return box

def check(project, sliced, log, sizes):   # sizes: x, y and z of each part
    bad = []; ok = lambda c, t: c or bad.append(t)
    p = zipfile.ZipFile(project); s = zipfile.ZipFile(sliced); rd = lambda z, n: z.read('Metadata/' + n).decode()
    c = json.loads(rd(p, 'project_settings.config')); m = ET.fromstring(rd(p, 'model_settings.config')); meta = lambda e: {q.get('key'): q.get('value') for q in e.findall('metadata')}
    ok(c['curr_bed_type'] == 'Textured PEI Plate', 'bed type'); ok(c['printer_settings_id'] == 'Bambu Lab P2S 0.4 nozzle', 'printer'); ok(c['filament_colour'] == COLOURS, 'filament colours'); ok(c['enable_support'] == '0', 'supports')
    ok(c['different_settings_to_system'][0].split(';') == sorted(PROCESS), 'changed settings are not listed')
    for k, v in PROCESS.items(): ok(set(c[k] if isinstance(c[k], list) else [c[k]]) == {v}, f'{k} is {c[k]}')
    used = json.loads(rd(s, 'project_settings.config'))   # opened again with --uptodate, which refreshes Bambu's own values as the app does
    for k, v in PROCESS.items(): ok(set(used[k] if isinstance(used[k], list) else [used[k]]) == {v}, f'{k} is lost when the project is opened: {used[k]}')
    ok(not any(n.endswith('.gcode') for n in p.namelist()), 'the project holds print code')
    objects = {o.get('id'): o for o in m.findall('object')}; plates = m.findall('plate'); ok(len(plates) == len(PLATES), f'{len(plates)} plates'); total = collections.Counter()
    info = ET.fromstring(rd(s, 'slice_info.config')).findall('plate'); ok(len(info) == len(PLATES), 'not every plate was sliced'); out = []
    for i, (pl, inf, (name, note, fil, parts)) in enumerate(zip(plates, info, PLATES), 1):
        ok(meta(pl).get('plater_name') == title(name), f'plate {i} name: {meta(pl).get("plater_name")}'); have = []
        for inst in pl.findall('model_instance'):
            o = objects[meta(inst)['object_id']]; q = meta(o); f = o.find('part'); src = meta(f)['source_file'][:-4]; have.append(src); total[src] += 1
            ok(int(q['extruder']) == fil, f'{src}: filament {q["extruder"]}')
            ok(any(n == src and all(q.get(k) == v for k, v in st.items()) for n, _, _, st in parts), f'{src}: settings lost: {q}')
        ok(sorted(have) == sorted(n for n, *_ in parts), f'plate {i} holds {have}')
        j = json.loads(rd(s, f'plate_{i}.json')); q = meta(inf); ok(j['bed_type'] == 'textured_plate', f'plate {i}: {j["bed_type"]}'); ok(q['outside'] == 'false', f'plate {i}: something lies outside'); ok(q['support_used'] == 'false', f'plate {i}: supports')
        ok([int(e.get('id')) for e in inf.findall('filament')] == [fil], f'plate {i}: filament')
        boxes = [(b['name'], b['bbox']) for b in j['bbox_objects']]; ok(len(boxes) == len(parts), f'plate {i}: {len(boxes)} parts printed')
        for (n, x, y, _) in parts:   # each part is where it was put
            ok(any(b.startswith(n) and abs((v[0] + v[2]) / 2 - x) < .6 and abs((v[1] + v[3]) / 2 - y) < .6 for b, v in boxes), f'plate {i}: {n} is not at {x}, {y}')
        boxes = [(n, [x - max(sizes[n][0] / 2, x - v[0]), y - max(sizes[n][1] / 2, y - v[1]), x + max(sizes[n][0] / 2, v[2] - x), y + max(sizes[n][1] / 2, v[3] - y)])
                 for n, x, y, _ in parts for v in [min((v for b, v in boxes if b.startswith(n)), key=lambda v: abs((v[0] + v[2]) / 2 - x) + abs((v[1] + v[3]) / 2 - y))]]   # whole part, or its brim if that is wider
        gap = min(max(a[1][0] - b[1][2], b[1][0] - a[1][2], a[1][1] - b[1][3], b[1][1] - a[1][3]) for a, b in itertools.combinations(boxes, 2)); ok(gap >= 2, f'plate {i}: parts are {gap:.1f} apart')
        e = extent(rd(s, f'plate_{i}.gcode')); ok(min(e[:2]) >= 1 and max(e[2:]) <= 255, f'plate {i} prints over the edge: {e}')
        whole = [min(v[0] for _, v in boxes), min(v[1] for _, v in boxes), max(v[2] for _, v in boxes), max(v[3] for _, v in boxes)]
        ok(e[0] > whole[0] - .8 and e[1] > whole[1] - .8 and e[2] < whole[2] + .8 and e[3] < whole[3] + .8, f'plate {i} prints outside the outlines of its parts: {e} {whole}')
        minutes, grams = round(int(q['prediction']) / 60), float(q['weight']); warn = [w.get('msg') for w in inf.findall('warning')]
        print(f'plate {i}  {name}: {minutes // 60} h {minutes % 60:02d} min, {grams:.1f} g, smallest gap {gap:.1f} mm, printed area {[round(v, 1) for v in e]}', *warn)
        out.append(dict(name=name, note=note, color='white' if fil == WHITE else 'grey', minutes=minutes, grams=round(grams), optional=name.startswith('Optional'), image=f'/mockup/plates/plate_{i}.png', parts=[dict(file=n, x=x, y=y) for n, x, y, _ in parts]))
    ok(total == COUNT, f'part counts: {dict(total)}')
    for n, z in sizes.items(): ok(abs(z[2] - HEIGHT[n]) < .1, f'{n} stands {z[2]:.1f} high instead of {HEIGHT[n]}')
    for l in log.splitlines():   # for example "It seems object X has floating regions"
        if 'slicing warnings' in l or 'floating regions' in l: bad.append(l.split('] ')[-1].strip())
    return bad, out

def main():
    tmp = tempfile.mkdtemp(prefix='plates-'); at = lambda n: os.path.join(tmp, n)
    def w(n, d):
        with open(at(n), 'w', encoding='utf8') as f: json.dump(d, f)
        return at(n)
    try:
        process = profile('process', BASE); pla = profile('filament', 'Bambu PLA Basic @BBL P2S'); n = len(process['outer_wall_speed']); process.pop('setting_id', None)
        process.update({**PROCESS, 'outer_wall_speed': [PROCESS['outer_wall_speed']] * n}, seam_position='aligned', enable_support='0', curr_bed_type='Textured PEI Plate', name='DataCool', inherits=BASE)
        process['from'] = 'User'
        fil = [w(f'pla{i}.json', {**pla, 'filament_colour': [c], 'default_filament_colour': [c]}) for i, c in enumerate(COLOURS)]; put = {n: on_bed(tmp, n) for n in COUNT}
        plates = [dict(plate_name=title(name), need_arrange=False, plate_params={}, objects=[dict(path=put[s][0], count=1, filaments=[f], pos_x=[x], pos_y=[y], pos_z=[0], print_params=q) for s, x, y, q in parts]) for name, _, f, parts in PLATES]
        studio(tmp, 'the layout', '--load-settings', f'{w("machine.json", profile("machine", "Bambu Lab P2S 0.4 nozzle"))};{w("process.json", process)}', '--load-filaments', ';'.join(fil), '--load-assemble-list', w('assemble.json', dict(plates=plates)), '--export-3mf', 'raw.3mf')
        annotate(at('raw.3mf'), at('named.3mf')); studio(tmp, 'the project', '--export-3mf', 'final.3mf', at('named.3mf'))
        log = studio(tmp, 'the test slice', '--uptodate', '--slice', '0', '--export-3mf', 'sliced.3mf', at('final.3mf'))   # opens the finished project
        bad, site = check(at('final.3mf'), at('sliced.3mf'), log, {n: [float(q) for q in z] for n, (_, z) in put.items()})
        if bad: raise SystemExit('PROBLEMS, nothing written:\n  ' + '\n  '.join(bad))
        os.makedirs(os.path.dirname(OUT), exist_ok=True); os.makedirs(os.path.join(SITE, 'plates'), exist_ok=True)
        shutil.copyfile(at('final.3mf'), OUT); shutil.copyfile(at('final.3mf'), os.path.join(SITE, 'datacool-p2s.3mf'))
        with zipfile.ZipFile(OUT) as z:
            for i in range(1, len(PLATES) + 1):
                with open(os.path.join(SITE, 'plates', f'plate_{i}.png'), 'wb') as f: f.write(z.read(f'Metadata/plate_{i}.png'))
        with open(os.path.join(SITE, 'plates.json'), 'w', encoding='utf8') as f: json.dump(site, f, indent=1)
        print(f'print/datacool-p2s.3mf, {os.path.getsize(OUT) // 1024} kB. ALL OK')
    finally: shutil.rmtree(tmp, ignore_errors=True)
if __name__ == '__main__': main()
