"""SignMotion R2 printable parts. Dimensions in mm. Python 3.13, CadQuery 2.8.

Hand frame: +Z points to the fingertips, -Y is the palm side, the origin sits on
top of the wrist rotor. The hand is modelled as a left hand and mirrored when
HAND is 'right', the usual hand for ASL fingerspelling. World frame: Z=0 is the underside of the base plate.
The wrist bearing stack is carried over from R1. Everything above it is new.
"""
import cadquery as cq
from math import radians, sin, cos

HAND = 'right'
# ---- fingers -------------------------------------------------------------
AXES = [-33, -11, 11, 33]                       # index, middle, ring, pinky
LENGTHS = [(45, 43), (50, 46), (46, 43), (37, 35)]
KNUCKLE = 155                                   # flexion hinge height
EDGE = 8.5
OFFSET = 4.65                                   # cord distance from the hinge
CORD_X = 3.3                                    # flexor cord clears the pivot screw
DRUM_R = 9.25                                   # drum radius plus half a cord
SERVO_X = [a + CORD_X - DRUM_R for a in AXES]
SERVO_Z = 40
# ---- spread linkage ------------------------------------------------------
PIVOT = 136
TAIL = {0: 118, 2: 114, 3: 121}                 # link hole height per knuckle
CRANK = (-11, 116)
CRANK_R = 6
# ---- thumb ---------------------------------------------------------------
PAN = (-54, -14, 83)                            # horn face of the swing servo
TILT_U, TILT_Y = 8, -12                       # lift axis relative to PAN
THUMB_LEN = 72
# ---- base ----------------------------------------------------------------
WRIST_Y = -40
DECK = 58
MOUNT = [(x, y) for x in (-40, 40) for y in (0, 9)]
STACK = [(x, y) for x in (-25, 25) for y in (-25, 25)]
DRIVER = (-47, 57)
DRIVER_HOLES = [(x, y) for x in (-45, 45) for y in (-27, 27)]
UNO = (54, 57)
UNO_HOLES = [(15.24, 50.8), (13.97, 2.54), (66.04, 35.56), (66.04, 7.62)]
BOARDS = ([(DRIVER[0]+x, DRIVER[1]+y) for x, y in DRIVER_HOLES]
          + [(UNO[0]+34.29-x, UNO[1]+26.67-y) for x, y in UNO_HOLES])
HOOD_POSTS = [(-103, 22), (103, 22), (-103, 94), (103, 94)]
FACE_Y = -101
FACE_SCREWS = [(-36, FACE_Y+13), (36, FACE_Y+13)]
FACE_TILT = 20
COVER_POSTS = [(-18, 62), (25, 62), (-20, 96), (24, 96)]
SHELL_POSTS = [(-38, 138), (38, 138), (-50, 17), (41, 17)]
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def block(w, d, h, x, y, z, r=0, axis="Z"):
    part = cq.Workplane("XY").box(w, d, h)
    if r:
        part = part.edges("|"+axis).fillet(r)
    return part.val().translate((x, y, z))


def span(x0, x1, y0, y1, z0, z1, r=0, axis="Z"):
    return block(x1-x0, y1-y0, z1-z0, (x0+x1)/2, (y0+y1)/2, (z0+z1)/2, r, axis)


def cylinder(r, length, x, y, z, axis=Z):
    start = cq.Vector(x, y, z) - cq.Vector(*axis)*(length/2)
    return cq.Solid.makeCylinder(r, length, start, cq.Vector(*axis))


def rod(r, a, b):
    """Cylinder between two points."""
    d = cq.Vector(*b) - cq.Vector(*a)
    return cq.Solid.makeCylinder(r, d.Length, cq.Vector(*a), d)


def shift(s, x=0, y=0, z=0):
    return s.translate((x, y, z))


def turn(s, axis, angle, about=(0, 0, 0)):
    return s.rotate(about, (cq.Vector(*about)+cq.Vector(*axis)).toTuple(), angle)


def xz(points, front, back, r=0):
    w = cq.Workplane("XZ", origin=(0, back, 0)).polyline(points).close().extrude(back-front)
    if r:
        w = w.edges("|Y").fillet(r)
    return w.val()


def soften(s, selector, r):
    return cq.Workplane(obj=s).edges(selector).fillet(r).val()


def servo_cut(shape, x, front, z, thickness, screw=1.15):
    """Opening for a vertical micro servo whose shaft faces -Y.
    screw=1.15 clears M2 with a nut, 0.85 lets M2 cut its own thread."""
    yc = front+thickness/2
    shape = shape.cut(block(13.2, thickness+3, 23.8, x, yc, z-5.4, 0.65, "Y"))
    for dz in (-13.85, 13.85):
        shape = shape.cut(cylinder(screw, thickness+3, x, yc, z-5.4+dz, Y))
    return shape


# ---- base and wrist ------------------------------------------------------
def desk():
    plate = span(-108, 108, -124, 100, 0, 6, 15)
    plate = cq.Workplane(obj=plate).edges(">Z").chamfer(1.4).val()
    holes = BOARDS + [(x, y+WRIST_Y) for x, y in STACK] + FACE_SCREWS + HOOD_POSTS
    for x, y in holes:
        plate = plate.cut(cylinder(1.8, 10, x, y, 3))
    # Cable-tie slots in front of both boards
    for cx, cy in [(-57, 14), (55, 14)]:
        for offset in (-5, 5):
            plate = plate.cut(block(2.8, 6, 10, cx+offset, cy, 3, 1.2))
    for side in (-1, 1):
        for i in range(5):
            slot = block(5, 26-3*i, 10, side*(64+i*7), -59, 3, 2.45)
            plate = plate.cut(turn(slot, Z, -side*18, (side*(64+i*7), -59, 3)))
    return plate


def cradle():
    body = block(72, 72, 5, 0, 0, 29.5, 9)
    for x, y in STACK:
        body = body.fuse(cylinder(6, 21.5, x, y, 16.75))
        body = body.cut(cylinder(1.75, 31, x, y, 19))
    return turn(servo_cut(turn(body, X, 90), 0, -32, 0, 5), X, -90)


def socket():
    body = block(72, 72, 17, 0, 0, 40.5, 9)
    body = body.cut(cylinder(23.6, 21, 0, 0, 40.5))
    body = body.cut(cylinder(26.12, 9, 0, 0, 46.5))
    for x, y in STACK:
        body = body.cut(cylinder(1.75, 20, x, y, 40.5))
        body = body.cut(cylinder(3.3, 5, x, y, 48))
    return body


def rotor():
    disk = cylinder(57, 7, 0, 0, 54.5)
    disk = cq.Workplane(obj=disk).edges(">Z").chamfer(1.2).val()
    disk = disk.fuse(cylinder(21.45, 2.2, 0, 0, 50.1))
    disk = disk.fuse(cylinder(19.9, 7.0, 0, 0, 46))
    disk = disk.cut(block(30, 6.8, 11, 0, 0, 44.5, 2.3))
    disk = disk.cut(cylinder(5.5, 21, 0, 0, 50))
    for x, y in MOUNT:
        disk = disk.cut(cylinder(1.8, 12, x, y, 54))
        disk = disk.cut(cylinder(3.3, 4.5, x, y, 52.2))
    for x in (-23, 23):
        for dx in (-5, 5):
            disk = disk.cut(block(3, 7, 11, x+dx, 32, 54, 1.2))
    return disk


# ---- fingers -------------------------------------------------------------
def lugs(x, z, tongue):
    """The tongue rises to the outer link, the clevis falls to the inner one."""
    spans = [(x, 10.0)] if tongue else [(x-7.5, 4.2), (x+7.5, 4.2)]
    sign = 1 if tongue else -1
    pieces = []
    for xc, width in spans:
        cap = cylinder(3.85, width, xc, 0, z, X)
        cap = cap.fuse(block(width, 7.7, 9, xc, 0, z+sign*4.5))
        pieces.append(cap.cut(cylinder(1.14, 26, x, 0, z, X)))
    # Dorsal stop pads flank the return elastic
    for dx in (-3.3, 3.3):
        pieces.append(block(2.4, 2.75, 8.8, x+dx, 5.25, z+sign*4.6))
    return pieces


def digit(length, tip=False):
    end = length if tip else length-EDGE
    body = span(-9.6, 9.6, -6.8, 6.8, EDGE, end, 2.3)
    if tip:
        body = soften(body, ">Z", 4.6)
        for z in (length-14, length-10, length-18):          # grip lines
            body = body.cut(cylinder(0.65, 23, 0, -6.9, z, X))
    else:
        body = body.fuse(*lugs(0, length, False))
    body = body.fuse(*lugs(0, 0, True))
    top = length-9 if tip else end+1
    body = body.cut(rod(0.95, (CORD_X, -OFFSET, EDGE-1), (CORD_X, -OFFSET, top)))
    body = body.cut(rod(1.05, (0, OFFSET, EDGE-1), (0, OFFSET, top)))
    if tip:
        # Knot pocket behind the fingertip, reached from the dorsal side
        body = body.cut(span(-5, 5, -5.7, 9, length-13, length-7.5, 1.2, "Y"))
    return body


def knuckle(tail_z=None):
    """Spread pivot below the finger. tail_z=None gives the fixed middle block."""
    body = span(-9.6, 9.6, -6.8, 6.8, PIVOT-10, KNUCKLE-EDGE, 1.6)
    body = body.fuse(*lugs(0, KNUCKLE, False))
    if tail_z:
        body = body.fuse(span(-5, 5, -6.8, -0.6, tail_z-5, PIVOT-6, 1.2))
        body = body.cut(cylinder(0.8, 5.2, 0, -2.6, tail_z, Y))
    else:
        body = body.cut(cylinder(1.35, 20, -5.5, 0, PIVOT-6, Y))
    body = body.cut(cylinder(1.35, 20, 0, 0, PIVOT, Y))
    body = body.cut(rod(0.95, (CORD_X, -OFFSET, 100), (CORD_X, -OFFSET, KNUCKLE)))
    # Elastic ends in a bead pocket, so spreading never pulls on it
    body = body.cut(rod(1.05, (0, OFFSET, 141.5), (0, OFFSET, KNUCKLE)))
    body = body.cut(cylinder(2.6, 5, 0, 4.7, 141.7, Y))
    return body


# ---- palm ----------------------------------------------------------------
def chassis():
    body = span(-56, 46, -5, 20, 0, 11, 4)
    body = body.fuse(span(-55, 45, 13, 20, 3, 68), span(-44, 44, 7.2, 20, 62, 145, 3, "Y"),
                     span(-67, -42, 0.5, 20, 58, 98, 4, "Y"))
    for x, z in COVER_POSTS:
        body = body.fuse(cylinder(4, 17, x, 0.5, z, Y))
        body = body.cut(cylinder(1.25, 22, x, 2, z, Y))
    for x, y in MOUNT:
        body = body.cut(cylinder(1.8, 16, x, y, 6))
        trap = cq.Workplane("XY", origin=(x, y, 8.2)).polygon(6, 6.65).extrude(3.3).val()
        body = body.cut(trap)
    for x in SERVO_X:
        body = servo_cut(body, x, 13, SERVO_Z, 7)
    # Thumb swing servo, nuts reached from the rear pocket
    px, _, pz = PAN
    body = servo_cut(body, px, 0.5, pz, 7)
    body = body.cut(span(px-7, px+7, 7.5, 24, pz-23, pz+12.4))
    # Spread servo drops in from the back, ears recessed 3.5 mm
    cx, cz = CRANK
    body = servo_cut(body, cx, 7, cz, 13, 0.85)
    body = body.cut(span(cx-6.6, cx+6.6, 16.5, 24, cz-22, cz+11.2))
    for x in AXES:
        body = body.cut(cylinder(1.08, 12, x, 11, PIVOT, Y))
    body = body.cut(cylinder(1.08, 12, AXES[1]-5.5, 11, PIVOT-6, Y))
    for x, z in SHELL_POSTS:
        body = body.cut(cylinder(1.25, 12, x, 15, z, Y))
    # Lightening pockets that double as wire windows
    for x0, x1, z0, z1 in [(4, 20, 80, 106), (28, 40, 80, 124), (-38, -24, 104, 126)]:
        body = body.cut(span(x0, x1, 0, 30, z0, z1, 3, "Y"))
    return body


COVER_OUTLINE = [(-55, 11.4), (48, 11.4), (48, 146), (-43.5, 146), (-46, 104),
                 (-67, 98), (-67, 60), (-55, 52)]


def cover():
    body = xz(COVER_OUTLINE, -12.4, -8, 4)
    body = soften(body, "<Y", 1.6)
    pad = span(-43, 43, -8.2, -7.1, 128, 144, 1, "Y")
    body = body.fuse(pad, span(45.6, 48, -9, 7, 16, 120), span(-55, -52.6, -9, 12.8, 16, 49))
    for x, z in COVER_POSTS:
        body = body.cut(cylinder(1.7, 20, x, -8, z, Y))
        body = body.cut(cylinder(3.1, 4, x, -13, z, Y))
    for x in AXES:
        body = body.cut(cylinder(1.4, 20, x, -8, PIVOT, Y))
        body = body.cut(cylinder(2.5, 4, x, -12.4, PIVOT, Y))
    body = body.cut(cylinder(1.4, 20, AXES[1]-5.5, -8, PIVOT-6, Y))
    body = body.cut(cylinder(2.5, 4, AXES[1]-5.5, -12.4, PIVOT-6, Y))
    body = body.cut(cylinder(9, 20, PAN[0], -10, PAN[2], Y))
    return body


def shell():
    """Dorsal cover over the servo bodies."""
    outline = [(-55, 13), (46, 13), (46, 145), (-43, 145), (-43, 102), (-67, 98),
               (-67, 58), (-55, 52)]
    inner = [(-52.6, 5), (43.6, 5), (43.6, 142.6), (-40.6, 142.6), (-40.6, 99.8), (-64.6, 96),
             (-64.6, 59.2), (-52.6, 53)]
    body = xz(outline, 20.2, 46, 3)
    body = soften(body, ">Y", 5)
    body = body.cut(xz(inner, 10, 43.6))
    for x, z in SHELL_POSTS:
        body = body.fuse(span(x-4.5, x+4.5, 20.2, 44.5, z-3.9, z+4.5))
        body = body.cut(cylinder(1.7, 40, x, 30, z, Y))
        body = body.cut(cylinder(3.2, 30, x, 41, z, Y))
    for i in range(6):                                      # vents
        body = body.cut(span(-22, 22, 40, 50, 60+i*8, 63+i*8, 1.4, "Y"))
    return body


def reel():
    drum = cylinder(9, 6, 0, -3, 0, Y)
    for y in (-0.7, -5.3):
        drum = drum.fuse(cylinder(10.5, 1.4, 0, y, 0, Y))
    drum = drum.cut(cylinder(2.65, 9, 0, -3, 0, Y))
    for x in (-6, 6):
        drum = drum.cut(cylinder(0.68, 6.5, x, -2.5, 0, Y))
    drum = drum.cut(cylinder(0.9, 7, 0, -3, -8.4))
    drum = drum.cut(cylinder(1.2, 5, 0, -5, -5.9, Y))
    return drum


def crank():
    """Horn face at y=0. Link screws sit at +Z and -Z, horn screws at +X and -X."""
    disc = cylinder(8.6, 2.3, 0, -1.15, 0, Y)
    disc = disc.cut(cylinder(2.65, 6, 0, 0, 0, Y))
    for x, z in [(CRANK_R, 0), (-CRANK_R, 0), (0, CRANK_R), (0, -CRANK_R)]:
        disc = disc.cut(cylinder(0.8, 6, x, 0, z, Y))
    return disc


def link(length, boss=False):
    """Flat link along +X from hole to hole, 2.2 mm thick, centred on y=0."""
    body = span(0, length, -1.1, 1.1, -2.4, 2.4)
    for x in (0, length):
        body = body.fuse(cylinder(3.2, 2.2, x, 0, 0, Y))
    if boss:                                                # spacer at the pinky end
        body = body.fuse(cylinder(3.2, 4.5, length, -1.15, 0, Y))
    for x in (0, length):
        body = body.cut(cylinder(1.1, 12, x, 0, 0, Y))
    return body


def tail_point(i, angle=0):
    """Link hole of knuckle i after rotating it outward by angle degrees."""
    a = radians(angle)*(1 if i == 0 else -1)
    arm = PIVOT-TAIL[i]
    return AXES[i]+arm*sin(a), PIVOT-arm*cos(a)


def pin_point(upper, angle=0):
    a = radians(angle)
    s = 1 if upper else -1
    return CRANK[0]+s*CRANK_R*sin(a), CRANK[1]+s*CRANK_R*cos(a)


def dist(a, b):
    return ((a[0]-b[0])**2+(a[1]-b[1])**2)**0.5


LINK_INDEX = dist(tail_point(0), pin_point(True))
LINK_RING = dist(tail_point(2), pin_point(False))
LINK_PINKY = dist(tail_point(2), tail_point(3))


def yoke():
    """Drawn with the thumb pointing up. Swing horn face is y=0."""
    body = span(-10, 26, -3, 0, -15.5, 20.5, 3, "Y")
    wall = span(21, 26, -21.5, -1, -16.5, 21.5, 2, "X")
    body = body.fuse(wall)
    # Lift servo: shaft faces -X at (z=TILT_U, y=TILT_Y)
    tool = span(-60, 60, -60, 60, -60, 60)
    keep = tool.cut(servo_cut(tool, 0, -60, 0, 120, 0.85))
    keep = shift(turn(keep, Z, -90), 0, TILT_Y, TILT_U)
    body = body.cut(keep.intersect(span(18, 30, -40, 10, -40, 40)))
    body = body.cut(cylinder(2.65, 10, 0, 0, 0, Y))
    for x in (-6, 6):
        body = body.cut(cylinder(0.8, 10, x, 0, 0, Y))
    return body


def thumb():
    """Origin on the lift axis, pointing up. Horn mates with the +X face."""
    body = span(-6.5, 6.5, -6.2, 6.2, -6.9, THUMB_LEN, 5.9, "X")
    body = cq.Workplane(obj=body).edges("<X").fillet(4).edges(">X").fillet(1.2).val()
    body = body.cut(cylinder(2.65, 30, 0, 0, 0, X))
    for z in (6,):
        body = body.cut(cylinder(0.68, 6.5, 4, 0, z, X))
    for z in (THUMB_LEN-10, THUMB_LEN-14, THUMB_LEN-18):
        body = body.cut(cylinder(0.65, 30, 0, 6.3, z, X))
    return body


def cap():
    """Slides over the lift servo body and is glued to the yoke wall."""
    c = TILT_U-5.4
    body = span(26, 45, TILT_Y-8.2, TILT_Y+8.2, c-13.4, c+13.4, 3, "X")
    body = soften(body, ">X", 2)
    body = body.cut(span(20, 43.2, TILT_Y-6.5, TILT_Y+6.5, c-11.8, c+11.8))
    return body.cut(span(20, 36, TILT_Y-2.5, TILT_Y+2.5, c-20, c))      # lead exit


# ---- face and hood -------------------------------------------------------
def lean(solid, depth, h):
    """Put a part drawn on the XZ plane at a depth behind the sloping front."""
    t = radians(FACE_TILT)
    return shift(turn(solid, X, -FACE_TILT), 0, -16+h*sin(t)/cos(t)+depth/cos(t), h)


FACE_H = 43.5
SCREEN_H = 20.5
CLAMP_H = (8.5, 32.5)


def face():
    """Leaning OLED housing, bolted from below. Origin on the base plate top."""
    k = sin(radians(FACE_TILT))/cos(radians(FACE_TILT))
    side = [(-16, 0), (22, 0), (22, FACE_H), (-16+FACE_H*k, FACE_H)]
    body = cq.Workplane("YZ", origin=(-46, 0, 0)).polyline(side).close().extrude(92).val()
    body = cq.Workplane(obj=body).edges("not(<Z)").fillet(4).val()
    inner = [(-12.4-k, -1), (24, -1), (24, FACE_H-2.5), (-12.4+(FACE_H-2.5)*k, FACE_H-2.5)]
    body = body.cut(cq.Workplane("YZ", origin=(-43, 0, 0)).polyline(inner).close().extrude(86).val())
    # Viewing window for the 55.0 x 27.5 mm active area
    body = body.cut(lean(block(57, 20, 29.5, 0, 0, 0, 2, "Y"), 2, SCREEN_H))
    for x, y in [(-36, 13), (36, 13)]:
        body = body.fuse(cylinder(5, FACE_H-2, x, y, (FACE_H-2)/2))
        body = body.cut(cylinder(1.25, 24, x, y, 5))
    # Bosses for the two retaining bars, normal to the sloping front
    for x in (-39.6, 39.6):
        for h in CLAMP_H:
            boss = cylinder(3, 4.6, 0, 0, 0, Y).cut(cylinder(0.85, 6, 0, 1.3, 0, Y))
            body = body.fuse(lean(shift(boss, x), 5.0, h))
    return body


def clamp():
    """Bar across the back of the display board. Two needed, foam tape under each."""
    bar = span(-43, 43, 0, 3, -3.5, 3.5, 3, "Y")
    for x in (-39.6, 39.6):
        bar = bar.cut(cylinder(1.15, 10, x, 0, 0, Y))
    return bar


def hood():
    """Electronics cover. World XY, z measured from the base plate top."""
    body = span(-108, 108, 16, 100, 0, 36, 13)
    body = soften(body, ">Z", 4)
    body = body.cut(span(-105.6, 105.6, 18.4, 97.6, -1, 33.6, 10.6))
    for x, y in HOOD_POSTS:
        sx = -1 if x < 0 else 1
        body = body.fuse(cylinder(4.4, 35, x, y, 17.5).intersect(span(-108, 108, 16, 100, 0, 36, 13)))
        body = body.cut(cylinder(1.25, 24, x, y, 5))
    body = body.cut(span(100, 112, 34, 68, 4, 26, 2, "X"))    # USB-C side
    body = body.cut(span(-112, -100, 48, 80, 4, 26, 2, "X"))  # power entry
    body = body.cut(span(-88, 28, 10, 24, -1, 16))            # servo and display leads
    body = body.cut(cylinder(6.1, 12, 11.3, 58, 35))          # servo power button
    for i in range(9):
        for side in (-1, 1):
            body = body.cut(span(side*52-28, side*52+28, 28+i*7, 31+i*7, 30, 40, 1.4))
    return body


def gauge():
    """Print this first: bearing seat, servo pocket and every critical hole."""
    sample = block(113, 62, 7, 0, 0, 3.5, 5)
    sample = sample.cut(cylinder(26.12, 10, -25, 0, 3.5))
    sample = sample.cut(block(13.2, 23.8, 12, 16, 0, 3.5, 0.65))
    for y in (-13.85, 13.85):
        sample = sample.cut(cylinder(1.15, 12, 16, y, 3.5))
    for y, r in [(-24, 0.8), (-16, 0.95), (-8, 1.08), (0, 1.14), (8, 1.25), (16, 1.35), (24, 1.75)]:
        sample = sample.cut(cylinder(r, 12, 38, y, 3.5))
    return sample


def printed():
    parts = dict(
        P01_base=desk(), P02_cradle=cradle(), P03_socket=socket(), P04_rotor=rotor(),
        P05_chassis=chassis(), P06_palm_cover=cover(), P07_back_shell=shell(),
        P08_drum=reel(), P09_crank=crank(), P10_link_index=link(LINK_INDEX),
        P11_link_ring=link(LINK_RING), P12_link_pinky=link(LINK_PINKY, True),
        P13_yoke=yoke(), P14_thumb=thumb(), P15_face=face(), P16_clamp=clamp(),
        P17_hood=hood(), P18_servo_cap=cap(), K1_index=knuckle(TAIL[0]), K2_middle=knuckle(),
        K3_ring=knuckle(TAIL[2]), K4_pinky=knuckle(TAIL[3]), T01_fit=gauge())
    for a, b in LENGTHS:
        parts[f'F{a}_proximal'] = digit(a)
        parts[f'D{b}_tip'] = digit(b, True)
    parts = {name: s.clean() for name, s in parts.items()}
    if HAND == 'right':
        for name in parts:
            if name not in BASE_PARTS:
                parts[name] = mirror(parts[name])
    return parts


BASE_PARTS = ('P01_base', 'P02_cradle', 'P03_socket', 'P15_face', 'P16_clamp', 'P17_hood', 'T01_fit')


def mirror(s):
    return s.mirror('YZ')


if __name__ == '__main__':
    for name, s in printed().items():
        b = s.BoundingBox()
        print(f'{name:16} solids={len(s.Solids())} valid={s.isValid()} '
              f'{b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f}  {s.Volume()/1000:.1f} cm3')
