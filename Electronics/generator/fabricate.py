"""Gerbers, drills, assembly files, STEP and review images. Run after board.py."""
import csv, subprocess, zipfile
from concurrent.futures import ThreadPoolExecutor
from lib import *
pcb, fab, rev = str(BOARD)+'.kicad_pcb', ROOT/'Fabrication', ROOT/'Review'
g = fab/'gerbers'
g.mkdir(exist_ok=True)
for f in g.iterdir():
    f.unlink()
cli = lambda *a: subprocess.run([CLI, 'pcb', *a, pcb], check=True, capture_output=True)
LAYERS = 'F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts'
jobs = [('export', 'gerbers', '--layers', LAYERS, '--subtract-soldermask', '--no-protel-ext', '-o', str(g)),
        ('export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map', '--map-format', 'gerberx2', '-o', str(g)+'/'),
        ('export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'front', '--smd-only', '--use-drill-file-origin', '-o', str(fab/'pos.csv')),
        ('export', 'step', '--subst-models', '--force', '-o', str(rev/'Carrier.step')),
        ('render', '--side', 'top', '--quality', 'high', '--width', '1600', '--height', '1100', '--zoom', '1.35', '-o', str(rev/'Carrier-top.png')),
        ('render', '--side', 'bottom', '--quality', 'high', '--width', '1600', '--height', '1100', '--zoom', '1.35', '-o', str(rev/'Carrier-bottom.png'))]
with ThreadPoolExecutor(3) as ex:
    list(ex.map(lambda j: cli(*j), jobs))
rows = list(csv.DictReader(open(fab/'pos.csv')))
with open(fab/'SM-08B-CPL.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for r in rows:
        w.writerow([r['Ref'], r['PosX'], r['PosY'], 'Top', r['Rot']])
(fab/'pos.csv').unlink()
groups = {}
for ref, (lib, val, fp, _) in parts().items():
    if ref[0] != 'H':
        groups.setdefault((val if ref[0] != 'J' or ref in ('J1', 'J2', 'J11') else '1x03 pin header', fp.split(':')[1]), []).append(ref)
key = lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit())))
with open(fab/'SM-08B-BOM.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'Quantity'])
    for (v, fp), refs in sorted(groups.items(), key=lambda q: key(min(q[1], key=key))):
        w.writerow([v, ','.join(sorted(refs, key=key)), fp, len(refs)])
with zipfile.ZipFile(fab/'SM-08B-gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(g.iterdir()):
        z.write(f, f.name)
print(len(rows), 'SMD placements,', len(groups), 'BOM lines,', len(list(g.iterdir())), 'fabrication files')
