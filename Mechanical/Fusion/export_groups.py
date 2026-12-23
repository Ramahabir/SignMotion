"""Step 1 of the Fusion build: one STEP per moving group plus joints.json.
python export_groups.py     Then run SignMotion_Assembly inside Fusion.
"""
import faulthandler, json, shutil, sys, time
from collections import defaultdict
from pathlib import Path
import cadquery as cq
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build as b
import design as d
import kinematics as kin
from design import Y, Z, cylinder

T0 = time.time()
log = lambda s: print(f'{time.time()-T0:5.1f}s', s, flush=True)
faulthandler.dump_traceback_later(75, exit=True)


def coloured_board(path):
    """KiCad repeats component names, which cq.Assembly.importStep rejects."""
    from OCP.Quantity import Quantity_Color
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDF import TDF_LabelSequence
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorGen, XCAFDoc_ColorSurf
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.ReadFile(str(path))
    doc = TDocStd_Document(TCollection_ExtendedString('x'))
    reader.Transfer(doc)
    colours = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    def colour(s):
        c = Quantity_Color()
        if any(colours.GetColor(s.wrapped, t, c) for t in (XCAFDoc_ColorSurf, XCAFDoc_ColorGen)):
            return c.Red(), c.Green(), c.Blue()
    seq = TDF_LabelSequence()
    shapes.GetShapes(seq)
    known = []
    for i in range(1, seq.Length()+1):
        if shapes.IsAssembly_s(seq.Value(i)): continue
        for s in cq.Shape.cast(shapes.GetShape_s(seq.Value(i))).Solids():
            area = defaultdict(float)
            for f in s.Faces():
                area[colour(f) or colour(s)] += f.Area()
            known.append((s, max(area, key=area.get)))
    seq = TDF_LabelSequence()
    shapes.GetFreeShapes(seq)
    board = cq.Assembly(name='Servo_carrier_SM-08B')
    for i, s in enumerate(cq.Shape.cast(shapes.GetShape_s(seq.Value(1))).Solids()):
        c = next((c for k, c in known if k.wrapped.IsPartner(s.wrapped)), None) or (.2, .2, .2)
        board.add(s, name=f'Board_{i:02}', color=cq.Color(*c))
    return board


out = Path(__file__).resolve().parent/'SignMotion_Assembly'/'groups'; out.mkdir(exist_ok=True)
b.assemble(d.printed())
log('modelled')
items = [i for i in b.items if i[0] != 'Carrier']       # the real board replaces the placeholder
extra, target = [], {}


def screw(name, group, p, axis, length, head_r, head_h, threads_in, r=1.5):
    """Head seats at p, shank points along axis."""
    a = np.array(axis, float); p = np.array(p, float)
    s = cylinder(r, length, *(p+a*length/2), tuple(a)).fuse(cylinder(head_r, head_h, *(p-a*head_h/2), tuple(a)))
    extra.append((name, s, b.DARK, group, 'screw')); target[name] = threads_in


def nut(name, group, x, y, z):
    s = cq.Workplane('XY', origin=(x, y, z)).polygon(6, 6.35).circle(1.5).extrude(2.4).val()
    extra.append((name, s, b.STEEL, group, 'screw')); target[name] = ('Screw_',)


for i, (x, y) in enumerate(d.STACK):
    screw(f'Screw_M3x50_{i}', 'base', (x, y+d.WRIST_Y, 0), Z, 50, 2.75, 3, ('Nut_',))
    nut(f'Nut_M3_stack_{i}', 'base', x, y+d.WRIST_Y, 45.5)
for i, (x, y) in enumerate(d.FACE_SCREWS):
    screw(f'Screw_M3x12_face_{i}', 'base', (x, y, 0), Z, 12, 2.75, 3, ('P15',))
for i, (x, y) in enumerate(d.HOOD_POSTS):
    screw(f'Screw_M3x12_hood_{i}', 'base', (x, y, 0), Z, 12, 2.75, 3, ('P17',))
for i, (x, y) in enumerate(d.BOARDS):
    screw(f'Screw_M3x8_{i}', 'base', (x, y, 0), Z, 8, 2.85, 1.65, ('Standoff',))
    screw(f'Screw_M3x6_{i}', 'base', (x, y, 16.1), (0, 0, -1), 6, 2.85, 1.65, ('Standoff', 'Washer'))
    extra.append((f'Washer_{i}', cylinder(3, .5, x, y, 15.85).cut(cylinder(1.6, 2, x, y, 15.85)), 'E8E8E8', 'base', 'screw'))
    target[f'Washer_{i}'] = ('Screw_',)
flip = (lambda s: d.mirror(s)) if d.HAND == 'right' else (lambda s: s)
k = len(extra)
for i, (x, y) in enumerate(d.MOUNT):
    screw(f'Screw_M3x16_rotor_{i}', 'wrist', (x, y, -3.55), Z, 16, 2.75, 3, ('Nut_',))
    nut(f'Nut_M3_rotor_{i}', 'wrist', x, y, 8.2)
for i, (x, z) in enumerate(d.COVER_POSTS):
    s = cylinder(1.5, 16, x, -3, z, Y)
    extra.append((f'Screw_M3x16_palm_{i}', s, b.DARK, 'wrist', 'screw')); target[f'Screw_M3x16_palm_{i}'] = ('P05', 'Cover_head')
for i, (x, z) in enumerate(d.SHELL_POSTS):
    screw(f'Screw_M3x12_shell_{i}', 'wrist', (x, 26, z), (0, -1, 0), 12, 2.75, 3, ('P05',))
extra.append(('Pivot_4', cylinder(1.25, 25, d.AXES[1]-5.5, 2.2, d.PIVOT-6, Y), b.STEEL, 'wrist', 'screw')); target['Pivot_4'] = ('P05', 'Pivot_head')
extra[k:] = [(n, flip(s), c, g, t) for n, s, c, g, t in extra[k:]]

REST = kin.shape('REST')
loc = lambda M: cq.Location(cq.Plane(origin=tuple(M[:3, 3]), xDir=tuple(M[:3, 0]), normal=tuple(M[:3, 2])))
world = [(n, s.moved(loc(REST[g])), c, g) for n, s, c, g, _ in items+extra]

# Screws may only touch the part they thread into
clash = []
for n, s, _, _ in world[len(items):]:
    A = s.BoundingBox()
    for m, q, _, _ in world:
        if m == n or m.startswith(target[n]): continue
        B = q.BoundingBox()
        if min(A.xmax, B.xmax) <= max(A.xmin, B.xmin) or min(A.ymax, B.ymax) <= max(A.ymin, B.ymin) or min(A.zmax, B.zmax) <= max(A.zmin, B.zmin): continue
        v = s.intersect(q).Volume()
        if v > .05: clash.append((n, m, round(v, 2)))
print('screw overlaps:', clash or 'none')

log('screws checked')
NAMES = {'base': '01_Base', 'wrist': '02_Palm', 'yoke': '03_Thumb_swing', 'thumb': '04_Thumb', 'crank': '05_Spread_crank',
         'link_index': '05_Link_index', 'link_ring': '05_Link_ring', 'link_pinky': '05_Link_pinky'}
for i, f in enumerate(('Index', 'Middle', 'Ring', 'Pinky')):
    for g, t in (('knuckle', 'knuckle'), ('finger', 'proximal'), ('tip', 'tip'), ('reel', 'drum')):
        NAMES[f'{g}{i}'] = f'1{i}_{f}_{t}'
groups = defaultdict(list)
for q in world: groups[q[3]].append(q)
rgb = lambda c: cq.Color(*[v/255 for v in bytes.fromhex(c)])
whole = cq.Assembly(name='SignMotion_R2')
for g, parts in groups.items():
    a = cq.Assembly(name=NAMES[g])
    servos = {}
    for n, s, c, _ in parts:
        host = a
        if n[0] == 'S' and n[1].isdigit() and not n.endswith('horn'):
            if n[:2] not in servos: servos[n[:2]] = cq.Assembly(name=f'{n[:2]}_MG90S')
            host = servos[n[:2]]
        host.add(s, name=n, color=rgb(c))
    for q in servos.values(): a.add(q)
    a.export(str(out/f'{NAMES[g]}.step'))
    whole.add(a)

log('STEP written')
# Joint axes come from the kinematics: relative motion between REST and a moved pose
base = dict(curl=[0]*4, spread=0, swing=kin.SHAPES['REST']['swing'], lift=0, yaw=0)
def pose(**kw):
    q = dict(base, **kw); return kin.transforms(q['curl'], q['spread'], q['swing'], q['lift'], q['yaw'])
def delta(parent, child, T):
    M = REST[parent]@np.linalg.inv(T[parent])@T[child]@np.linalg.inv(REST[child])
    v = Rotation.from_matrix(M[:3, :3]).as_rotvec(); ang = np.linalg.norm(v); u = v/ang
    p = np.linalg.lstsq(np.vstack([np.eye(3)-M[:3, :3], u]), np.append(M[:3, 3], 0), rcond=None)[0]
    return u, p, np.degrees(ang)
joints = []
def joint(name, parent, child, hi, lo=None):
    u, p, a = delta(parent, child, hi)
    m = 0
    if lo is not None:
        u2, _, a2 = delta(parent, child, lo); m = a2*np.sign(u2@u)
    joints.append(dict(name=name, parent=NAMES[parent], child=NAMES[child], axis=u.tolist(), point=p.tolist(), min=round(float(m), 2), max=round(float(a), 2)))
joint('Wrist', 'base', 'wrist', pose(yaw=20), pose(yaw=-20))
joint('Thumb_swing', 'wrist', 'yoke', pose(swing=70), pose(swing=-90))
joint('Thumb_lift', 'yoke', 'thumb', pose(lift=62))
wide, fist = pose(spread=100), pose(curl=[100]*4)
joint('Spread', 'wrist', 'crank', wide)
for n, a, c in [('Link_index_crank', 'crank', 'link_index'), ('Link_index_knuckle', 'knuckle0', 'link_index'), ('Link_ring_crank', 'crank', 'link_ring'),
                ('Link_ring_knuckle', 'knuckle2', 'link_ring'), ('Link_pinky_ring', 'knuckle2', 'link_pinky'), ('Link_pinky_knuckle', 'knuckle3', 'link_pinky')]:
    joint(n, a, c, wide)
for i, f in enumerate(('Index', 'Middle', 'Ring', 'Pinky')):
    if i != 1: joint(f'{f}_spread', 'wrist', f'knuckle{i}', wide)
    joint(f'{f}_base_joint', f'knuckle{i}', f'finger{i}', fist)
    joint(f'{f}_tip_joint', f'finger{i}', f'tip{i}', fist)
    joint(f'{f}_drum', 'wrist', f'reel{i}', fist)
log('joints')
carrier = Path(__file__).resolve().parents[2]/'Electronics'/'Review'/'Carrier.step'
solids = cq.importers.importStep(str(carrier)).solids().vals()
pcb = max(solids, key=lambda s: s.BoundingBox().xlen*s.BoundingBox().ylen).BoundingBox()
every = cq.Compound.makeCompound(solids).BoundingBox()
print('board', [round(v, 2) for v in (pcb.xlen, pcb.ylen, pcb.zlen, every.zmin-pcb.zmin, every.zmax-pcb.zmax)])
move = [d.DRIVER[0]-pcb.center.x, d.DRIVER[1]-pcb.center.y, 14-pcb.zmin]
shutil.copy(carrier, out/carrier.name)
board = coloured_board(carrier)
whole.add(board, loc=cq.Location(cq.Vector(*move)))
whole.export(str(Path(__file__).resolve().parent/'SignMotion_R2_assembly.step'))
log('full assembly written')
(out/'joints.json').write_text(json.dumps(dict(order=[NAMES[g] for g in groups], count=len(world), joints=joints, fixed=[NAMES['wrist'], NAMES['knuckle1']],
    carrier=carrier.name, carrier_move=move), indent=1))
print(len(world), 'items,', len(groups), 'groups,', len(joints), 'joints')
for j in joints: print(j['name'], np.round(j['axis'], 2), np.round(j['point'], 1), j['min'], j['max'])
