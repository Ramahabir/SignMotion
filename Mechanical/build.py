"""Rebuild STEP, STL, print plates and the posed assembly. Run in this folder.
pip install cadquery==2.8.0 trimesh manifold3d rtree numpy scipy
"""
import csv, json, sys
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
import design as d
import kinematics as kin
from design import X, Y, Z, turn, shift, block, span, cylinder, rod

ROOT = Path(__file__).resolve().parent
CREAM, TEAL, GRAPHITE, SUN = 'EDE9DC', '1B6E6B', '27343C', 'F0884A'
STEEL, DARK, BOARD, GOLD, GLASS = 'A7B0B4', '10191E', '12715F', 'D8B25A', '05090C'
items = []          # name, solid, colour, group, kind


def mesh_of(solid, tol=0.04, ang=0.15):
    pts, faces = solid.tessellate(tol, ang)
    m = tm.Trimesh([p.toTuple() for p in pts], faces)
    m.merge_vertices(digits_vertex=5)
    m.update_faces(m.nondegenerate_faces(height=1e-6))
    m.remove_unreferenced_vertices()
    return m


QTY = {'P08_drum': 4, 'P16_clamp': 2, 'D43_tip': 2}


def orientation(k):
    """Axis and angle that put each part on its best printing face."""
    if k in ('P02_cradle', 'P04_rotor', 'P17_hood'):
        return X, 180
    if k in ('P05_chassis', 'P08_drum', 'P09_crank', 'P12_link_pinky', 'P13_yoke'):
        return X, -90                       # back face down
    if k in ('P06_palm_cover', 'P10_link_index', 'P11_link_ring', 'P16_clamp'):
        return X, 90                        # palm face down
    if k == 'P07_back_shell':
        return X, -90
    if k == 'P14_thumb':
        return Y, -90 if d.HAND == 'right' else 90
    if k == 'P18_servo_cap':
        return Y, -90 if d.HAND == 'right' else 90
    if k[0] in 'FDK':
        return Y, -90
    return X, 0


def write_prints(parts):
    for f in ('STL', 'STEP', 'Plates'):
        (ROOT/f).mkdir(exist_ok=True)
    printed, rows = {}, []
    for name, part in parts.items():
        assert part.isValid() and len(part.Solids()) == 1, name
        part.exportStep(str(ROOT/'STEP'/f'{name}.step'))
        m = mesh_of(turn(part, *orientation(name)))
        assert m.is_volume, name
        m.apply_translation(-m.bounds[0])
        m.export(ROOT/'STL'/f'{name}.stl')
        printed[name] = m
        rows.append([name, QTY.get(name, 1), *np.round(m.extents, 1), round(part.Volume()/1000, 1)])
    with open(ROOT/'print-list.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Part', 'Qty', 'X mm', 'Y mm', 'Z mm', 'Volume cm3 each'])
        w.writerows(rows)
    pairs = list(zip(d.LENGTHS, ['K1_index', 'K2_middle', 'K3_ring', 'K4_pinky']))
    layouts = {
        '00_Fit_test': [('T01_fit', 128, 128)],
        '01_Base': [('P01_base', 128, 128)],
        '02_Wrist': [('P04_rotor', 85, 128), ('P02_cradle', 192, 85), ('P03_socket', 192, 171)],
        '03_Chassis': [('P05_chassis', 128, 128)],
        '04_Palm_cover': [('P06_palm_cover', 128, 128)],
        '05_Digits': [(f'F{a}_proximal', 60, 50+i*22) for i, ((a, b), k) in enumerate(pairs)]
                   + [(f'D{b}_tip', 122, 50+i*22) for i, ((a, b), k) in enumerate(pairs)]
                   + [(k, 184, 50+i*22) for i, (_, k) in enumerate(pairs)]
                   + [('P14_thumb', 65, 142), ('P13_yoke', 130, 148), ('P09_crank', 162, 142), ('P18_servo_cap', 160, 182)]
                   + [('P08_drum', 190+(i % 2)*27, 146+(i//2)*27) for i in range(4)]
                   + [('P10_link_index', 60, 160), ('P11_link_ring', 60, 172), ('P12_link_pinky', 60, 184)],
        '06_Shell_and_face': [('P07_back_shell', 82, 128), ('P15_face', 200, 80),
                              ('P16_clamp', 200, 130), ('P16_clamp', 200, 145)],
        '07_Hood': [('P17_hood', 128, 128)]}
    where = {n: t for t, labels in layouts.items() for n, *_ in labels}
    (ROOT/'plates.json').write_text(json.dumps(where, indent=1))
    used = []
    for title, labels in layouts.items():
        group = []
        for name, x, y in labels:
            m = printed[name].copy()
            m.apply_translation([x-m.extents[0]/2, y-m.extents[1]/2, 0])
            assert (m.bounds[0, :2] >= 5).all() and (m.bounds[1, :2] <= 251).all(), (name, m.bounds)
            # P1S front-left exclusion zone, 18 x 28 mm
            assert not (m.bounds[0, 0] < 18 and m.bounds[0, 1] < 28), name
            for q in group:
                gap = np.maximum(m.bounds[0]-q.bounds[1], q.bounds[0]-m.bounds[1])
                assert max(gap[:2]) >= 3, (title, name, gap)
            used.append(name)
            group.append(m)
        tm.util.concatenate(group).export(ROOT/'Plates'/f'{title}.stl')
    for n in parts:
        assert used.count(n) == QTY.get(n, 1), n


def add(name, solid, colour, group='base', kind='hardware'):
    items.append((name, solid, colour, group, kind))


def servo(prefix, group, move):
    """MG90S envelope. Canonical pose: shaft to -Y, ear rear face on y=0."""
    body = block(12.2, 26.8, 22.8, 0, 7.6, -5.4, 0.6, 'Y')
    ear = block(12.2, 2.5, 32.3, 0, -1.25, -5.4, 1, 'Y')
    for z in (-19.25, 8.45):
        ear = ear.cut(cylinder(1.1, 5, 0, -1, z, Y))
    head = cylinder(5.9, 4.5, 0, -8, 0, Y)
    hub = cylinder(3.5, 3.2, 0, -11.7, 0, Y)
    for s, solid, c in [('case', body, '31597A'), ('ears', ear, '31597A'),
                        ('head', head, '31597A'), ('hub', hub, GOLD)]:
        add(f'{prefix}_{s}', move(solid), c, group)


def horn(name, group, move, width=17):
    add(name, move(block(width, 1.8, 4.4, 0, -13.6, 0, 2.1, 'Y')), 'F5F5F0', group)


def assemble(p):
    """Everything on the wrist is stored in the hand frame."""
    if d.HAND == 'right':           # assemble as modelled, mirror once at the end
        p = {k: v if k in d.BASE_PARTS else d.mirror(v) for k, v in p.items()}
    add('P01_base', p['P01_base'], TEAL, 'base', 'print')
    for n in ('P02_cradle', 'P03_socket'):
        add(n, shift(p[n], y=d.WRIST_Y), GRAPHITE, 'base', 'print')
    add('P04_rotor', shift(p['P04_rotor'], z=-d.DECK), TEAL, 'wrist', 'print')
    add('Bearing', cylinder(26, 7, 0, d.WRIST_Y, 45.5).cut(cylinder(20, 9, 0, d.WRIST_Y, 45.5)), STEEL)
    up = lambda s: shift(turn(s, X, -90), 0, d.WRIST_Y, 32)
    servo('S6', 'base', up)
    horn('S6_horn', 'wrist', lambda s: shift(turn(s, X, -90), 0, 0, 32-d.DECK), 26)
    add('P05_chassis', p['P05_chassis'], CREAM, 'wrist', 'print')
    add('P06_palm_cover', p['P06_palm_cover'], CREAM, 'wrist', 'print')
    add('P07_back_shell', p['P07_back_shell'], TEAL, 'wrist', 'print')
    for i, k in enumerate(['K1_index', 'K2_middle', 'K3_ring', 'K4_pinky']):
        a, b = d.LENGTHS[i]
        x = d.AXES[i]
        sx = d.SERVO_X[i]
        mv = lambda s, sx=sx: shift(s, sx, 13, d.SERVO_Z)
        servo(f'S{i}', 'wrist', mv)
        horn(f'S{i}_horn', f'reel{i}', mv)
        add(f'P08_drum_{i}', shift(p['P08_drum'], sx, -1.5, d.SERVO_Z), SUN, f'reel{i}', 'print')
        add(k, shift(p[k], x), GRAPHITE, f'knuckle{i}', 'print')
        add(f'F{a}_proximal_{i}', shift(p[f'F{a}_proximal'], x, 0, d.KNUCKLE), CREAM, f'finger{i}', 'print')
        add(f'D{b}_tip_{i}', shift(p[f'D{b}_tip'], x, 0, d.KNUCKLE+a), CREAM, f'tip{i}', 'print')
        add(f'Pin_low_{i}', cylinder(1, 19, x, 0, d.KNUCKLE, X), STEEL, f'knuckle{i}')
        add(f'Pin_high_{i}', cylinder(1, 19, x, 0, d.KNUCKLE+a, X), STEEL, f'finger{i}')
        low = d.TAIL.get(i, d.PIVOT-5)-5
        add(f'Cord_{i}', rod(0.3, (x+d.CORD_X, -d.OFFSET, d.SERVO_Z), (x+d.CORD_X, -d.OFFSET, low)), SUN, 'wrist', 'cord')
        add(f'Pivot_{i}', cylinder(1.25, 25, x, 2.2, d.PIVOT, Y), STEEL, 'wrist')
        add(f'Pivot_head_{i}', cylinder(2.25, 1.6, x, -11.4, d.PIVOT, Y), DARK, 'wrist')
    for j, (x, z) in enumerate(d.COVER_POSTS):
        add(f'Cover_head_{j}', cylinder(2.75, 2, x, -11.9, z, Y), DARK, 'wrist')
    back = lambda s: shift(s, d.CRANK[0], 19, d.CRANK[1])
    servo('S7', 'wrist', back)
    horn('S7_horn', 'crank', back)
    add('P09_crank', shift(p['P09_crank'], d.CRANK[0], 4.5, d.CRANK[1]), SUN, 'crank', 'print')
    # Links are stored along +X at their working depth and placed by kinematics
    add('P10_link_index', shift(p['P10_link_index'], y=0.8), SUN, 'link_index', 'print')
    add('P11_link_ring', shift(p['P11_link_ring'], y=0.8), SUN, 'link_ring', 'print')
    add('P12_link_pinky', shift(p['P12_link_pinky'], y=3.2), SUN, 'link_pinky', 'print')
    px, py, pz = d.PAN
    pan = lambda s: shift(s, px, py+14.5, pz)
    servo('S4', 'wrist', pan)
    horn('S4_horn', 'yoke', pan)
    add('P13_yoke', shift(p['P13_yoke'], px, py, pz), GRAPHITE, 'yoke', 'print')
    tilt = lambda s: shift(turn(s, Z, -90), px+21, py+d.TILT_Y, pz+d.TILT_U)
    servo('S5', 'yoke', tilt)
    thumb_horn = block(17, 1.8, 4.4, 0, -13.6, 0, 2.1, 'Y')
    add('S5_horn', tilt(turn(thumb_horn, Y, 90)), 'F5F5F0', 'thumb')
    add('P14_thumb', shift(p['P14_thumb'], px, py+d.TILT_Y, pz+d.TILT_U), CREAM, 'thumb', 'print')
    add('P18_servo_cap', shift(p['P18_servo_cap'], px, py, pz), GRAPHITE, 'yoke', 'print')
    add('Pivot_head_4', cylinder(2.25, 1.6, d.AXES[1]-5.5, -11.4, d.PIVOT-6, Y), DARK, 'wrist')
    if d.HAND == 'right':
        items[:] = [(n, s if g == 'base' else d.mirror(s), c, g, k) for n, s, c, g, k in items]
    electronics(p)


def electronics(p):
    top = 6
    for i, (x, y) in enumerate(d.BOARDS):
        add(f'Standoff_{i}', cylinder(2.95, 8, x, y, 10).cut(cylinder(1.5, 10, x, y, 10)), 'E8E8E8')
    for n, (x, y), a, b, c in [('Carrier', d.DRIVER, 100, 64, '14323A'), ('Uno', d.UNO, 68.58, 53.34, BOARD)]:
        pcb = block(a, b, 1.6, x, y, 14.8, 2)
        for xx, yy in d.BOARDS:
            pcb = pcb.cut(cylinder(1.65, 3, xx, yy, 15))
        add(n, pcb, c)
    x, y = d.UNO
    for i, cy in enumerate((-24, 24)):
        add(f'Uno_header_{i}', block(40, 2.6, 8.5, x-7, y+cy, 19.85), DARK)
    add('Uno_usb', block(8, 9, 3, x+31, y-10, 17.1, 1), STEEL)
    add('P15_face', shift(p['P15_face'], 0, d.FACE_Y, top), CREAM, 'base', 'print')
    lean = lambda solid, depth, h: shift(d.lean(solid, depth, h), 0, d.FACE_Y, top)
    add('Oled_glass', lean(block(60, 1.6, 36, 0, 0, 0), 4.3, d.SCREEN_H), GLASS, 'base', 'screen')
    add('Oled_board', lean(block(72, 1.6, 41, 0, 0, 0, 1, 'Y'), 5.95, d.SCREEN_H), '14323A')
    for i, h in enumerate(d.CLAMP_H):
        add(f'P16_clamp_{i}', lean(p['P16_clamp'], 7.4, h), GRAPHITE, 'base', 'print')
    add('P17_hood', shift(p['P17_hood'], z=top), GRAPHITE, 'base', 'print')
    add('Power_button', cylinder(5.9, 20, 11.3, 58, top+27).fuse(cylinder(7.5, 2.5, 11.3, 58, top+37.3)), DARK)
    add('Power_button_cap', cylinder(4.6, 6, 11.3, 58, top+40), 'C8372D')
    for i, (x, y) in enumerate([(-90, -105), (90, -105), (-78, 90), (92, 85), (-95, -10), (95, -10)]):
        add(f'Foot_{i}', cylinder(6, 8, x, y, -4), DARK)


def export():
    """assembly.glb keeps every item in its own frame. groups.json drives posing."""
    scene = tm.Scene()
    info = {}
    for name, solid, colour, group, kind in items:
        m = mesh_of(solid, 0.06, 0.2)
        rgb = list(bytes.fromhex(colour))
        m.visual = tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(
            name=colour, baseColorFactor=rgb+[255], metallicFactor=0.6 if colour in (STEEL, GOLD) else 0,
            roughnessFactor=0.5))
        scene.add_geometry(m, node_name=name, geom_name=name)
        info[name] = dict(group=group, kind=kind, colour=colour, solid=m.is_volume)
    scene.export(ROOT/'assembly.glb')
    (ROOT/'groups.json').write_text(json.dumps(info, indent=1))
    T = kin.shape('REST')
    doc = cq.Assembly(name='SignMotion_R2')
    for name, solid, colour, group, kind in items:
        M = T[group]
        loc = cq.Location(cq.Plane(origin=tuple(M[:3, 3]), xDir=tuple(M[:3, 0]), normal=tuple(M[:3, 2])))
        doc.add(solid, name=name, loc=loc, color=cq.Color(*[v/255 for v in bytes.fromhex(colour)]))
    doc.export(str(ROOT/'SignMotion_R2.step'))


if __name__ == '__main__':
    parts = d.printed()
    # --prints and --assembly are independent and may run side by side
    if '--assembly' not in sys.argv:
        write_prints(parts)
    if '--prints' not in sys.argv:
        assemble(parts)
        export()
    print(len(parts), 'printable parts,', len(items), 'assembly items')
