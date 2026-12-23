"""Write poses.json (4x4 matrices per group) and a face bitmap for render.py."""
import json
from math import sin, cos, radians
import design as d, kinematics as kin
json.dump({k: {g: M.round(6).tolist() for g, M in kin.shape(k).items()} for k in kin.SHAPES}, open('poses.json', 'w'))
# faces.txt comes from the firmware itself: tests/state faces > faces.txt
rows = open('faces.txt').read().split()
MOOD = 1                    # order: sleep calm focus show happy care love worry
px = {(x, y) for y in range(64) for x in range(128) if rows[MOOD*64+y][x] == '1'}
t = radians(d.FACE_TILT)
y = d.FACE_Y-16+d.SCREEN_H*sin(t)/cos(t)+3.5/cos(t)
json.dump(dict(tilt=d.FACE_TILT, y=y, z=6+d.SCREEN_H, pixels=sorted(px)), open('face.json', 'w'))
