"""Place, pour and route the carrier. Run with KiCad's bundled python after schematic.py."""
import heapq, json, math, random, subprocess, sys, time
import numpy as np
import pcbnew as k
from lib import *
W, H = 100, 64
F, B = k.F_Cu, k.B_Cu
mm, OX, OY = k.FromMM, 100, 65
data, netdef = parts(), json.loads(Path('nets.json').read_text())
pcb = k.BOARD()
ds = pcb.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.SetAuxOrigin(k.VECTOR2I(mm(OX), mm(OY+H)))
pos = lambda x, y: k.VECTOR2I(mm(x+OX), mm(y+OY))
size = lambda s: k.VECTOR2I(mm(s), mm(s))
nets = {}
for n in sorted({v[0] for v in netdef.values()}):
    nets[n] = k.NETINFO_ITEM(pcb, n)
    pcb.Add(nets[n])
net_of = lambda n: nets['/'+n] if '/'+n in nets else nets[n]


def text(s, x, y, h=1, w=.15, layer=k.F_SilkS):
    t = k.PCB_TEXT(pcb)
    t.SetText(s); t.SetTextSize(size(h)); t.SetTextThickness(mm(w)); t.SetPosition(pos(x, y)); t.SetLayer(layer)
    if layer == k.B_SilkS:
        t.SetMirrored(True)
    pcb.Add(t)


def line(a, b, w=.15, layer=k.F_SilkS):
    s = k.PCB_SHAPE(pcb)
    s.SetShape(k.SHAPE_T_SEGMENT); s.SetStart(pos(*a)); s.SetEnd(pos(*b)); s.SetLayer(layer); s.SetWidth(mm(w))
    pcb.Add(s)


def zone(net, layer, pts, priority=1, solid=True):
    z = k.ZONE(pcb)
    z.SetLayer(layer); z.SetNet(net_of(net)); z.SetZoneName(net); z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(.3)); z.SetMinThickness(mm(.25))
    z.SetPadConnection(k.ZONE_CONNECTION_FULL if solid else k.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(.3)); z.SetThermalReliefSpokeWidth(mm(.5))
    o = z.Outline(); o.NewOutline()
    for p in pts:
        o.Append(pos(*p))
    pcb.Add(z)
    return z


copper = []         # (net, layer or None for both, x0, y0, x1, y1)
pads, placed = {}, {}


def place(ref, x, y, rot=0, label=None, h=.8):
    lib, value, full, _ = data[ref]
    lb, fn = full.split(':')
    fp = k.FootprintLoad(str(KICAD/'footprints'/(lb+'.pretty')), fn)
    fp.SetFPIDAsString(full); fp.SetReference(ref); fp.SetValue(value)
    fp.SetPath(k.KIID_PATH(f'/{SHEET}/{uid(ref)}'))
    fp.SetPosition(pos(x, y)); fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        num = pad.GetNumber()
        net = None
        if num and ref in ('J1', 'C1'):
            pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
        if num:
            net, func, typ = netdef[f'{ref}.{num}']
            pad.SetNet(nets[net]); pad.SetPinFunction(func.rsplit('_', 1)[0]); pad.SetPinType(typ)
        b, c = pad.GetBoundingBox(), pad.GetPosition()
        box = [k.ToMM(b.GetLeft())-OX, k.ToMM(b.GetTop())-OY, k.ToMM(b.GetRight())-OX, k.ToMM(b.GetBottom())-OY]
        through = pad.GetAttribute() in (k.PAD_ATTRIB_PTH, k.PAD_ATTRIB_NPTH)
        copper.append((net, None if through else 0, *box))
        if num:
            pads.setdefault(f'{ref}.{num}', []).append((k.ToMM(c.x)-OX, k.ToMM(c.y)-OY, through))
    r = fp.Reference()
    if label:
        r.SetPosition(pos(*label)); r.SetTextSize(size(h)); r.SetTextThickness(mm(.14)); r.SetTextAngle(k.EDA_ANGLE(0, k.DEGREES_T))
    else:
        r.SetVisible(False)
    fp.Value().SetVisible(False)
    placed[ref] = fp
    pcb.Add(fp)


for a, b in zip([(2, 0), (98, 0), (100, 2), (100, 62), (98, 64), (2, 64), (0, 62), (0, 2)],
                [(98, 0), (100, 2), (100, 62), (98, 64), (2, 64), (0, 62), (0, 2), (2, 0)]):
    line(a, b, .05, k.Edge_Cuts)
for i, (x, y) in enumerate([(5, 5), (95, 5), (95, 59), (5, 59)], 1):
    place(f'H{i}', x, y)
place('J1', 6.2, 13.46, -90)
place('F1', 7, 27, 0)
place('C1', 16, 11, 0, (18.5, 4.6))
place('D3', 11.5, 38.2, 180, (11.5, 41.4))
place('Q1', 25.5, 37, -90, (20.4, 35.4))
place('Q2', 25.5, 26.6, 90, (20.6, 24.4))
place('R14', 34, 34.6, 90, (36.4, 34.6)); place('C4', 34, 28.4, 90, (36.4, 28.4)); place('R15', 34, 40.4, 90, (36.4, 40.4))
place('Q3', 27, 48, 0, (27, 45.2)); place('R16', 32.4, 48, 90, (34.9, 48)); place('J11', 13.5, 50, 0)
place('R12', 42, 28.4, 90, (44.5, 28.4)); place('D1', 42, 33.4, 90, (44.5, 33.4))
place('U1', 60, 36.8, -90, (53.4, 36.8), 1)
place('C2', 67, 38.7, 90, (67, 35.5)); place('C3', 71, 38.7, 90, (71, 35.5))
place('R13', 77, 37.5, 90, (74.6, 37.5)); place('D2', 77, 33.2, -90, (74.6, 33.2))
for i, r in enumerate(('R9', 'R10', 'R11')):
    place(r, 80.5, 43+i*3.6, 0, (77.2, 43+i*3.6))
place('R17', 73, 56, 90, (73, 59)); place('R18', 77.5, 56, 90, (77.5, 59)); place('C5', 82, 56, 90, (82, 59))
place('J2', 95, 32.5, 0)
for i in range(8):
    x = 88-8*i
    place(f'J{i+3}', x, 10.92); place(f'R{i+1}', x, 22.6, 90, (x+2.4, 22.6))
    text(f'CH{i}', x, 3.2, 1.25, .22); text(NAMES[i], x, 6, .84, .14)
    text(f'J{i+3}', x, 18.7, .8, .13)
assert set(placed) == set(data)

POWER = {
    'VIN': [(1, 16.6), (9, 16.6), (9, 24.4), (10.4, 24.4), (10.4, 32.6), (3, 32.6), (3, 24.4), (1, 24)],
    'VFUSED': [(14.4, 24.4), (19.2, 24.4), (19.2, 37.6), (30, 37.6), (30, 42.8), (12.6, 42.8), (12.6, 36), (14.4, 36)],
    'VMID': [(20.8, 28), (26.6, 28), (26.6, 30.6), (30, 30.6), (30, 36), (24.3, 36), (24.3, 33), (20.8, 33)],
    MOTOR: [(12.4, 8.6), (24, .8), (90.6, .8), (90.6, 9.3), (91.4, 9.3), (91.4, 14.7), (29.6, 14.7), (29.6, 26), (21.4, 26), (21.4, 14.7), (12.4, 14.7)]}

# ---- two-layer grid router ----------------------------------------------
G = .1
NX, NY = int(W/G)+1, int(H/G)+1
CLR, VIA, DRILL = .21, .7, .35


def inside(poly):
    ys, xs = np.mgrid[0:NY, 0:NX]*G
    hit = np.zeros((NY, NX), bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:]+poly[:1]):
        if y0 == y1:
            continue
        c = (ys >= min(y0, y1)) & (ys < max(y0, y1))
        hit ^= c & (xs < x0+(ys-y0)*(x1-x0)/(y1-y0))
    return hit


AREA = {n: inside(p) for n, p in POWER.items()}


def grow(a, n):
    for _ in range(n):
        b = a.copy(); b[1:] |= a[:-1]; b[:-1] |= a[1:]; b[:, 1:] |= a[:, :-1]; b[:, :-1] |= a[:, 1:]; a = b
    return a


GROWN = {n: grow(a, 4) for n, a in AREA.items()}


def paint(m, x0, y0, x1, y1, r):
    a, b = max(0, math.ceil((y0-r)/G)), min(NY-1, math.floor((y1+r)/G))
    c, d = max(0, math.ceil((x0-r)/G)), min(NX-1, math.floor((x1+r)/G))
    m[a:b+1, c:d+1] = True


def masks(net, w, extra):
    block = np.zeros((2, NY, NX), bool)
    via = np.zeros((NY, NX), bool)
    e = int((.35+w/2)/G)
    block[:, :e] = block[:, -e:] = True; block[:, :, :e] = block[:, :, -e:] = True
    e = int((.35+VIA/2)/G)+1
    via[:e] = via[-e:] = True; via[:, :e] = via[:, -e:] = True
    for n, layer, *box in copper+extra:
        for L in ((0, 1) if layer is None else (layer,)):
            if n != net:
                paint(block[L], *box, CLR+w/2+1e-6)
                paint(via, *box, CLR+VIA/2+1e-6)
        if n == net and layer is None:
            paint(via, *box, .3)
        elif n == net:
            paint(via, *box, VIA/2)                 # keep vias out of SMD pads
    for n, a in GROWN.items():
        if n != net.lstrip('/'):
            block[0] |= a; via |= a
    return block, via


def search(net, w, starts, goals, extra):
    block, via = masks(net, w, extra)
    goal = np.zeros((2, NY, NX), bool)
    for L, y, x in goals:
        goal[L, y, x] = True; block[L, y, x] = False
    gy = [g[1] for g in goals]; gx = [g[2] for g in goals]
    bx = (min(gx), max(gx), min(gy), max(gy))
    h = lambda y, x: max(bx[0]-x, x-bx[1], 0)+max(bx[2]-y, y-bx[3], 0)
    best, heap, came = {}, [], {}
    for s in starts:
        best[s] = 0; heapq.heappush(heap, (h(s[1], s[2])*.8, 0, s, 8))
    while heap:
        f, g, s, d = heapq.heappop(heap)
        if g > best.get(s, 1e9):
            continue
        L, y, x = s
        if goal[L, y, x]:
            path = [s]
            while s in came:
                s = came[s]; path.append(s)
            return path[::-1]
        for i, (dy, dx) in enumerate(((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1))):
            yy, xx = y+dy, x+dx
            if not (0 <= yy < NY and 0 <= xx < NX) or block[L, yy, xx]:
                continue
            turnc = 0 if d in (i, 8) else .6*min(abs(d-i), 8-abs(d-i))**2
            ng = g+(1.414 if i % 2 else 1)*(1.0 if L == 0 else 1.5)+turnc
            t = (L, yy, xx)
            if ng < best.get(t, 1e9):
                best[t] = ng; came[t] = s; heapq.heappush(heap, (ng+h(yy, xx)*.8, ng, t, i))
        if not via[y, x]:
            t = (1-L, y, x)
            if not block[t] and g+14 < best.get(t, 1e9):
                best[t] = g+14; came[t] = s; heapq.heappush(heap, (g+14+h(y, x)*.8, g+14, t, 8))
    return None


def cell(p, L=0):
    return (L, round(p[1]/G), round(p[0]/G))


def pad_cells(key):
    out = []
    for x, y, th in pads[key]:
        out.append((cell((x, y)), (x, y)))
        if th:
            out.append((cell((x, y), 1), (x, y)))
    return out


by_net = {}
for key, (n, *_) in netdef.items():
    if not n.startswith('unconnected'):
        by_net.setdefault(n, []).append(key)
WIDTH = {'/'+LOGIC: .4, '/MOTOR_LED': .3, '/LOGIC_LED': .3}


def tasks():
    """Pads that pours do not already join. GND pads each drop to the back plane."""
    jobs = []
    for n, keys in by_net.items():
        short = n.lstrip('/')
        if short == GND:
            jobs += [(n, [q]) for q in keys if not pads[q][0][2]]
        elif short in POWER:
            out = [q for q in keys if not any(AREA[short][round(y/G), round(x/G)] for x, y, _ in pads[q])]
            jobs += [(n, [q]) for q in out]
        elif len(keys) > 1:
            jobs.append((n, keys))
    return jobs


def span(keys):
    p = [pads[q][0] for q in keys]
    return max(a[0] for a in p)-min(a[0] for a in p)+max(a[1] for a in p)-min(a[1] for a in p)


def route_all(order):
    extra, result = [], []
    ends = [(x, y) for v in pads.values() for x, y, _ in v]
    for n, keys in order:
        short = n.lstrip('/')
        w = WIDTH.get(n, .3 if short in (GND, MOTOR, 'VMID') else .25)
        exact = {c: p for q in keys for c, p in pad_cells(q)}
        if short in POWER:
            ys, xs = np.nonzero(grow(~AREA[short], 5) == 0)
            goals = [(0, int(y), int(x)) for y, x in zip(ys, xs)]
            groups = [[c for c, _ in pad_cells(keys[0])], goals]
        elif short == GND:
            groups = [[c for c, _ in pad_cells(keys[0])], None]
        else:
            groups = [[c for c, _ in pad_cells(q)] for q in sorted(keys, key=lambda q: pads[q][0][0])]
        tree = list(groups[0])
        for g in groups[1:]:
            if g is None:                           # nearest legal via cell on the back
                _, via = masks(n, w, extra)
                y0, x0 = tree[0][1:]
                ys, xs = np.nonzero(~via[max(0, y0-40):y0+41, max(0, x0-40):x0+41])
                g = [(1, int(y)+max(0, y0-40), int(x)+max(0, x0-40)) for y, x in zip(ys, xs)]
                if not g:
                    return None, (n, keys)
            p = search(n, w, tree, g, extra)
            if p is None:
                return None, (n, keys)
            tree += p
            pts = [exact.get(c, (c[2]*G, c[1]*G)) for c in p]
            i = 0
            while i < len(p)-1:
                if p[i][0] != p[i+1][0]:
                    x, y = pts[i]
                    result.append(('via', n, x, y)); extra.append((n, None, x-VIA/2, y-VIA/2, x+VIA/2, y+VIA/2)); i += 1; continue
                j = i+1
                d = (p[j][1]-p[i][1], p[j][2]-p[i][2])
                while j+1 < len(p) and p[j+1][0] == p[i][0] and (p[j+1][1]-p[j][1], p[j+1][2]-p[j][2]) == d and p[j] not in exact:
                    j += 1
                result.append(('seg', n, p[i][0], w, pts[i], pts[j]))
                for q in range(i, j+1, 2):
                    x, y = pts[q] if q in (i, j) else (p[q][2]*G, p[q][1]*G)
                    extra.append((n, p[i][0], x-w/2, y-w/2, x+w/2, y+w/2))
                extra.append((n, p[i][0], pts[j][0]-w/2, pts[j][1]-w/2, pts[j][0]+w/2, pts[j][1]+w/2))
                i = j
    return result, None


jobs = sorted(tasks(), key=lambda j: (j[0].lstrip('/') != GND or j[1][0][0] != 'U', span(j[1])))
t0 = time.time()
for attempt in range(12):
    result, stuck = route_all(jobs)
    if result:
        break
    print('retry, blocked:', stuck, f'{time.time()-t0:.0f}s', flush=True)
    jobs.remove(stuck); jobs.insert(0, stuck)
    if time.time()-t0 > 200:
        break
assert result, 'unrouted'
for r in result:
    if r[0] == 'via':
        v = k.PCB_VIA(pcb)
        v.SetPosition(pos(r[2], r[3])); v.SetWidth(mm(VIA)); v.SetDrill(mm(DRILL)); v.SetLayerPair(F, B); v.SetNet(nets[r[1]])
        pcb.Add(v)
    elif r[4] != r[5]:
        t = k.PCB_TRACK(pcb)
        t.SetStart(pos(*r[4])); t.SetEnd(pos(*r[5])); t.SetWidth(mm(r[3])); t.SetLayer((F, B)[r[2]]); t.SetNet(nets[r[1]])
        pcb.Add(t)
print(f'routed {len(result)} items in {time.time()-t0:.0f}s, attempt {attempt+1}')
for n, p in POWER.items():
    zone(n, F, p, 2)
edge = [(.5, .5), (W-.5, .5), (W-.5, H-.5), (.5, H-.5)]
zone(GND, B, edge, 0, solid=False)
zone(GND, F, edge, 0, solid=False)

# ---- silkscreen ----------------------------------------------------------
for s, y in [('GND', 10.92), ('+5V', 13.46), ('SIG', 16)]:
    text(s, 94.6, y, 1, .17)
for s, i in [('5V', 0), ('SDA', 1), ('SCL', 2), ('D7', 3), ('D8', 4), ('A0', 5), ('GND', 6), ('GND', 7)]:
    text(s, 91, 32.5+2.54*i, .9, .15)
text('UNO R4', 95, 29.8, .9, .15)
text('-', 12.5, 13.4, 1.1, .22); text('+', 12.5, 18.5, 1.1, .22)
text('5V IN', 6.2, 23.4, .9, .16)
text('F1  5A', 12, 33.9, .9, .15)
text('STOP', 14.8, 55.6, 1.1, .18); text('J11', 20.6, 50, .8, .13)
text('SERVO', 48.9, 33.4, .8, .14); text('LOGIC', 81, 33.2, .8, .14)
text('SignMotion', 52, 48.6, 2.5, .4); text('SERVO CARRIER   SM-08B', 52, 53, 1, .16)
text('PCA9685  0x40', 60, 42.8, .9, .15)
line((26.5, 1.6), (26.5, 6.6)); line((24, 57.4), (68, 57.4), .2)
text('Opening STOP cuts servo power', 46, 60, 1, .16)
text('SignMotion  /  SM-08B', 50, 30, 2.2, .34, k.B_SilkS)
text('5 V DC only. Fuse 5 A. Never feed servos from the UNO.', 50, 36, 1.1, .17, k.B_SilkS)
k.ZONE_FILLER(pcb).Fill(pcb.Zones())
out = str(BOARD)+'.kicad_pcb'
k.SaveBoard(out, pcb)
subprocess.run([CLI, 'pcb', 'drc', '--severity-all', '--schematic-parity', '--output', str(ROOT/'Review'/'DRC.rpt'), out], stdout=subprocess.DEVNULL)
rep = (ROOT/'Review'/'DRC.rpt').read_text()
print(rep[:3500])
