"""Interference check over every handshape and every firmware transition.
Nominal rigid geometry only. This is not a strength, friction or wear test.
"""
import itertools, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import trimesh as tm
import manifold3d as m
import kinematics as kin

HERE = Path(__file__).resolve().parent
info = json.loads((HERE/'groups.json').read_text())
IGNORE = ('Pivot', 'Pin_', 'Cover_head', 'Cord', 'Foot', 'Standoff')
# Mating contacts that are meant to touch or be screwed together
TOUCH = [{'S6_horn', 'P04_rotor'}]
solids = None


def load():
    global solids
    scene = tm.load_scene(HERE/'assembly.glb')
    solids = {}
    for node in scene.graph.nodes_geometry:
        if node.startswith(IGNORE):
            continue
        _, key = scene.graph[node]
        mesh = scene.geometry[key].copy()
        mesh.merge_vertices(merge_tex=True, merge_norm=True)
        s = m.Manifold(m.Mesh(np.array(mesh.vertices, np.float32), np.array(mesh.faces, np.uint32)))
        assert s.status() == m.Error.NoError, (node, s.status())
        solids[node] = s


def check(job):
    if solids is None:
        load()
    label, state = job
    T = kin.transforms(*state)
    moved = {k: s.transform(T[info[k]['group']][:3]) for k, s in solids.items()}
    box = {k: np.array(s.bounding_box()) for k, s in moved.items()}
    hits = []
    for a, b in itertools.combinations(moved, 2):
        ga, gb = info[a]['group'], info[b]['group']
        if ga == gb and label != 'REST':
            continue
        if {a, b} in TOUCH or (info[a]['kind'] != 'print' and info[b]['kind'] != 'print'):
            continue
        if (box[a][3:] <= box[b][:3]).any() or (box[b][3:] <= box[a][:3]).any():
            continue
        v = (moved[a] ^ moved[b]).volume()
        if v > 0.5:
            hits.append((a, b, round(v, 1)))
    return label, state, hits


def state_of(s, yaw=0):
    return (tuple(s['curl']), s['spread'], s['swing'], s['lift'], yaw)


def lerp(a, b, t):
    f = lambda p, q: p+(q-p)*t
    return (tuple(f(p, q) for p, q in zip(a[0], b[0])), *[f(p, q) for p, q in zip(a[1:], b[1:])])


def path(target):
    """Same order as the firmware: thumb clears, fingers and spread, lift, swing, settle."""
    c, sp, sw, li, _ = target
    c0, sp0, sw0, li0, _ = state_of(kin.SHAPES['REST'])
    clear = kin.CLEAR if sw > 0 else li
    return [(c0, sp0, sw0, li0, 0), (c, sp, sw0, li0, 0), (c, sp, sw0, clear, 0),
            (c, sp, sw, clear, 0), (c, sp, sw, li, 0)]


def jobs():
    out = []
    for n, s in kin.SHAPES.items():
        out.append((n, state_of(s)))
        for yaw in (-20, 20):
            out.append((f'{n} yaw {yaw}', state_of(s, yaw)))
        p = path(state_of(s))
        for a, b in zip(p, p[1:]):
            if a != b:
                out += [(f'to {n}', lerp(a, b, t)) for t in np.linspace(0.1, 0.9, 7)]
    return out


if __name__ == '__main__':
    todo = jobs()
    with ProcessPoolExecutor(6) as pool:
        results = list(pool.map(check, todo, chunksize=8))
    pairs = {}
    for label, state, hits in results:
        for a, b, v in hits:
            pairs.setdefault((a, b), []).append((v, label))
    print(len(todo), 'states checked,', len(pairs), 'interfering pairs')
    for k, v in sorted(pairs.items(), key=lambda q: -max(q[1])[0]):
        print(k, 'max', max(v), 'in', len(v), 'states', sorted({l for _, l in v})[:8])
    sys.exit(bool(pairs))
