"""Forward kinematics shared by the validator, the renderer and the letter table."""
import json
from math import radians, degrees, sin, cos, atan2, hypot
from pathlib import Path
import numpy as np
import design as d

FLEX_MAX = 83           # degrees at each hinge when a drum reaches full travel
SPREAD_MAX = 12         # index angle in degrees
CLEAR = 62              # lift that carries the thumb over a closed fist

# finger curl 0..100 (index, middle, ring, pinky), spread 0..100, swing deg, lift deg.
# Swing 0 is straight up, -90 points away from the hand, positive crosses the palm.
SHAPES = json.loads((Path(__file__).parent/'shapes.json').read_text())


def rot(axis, deg, about):
    a = radians(deg)
    x, y, z = axis
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    R = np.eye(3)+sin(a)*K+(1-cos(a))*K@K
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = np.array(about)-R@np.array(about)
    return T


def solve(f, lo, hi):
    """Plain bisection on a bracket with a sign change."""
    a = f(lo)
    assert a*f(hi) <= 0, 'linkage cannot close'
    for _ in range(50):
        m = (lo+hi)/2
        if a*f(m) <= 0:
            hi = m
        else:
            lo, a = m, f(m)
    return (lo+hi)/2


def spread(percent):
    """Return crank, index, ring and pinky angles for a spread command."""
    index = SPREAD_MAX*percent/100
    crank = solve(lambda c: d.dist(d.tail_point(0, index), d.pin_point(True, c))-d.LINK_INDEX, -5, 75)
    ring = solve(lambda r: d.dist(d.tail_point(2, r), d.pin_point(False, crank))-d.LINK_RING, -3, 25)
    pinky = solve(lambda p: d.dist(d.tail_point(2, ring), d.tail_point(3, p))-d.LINK_PINKY, -3, 40)
    return crank, index, ring, pinky


def place_link(p, q):
    """Move a link drawn along +X from the origin onto two XZ points."""
    T = rot((0, 1, 0), -degrees(atan2(q[1]-p[1], q[0]-p[0])), (0, 0, 0))
    T[0, 3], T[2, 3] = p
    return T


def transforms(curl, spread_pct, swing, lift, yaw=0):
    crank, a, r, p = spread(spread_pct)
    world = np.eye(4)
    world[:3, 3] = (0, d.WRIST_Y, d.DECK)
    world = rot((0, 0, 1), yaw, (0, d.WRIST_Y, 0))@world
    T = {'base': np.eye(4), 'wrist': world}
    Y = (0, 1, 0)
    knuckles = [rot(Y, -a, (d.AXES[0], 0, d.PIVOT)), np.eye(4),
                rot(Y, r, (d.AXES[2], 0, d.PIVOT)), rot(Y, p, (d.AXES[3], 0, d.PIVOT))]
    for i, K in enumerate(knuckles):
        c = curl[i]*FLEX_MAX/100
        hinge = rot((1, 0, 0), c, (d.AXES[i], 0, d.KNUCKLE))
        outer = rot((1, 0, 0), c, (d.AXES[i], 0, d.KNUCKLE+d.LENGTHS[i][0]))
        T[f'knuckle{i}'] = world@K
        T[f'finger{i}'] = world@K@hinge
        T[f'tip{i}'] = world@K@hinge@outer
        T[f'reel{i}'] = world@rot(Y, uptake_angle(c), (d.SERVO_X[i], 0, d.SERVO_Z))
    T['crank'] = world@rot(Y, crank, (d.CRANK[0], 0, d.CRANK[1]))
    T['link_index'] = world@place_link(d.tail_point(0, a), d.pin_point(True, crank))
    T['link_ring'] = world@place_link(d.pin_point(False, crank), d.tail_point(2, r))
    T['link_pinky'] = world@place_link(d.tail_point(2, r), d.tail_point(3, p))
    swing_T = rot(Y, swing, d.PAN)
    x, y, z = d.PAN
    T['yoke'] = world@swing_T
    T['thumb'] = world@swing_T@rot((1, 0, 0), lift, (x, y+d.TILT_Y, z+d.TILT_U))
    if d.HAND == 'right':
        flip = np.diag([-1., 1, 1, 1])
        T = {k: flip@M@flip for k, M in T.items()}
    return T


def uptake(deg):
    """Cord length in mm drawn in when both hinges bend by deg."""
    t = radians(deg/2)
    return 4*(d.EDGE*(1-cos(t))+d.OFFSET*sin(t))


def uptake_angle(deg):
    return degrees(uptake(deg)/d.DRUM_R)


def shape(name, yaw=0):
    s = SHAPES[name]
    return transforms(s['curl'], s['spread'], s['swing'], s['lift'], yaw)
