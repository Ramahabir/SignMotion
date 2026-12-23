"""Draw the schematic, then run ERC and check its netlist against lib.parts()."""
import json, subprocess, sys, xml.etree.ElementTree as ET
from lib import *
data = parts()
FLAGS = [LOGIC, GND, 'VIN', 'VFUSED', 'VMID', MOTOR]
for i, n in enumerate(FLAGS, 1):
    data[f'#FLG0{i}'] = ('power:PWR_FLAG', 'PWR_FLAG', '', [n])
body, placed = [], {}
pt = lambda x, y: f'{round(1.27*x, 4)} {round(1.27*y, 4)}'
TEAL = '(color 27 110 107 1)'


def font(size=1.27, align='left', bold=False, color=''):
    return f'(effects (font (size {size} {size}) {"(bold yes)" if bold else ""} {color}) {"(justify "+align+")" if align else ""})'


def text(x, y, s, size=1.6, bold=False, color=''):
    body.append(f'(text "{s}" (exclude_from_sim no) (at {pt(x, y)} 0) {font(size, "left", bold, color)} (uuid "{uid(("t", x, y, s))}"))')


def rule(x0, y0, x1, y1, w=.25):
    body.append(f'(polyline (pts (xy {pt(x0, y0)}) (xy {pt(x1, y1)})) (stroke (width {w}) (type default) {TEAL}) (fill (type none)) (uuid "{uid((x0, y0, x1, y1))}"))')


def wire(a, b):
    if a != b:
        body.append(f'(wire (pts (xy {pt(*a)}) (xy {pt(*b)})) (stroke (width 0) (type default)) (uuid "{uid(("w", a, b))}"))')


def label(net, p, left=False):
    body.append(f'(label "{net}" (at {pt(*p)} {180 if left else 0}) {font(1.27, "right bottom" if left else "left bottom")} (uuid "{uid((net, p))}"))')


def dot(p):
    body.append(f'(junction (at {pt(*p)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(("j", p))}"))')


def place(ref, x, y, angle=0, ref_at=(3, -1), val_at=(3, 1)):
    lib, value, fp, nets = data[ref]
    pins, pos, items = symbol(lib)[1], {}, []
    assert len(pins) == len(nets), (ref, len(pins), len(nets))
    for i, (u, v, a, name, typ) in pins.items():
        dx, dy = round(u/1.27), round(v/1.27)
        for _ in range(angle//90):
            dx, dy = -dy, dx
        pos[i] = ((x+dx, y-dy), nets[i-1])
        if nets[i-1] is None:
            body.append(f'(no_connect (at {pt(x+dx, y-dy)}) (uuid "{uid(("nc", ref, i))}"))')
        items.append(f'(pin "{i}" (uuid "{uid(("pin", ref, i))}"))')
    placed[ref] = pos
    fields = ''
    for n, v, at in [('Reference', ref, ref_at), ('Value', value, val_at), ('Footprint', fp, None), ('Datasheet', '', None)]:
        p = pt(x+at[0], y+at[1]) if at else pt(x, y)
        hide = '' if at and not (n == 'Reference' and ref[0] == '#') else '(hide yes)'
        fields += f'(property "{n}" "{v}" (at {p} {angle % 180}) {hide} {font(1.27, "left", n == "Reference")})'
    real = ref[0] != '#'
    body.append(f'''(symbol (lib_id "{lib}") (at {pt(x, y)} {angle}) (unit 1) (exclude_from_sim no)
      (in_bom {"yes" if real and ref[0] != "H" else "no"}) (on_board {"yes" if real else "no"}) (dnp no) (uuid "{uid(ref)}")
      {fields} {" ".join(items)} (instances (project "{PROJECT}" (path "/{SHEET}" (reference "{ref}") (unit 1)))))''')
    return pos


def stub(ref, pin, dx=0, dy=0):
    p, net = placed[ref][pin]
    q = (p[0]+dx, p[1]+dy)
    wire(p, q)
    label(net, q, dx < 0)


def vertical(ref, x, y, angle=0, **kw):
    """Two-pin part drawn upright with a label at each end."""
    place(ref, x, y, angle, **kw)
    for p in (1, 2):
        stub(ref, p, 0, 3 if placed[ref][p][0][1] > y else -3)


def title(x, y, s):
    text(x, y, s, 2.1, True, TEAL)


text(16, 15, 'SignMotion', 4, True)
text(54, 15, 'Servo carrier for Arduino UNO R4 WiFi    SM-08B', 2.3, True, TEAL)
rule(16, 21, 313, 21, .6)
for x in (118, 210):
    rule(x, 25, x, 180)
title(16, 29, '1  Motor supply: fuse, reverse protection, soft-start switch')
place('J1', 32, 44, 0, (3, 0), (3, 2)); stub('J1', 1, -4); stub('J1', 2, -4)
for ref, x in [('F1', 48), ('D3', 70), ('C1', 88)]:
    vertical(ref, x, 44, 90 if ref == 'D3' else 0, **(dict(ref_at=(6, -1), val_at=(12, 1)) if ref == 'D3' else {}))
place('R12', 106, 41, 0, (2, -1), (2, 1)); stub('R12', 1, 0, -3)
place('D1', 106, 50, 90, (6, -1), (8, 1)); wire(placed['R12'][2][0], placed['D1'][2][0]); stub('D1', 1, 0, 3); label('MOTOR_LED', (106, 46))
place('Q1', 40, 71, 0, (5, -1), (5, 1)); place('Q2', 74, 71, 0, (5, -1), (5, 1))
for q in ('Q1', 'Q2'):
    stub(q, 1, 0, 3 if placed[q][1][0][1] > 71 else -3)
    stub(q, 5, 0, 3 if placed[q][5][0][1] > 71 else -3)
    stub(q, 4, -4)
vertical('R14', 94, 71); vertical('C4', 106, 71)
text(16, 84, 'Q1 blocks reversed input. Q2 disconnects the servos. Sources meet at VMID, gates share PGATE.', 1.4)
text(16, 88, 'C4 with R15 slows turn-on to limit the charging current of C1.', 1.4)
rule(16, 93, 113, 93)
title(16, 100, '2  Motor enable and stop button')
place('Q3', 40, 116, 0, (4, -1), (4, 1)); stub('Q3', 1, -4); stub('Q3', 2, 0, 3); stub('Q3', 3, 0, -3)
vertical('R15', 62, 116); vertical('R16', 78, 116)
place('J11', 100, 115, 0, (3, 0), (3, 2)); stub('J11', 1, -4); stub('J11', 2, -4)
text(16, 130, 'Servo power needs MOTOR_EN high AND a closed loop on J11. Opening the button', 1.4)
text(16, 134, 'cuts servo power in hardware, whatever the firmware is doing.', 1.4)
rule(16, 139, 113, 139)
title(16, 146, '3  Motor voltage monitor')
for ref, x in [('R17', 32), ('R18', 52), ('C5', 72)]:
    vertical(ref, x, 160)
text(16, 175, 'VSENSE = motor rail / 2, read on A0.', 1.4)
title(124, 29, '4  UNO R4 WiFi harness')
place('J2', 146, 48, 0, (3, 0), (3, 2))
for p in range(1, 9):
    stub('J2', p, -5)
for ref, x in [('R9', 166), ('R10', 180), ('R11', 194)]:
    vertical(ref, x, 48)
text(124, 64, '1 5V   2 SDA (A4)   3 SCL (A5)   4 D7   5 D8   6 A0   7 GND   8 GND', 1.4)
rule(122, 69, 205, 69)
title(124, 76, '5  PWM engine')
place('U1', 160, 112, 0, (4, -23), (4, -21))
for p, (q, net) in placed['U1'].items():
    if net == GND and q[0] < 160:
        stub('U1', p, -4)
for p in (23, 26, 27):
    stub('U1', p, -4)
for p in range(6, 14):
    stub('U1', p, 5)
stub('U1', 28, 0, -4)
stub('U1', 14, 0, 4)
for ref, x in [('C2', 184), ('C3', 196)]:
    vertical(ref, x, 146)
place('R13', 128, 142, 0, (2, -1), (2, 1)); stub('R13', 1, 0, -3)
place('D2', 128, 151, 90, (6, -1), (8, 1)); wire(placed['R13'][2][0], placed['D2'][2][0]); stub('D2', 1, 0, 3); label('LOGIC_LED', (128, 147))
text(124, 162, 'I2C address 0x40, 50 Hz. Outputs 8-15 unused.', 1.4)
for i, n in enumerate(FLAGS, 1):
    place(f'#FLG0{i}', 126+(i-1)*14, 172, 0, (3, 1), (0, -4)); stub(f'#FLG0{i}', 1, 0, 3)
title(216, 29, '6  Servo outputs')
text(216, 34, 'Pin 1 GND (brown)   pin 2 +5 V (red)   pin 3 signal (orange)', 1.4)
for i in range(8):
    y = 45+i*17
    text(216, y-4, f'CH{i}  {NAMES[i]}', 1.6, True, TEAL)
    r = place(f'R{i+1}', 244, y+2, 90, (-3, -3), (1, -3)); stub(f'R{i+1}', 1 if r[1][0][0] < 244 else 2, -5)
    j = place(f'J{i+3}', 290, y, 0, (3, -1), (3, 1))
    near = r[2] if r[2][0][0] > 244 else r[1]
    wire(near[0], j[3][0]); label('SIG'+str(i), (254, y+2))
    stub(f'J{i+3}', 1, -8); stub(f'J{i+3}', 2, -8)
for n in range(1, 5):
    place(f'H{n}', 20+n*16, 192)
text(118, 191, 'Start-up: logic powers from USB, outputs stay off. Firmware checks U1 and VSENSE, then raises D8 and pulls D7 low.', 1.5)
text(118, 196, 'Service: remove the DC input and USB, then wait for D1 to go dark.', 1.5)
assert set(placed) == set(data), set(data)-set(placed)
libs = '\n'.join(symbol(n)[0] for n in sorted({p[0] for p in data.values()}))
nl = '\n'
(BOARD.with_suffix('.kicad_sch') if False else Path(str(BOARD)+'.kicad_sch')).write_text(f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{SHEET}") (paper "A3")
 (title_block (title "SignMotion servo carrier") (rev "B") (company "SignMotion") (comment 1 "SM-08B  8 servos, fused input, hardware stop"))
 (lib_symbols {libs}) {nl.join(body)} (sheet_instances (path "/" (page "1"))) (embedded_fonts no))''', encoding='utf-8')
rules = dict(min_clearance=.2, min_copper_edge_clearance=.3, min_track_width=.2, min_via_diameter=.6, min_via_annular_width=.13,
             min_through_hole_diameter=.3, min_hole_clearance=.25, min_hole_to_hole=.25)
Path(str(BOARD)+'.kicad_pro').write_text(json.dumps({
    'board': {'design_settings': {'rules': rules, 'meta': {'version': 2}, 'drc_exclusions': []}},
    'meta': {'version': 1, 'filename': PROJECT+'.kicad_pro'},
    'net_settings': {'classes': [dict(clearance=.2, name='Default', track_width=.25, via_diameter=.7, via_drill=.35, wire_width=6, bus_width=12)], 'meta': {'version': 4}},
    'sheets': [[SHEET, 'Root']]}, indent=1))
sch = str(BOARD)+'.kicad_sch'
run = lambda *a: subprocess.run([CLI, 'sch', *a, sch], check=True, stdout=subprocess.DEVNULL)
run('export', 'pdf', '-o', str(ROOT/'Review'/'Schematic.pdf'))
run('erc', '--severity-all', '--output', str(ROOT/'Review'/'ERC.rpt'))
run('export', 'netlist', '--format', 'kicadxml', '--output', 'nets.xml')
nets = {}
for net in ET.parse('nets.xml').getroot().find('nets').findall('net'):
    for pin in net.findall('node'):
        ref, n = pin.attrib['ref'], int(pin.attrib['pin'])
        if ref[0] == '#':
            continue
        want = data[ref][3][n-1]
        assert want is None or net.attrib['name'].lstrip('/') == want, (ref, n, net.attrib['name'], want)
        nets[f'{ref}.{n}'] = [net.attrib['name'], pin.attrib.get('pinfunction', ''), pin.attrib.get('pintype', 'passive')]
assert len(nets) == sum(len(p[3]) for p in parts().values())
Path('nets.json').write_text(json.dumps(nets))
Path('nets.xml').unlink()
print((ROOT/'Review'/'ERC.rpt').read_text()[-900:])
