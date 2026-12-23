"""Blender 5.x: blender -b -P render.py -- <out dir> <job> [job ...]
Jobs are letters (A, ILY, ...), hero, back, side or exploded.
"""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Matrix, Vector
HERE = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index('--')+1:]
out, jobs = Path(args[0]), args[1:]
poses = json.loads((HERE/'poses.json').read_text())
info = json.loads((HERE/'groups.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(HERE/'assembly.glb'))
scene = bpy.context.scene
obs = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
# undo the glTF Y-up conversion so vertices are plain CAD millimetres
fix = Matrix.Rotation(-math.pi/2, 4, 'X')
for o in obs.values():
    o.data.transform(fix @ o.matrix_world); o.matrix_world = Matrix(); o.parent = None
    o.data.shade_smooth()
    try: o.data.set_sharp_from_angle(angle=math.radians(32))
    except AttributeError: pass

def mat(name, rgb, rough=.5, metal=0, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    return m
lin = lambda h: [((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (0, 2, 4)]
mats = {}
for n, o in obs.items():
    c = info[n]['colour']
    if c not in mats:
        mats[c] = mat(c, lin(c), .12 if c == '05090C' else .48, .9 if c in ('A7B0B4', 'D8B25A') else 0)
    o.data.materials.clear(); o.data.materials.append(mats[c])
S = .001*10      # 1 unit = 100 mm
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (.80, .86, .88, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=5000, location=(0, 0, -.08)); floor = bpy.context.object
floor.data.materials.append(mat('floor', (.72, .78, .78), .75))
for loc, e, size in [((-4, -6, 7), 420, 4), ((6, -3, 4), 170, 5), ((1, 6, 6), 300, 4)]:
    l = bpy.data.lights.new('k', 'AREA'); l.energy = e; l.size = size
    o = bpy.data.objects.new('k', l); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.5))-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
# pixel face on the OLED, drawn as emissive quads from face.json
glow = mat('glow', (.55, .95, 1), .5, 0, 5)
face = json.loads((HERE/'face.json').read_text())
verts, faces = [], []
t = math.radians(face['tilt'])
for px, py in face['pixels']:
    x = (px-64)*55/128; h = (32-py)*27.5/64; w = 55/128*.45
    k = len(verts)
    for dx, dh in ((-w, -w), (w, -w), (w, w), (-w, w)):
        a, b = x+dx, h+dh
        verts.append((a, face['y']+b*math.sin(t)-.1*math.cos(t), face['z']+b*math.cos(t)))
    faces.append((k, k+1, k+2, k+3))
me = bpy.data.meshes.new('eyes'); me.from_pydata(verts, [], faces); me.materials.append(glow)
eyes = bpy.data.objects.new('eyes', me); scene.collection.objects.link(eyes); eyes.matrix_world = Matrix.Scale(S, 4)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); scene.collection.objects.link(cam); scene.camera = cam; cam.data.clip_end = 3000
scene.render.engine = 'CYCLES'; scene.cycles.samples = 28; scene.cycles.use_denoising = True
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for q in p.devices: q.use = True
    scene.cycles.device = 'GPU'
except Exception as e: print('CPU render', e)
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'

def view(loc, aim, lens, w, h):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = w, h
def explode(n):
    g = info[n]['group']; T = {'P06': (0, -70, 0), 'P07': (0, 80, 0), 'P17': (0, 0, 70), 'P15': (0, -60, 0), 'P16': (0, 0, 0)}
    if n[:3] in T: return T[n[:3]]
    if n.startswith(('Cover_head', 'Pivot')): return (0, -100, 0)
    if n.startswith('Oled'): return (0, -30, 0)
    if n.startswith(('S0', 'S1', 'S2', 'S3', 'P08', 'Cord')): return (0, -35, -0)
    if n.startswith('S7'): return (0, 50, 0)
    if g in ('yoke', 'thumb') or n.startswith('S4'): return (60, -45, 0)
    if g.startswith(('knuckle', 'link', 'crank')): return (0, -20, 45)
    if g.startswith(('finger', 'tip')): return (0, -20, 75 if g[0] == 'f' else 100)
    if g == 'wrist' and n != 'P04_rotor': return (0, 0, 30)
    return (0, 0, 0)
for job in jobs:
    pose = {'hero': 'ILY', 'back': 'V', 'side': 'S', 'exploded': '5'}.get(job, job)
    T = poses[pose]
    for n, o in obs.items():
        M = Matrix(T[info[n]['group']])
        if job == 'exploded':
            M = Matrix.Translation(explode(n)) @ M
        o.matrix_world = Matrix.Scale(S, 4) @ M
        o.hide_render = info[n]['kind'] == 'cord' and job != 'exploded'
    eyes.hide_render = job in ('back', 'exploded')
    if job == 'hero': view((-3.8, -9.0, 3.4), (0, -.2, 1.30), 68, 1600, 1200)
    elif job == 'back': view((5.2, 8.2, 4.6), (0, 0, 1.45), 74, 1400, 1200)
    elif job == 'side': view((8.6, -3.4, 3), (0, -.2, 1.3), 92, 1200, 1200)
    elif job == 'exploded': view((-7.6, -12.5, 5.2), (0, -.2, 1.75), 84, 1600, 1500)
    else: view((-1.6, -9.4, 2.7), (0, -.3, 1.48), 84, 640, 800)
    scene.render.filepath = str(out/f'{job}.png'); bpy.ops.render.render(write_still=True)
