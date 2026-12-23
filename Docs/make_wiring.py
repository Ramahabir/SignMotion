"""Draw Wiring.svg, the point-to-point diagram for the build guide."""
from pathlib import Path
o = []
add = o.append
T = lambda x, y, s, z=17, c='#17302F', a='start', w=400: add(f'<text x="{x}" y="{y}" font-size="{z}" fill="{c}" text-anchor="{a}" font-weight="{w}">{s}</text>')
def box(x, y, w, h, title, sub='', fill='#FFFFFF'):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="#1B6E6B" stroke-width="2.5"/>')
    T(x+18, y+32, title, 21, '#1B6E6B', w=700)
    if sub: T(x+18, y+54, sub, 15, '#5A6B69')
def wire(points, color, width=4):
    add('<polyline points="'+' '.join(f'{x},{y}' for x, y in points)+f'" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"/>')
RED, BLK, BLU, YEL, GRN, ORG, VIO = '#C8372D', '#222222', '#2D6FC4', '#C79A12', '#3A8F4B', '#D9742B', '#7D4FB3'
T(40, 52, 'SignMotion R2 wiring', 30, '#1B6E6B', w=700)
T(40, 80, 'Unplug the adapter and USB before touching any wire.', 17, '#5A6B69')
box(40, 120, 330, 560, 'Arduino UNO R4 WiFi', 'Powered by USB-C')
box(720, 120, 330, 560, 'Servo carrier SM-08B', 'Header J2')
names = [('5V', '1  5V', RED), ('A4', '2  SDA', BLU), ('A5', '3  SCL', YEL), ('D7', '4  D7', VIO), ('D8', '5  D8', ORG), ('A0', '6  A0', GRN), ('GND', '7  GND', BLK), ('GND', '8  GND', BLK)]
for i, (a, b, c) in enumerate(names):
    y = 215+i*36
    wire([(370, y), (720, y)], c)
    T(355, y+6, a, 18, a='end', w=600); T(738, y+6, b, 18, w=600)
T(545, 200, '8 female-to-male jumpers', 15, '#5A6B69', 'middle')
T(355, 575, 'Qwiic socket (3.3 V)', 18, a='end', w=600)
box(40, 760, 330, 175, 'Face display', '2.42 in OLED, SSD1309, I2C 0x3C')
for i, (n, c) in enumerate([('GND  black', BLK), ('VCC  red, 3.3 V', RED), ('SDA  blue', BLU), ('SCL  yellow', YEL)]):
    x = 85+i*22
    wire([(x, 680), (x, 760)], c)
    add(f'<rect x="{60+i%2*150}" y="{836+i//2*36}" width="14" height="14" fill="{c}"/>'); T(82+i%2*150, 849+i//2*36, n, 16)
T(190, 726, 'Qwiic cable', 15, '#5A6B69')
for i, n in enumerate(['CH0  index', 'CH1  middle', 'CH2  ring', 'CH3  pinky', 'CH4  thumb swing', 'CH5  thumb lift', 'CH6  wrist', 'CH7  spread']):
    y = 190+i*58
    add(f'<rect x="1290" y="{y-24}" width="270" height="46" rx="8" fill="#E6F0EE" stroke="#1B6E6B" stroke-width="1.5"/>')
    T(1308, y+6, n, 18, w=600)
    for k, c in enumerate([BLK, RED, ORG]): wire([(1050, y-7+k*7), (1290, y-7+k*7)], c, 3)
T(1290, 150, 'Brown = GND, towards the board edge', 15, '#5A6B69')
T(1035, 640, 'J3 to J10', 18, a='end', w=600)
box(720, 760, 330, 175, 'Servo supply', '5 V DC, 5 A or more, regulated')
wire([(780, 680), (780, 760)], BLK, 6); wire([(830, 680), (830, 760)], RED, 6)
T(750, 668, 'J1:  1 -', 15, w=600); T(818, 668, '2 +', 15, w=600)
T(850, 742, 'DC jack pigtail', 15, '#5A6B69')
T(738, 850, 'Check polarity with a meter.', 16); T(738, 876, 'Fuse F1: 5 A mini blade.', 16)
box(1230, 760, 330, 175, 'Power button', '12 mm latching, two wires, no polarity')
wire([(1000, 680), (1000, 715), (1180, 715), (1180, 830), (1230, 830)], '#5A6B69'); wire([(1020, 680), (1020, 700), (1195, 700), (1195, 810), (1230, 810)], '#5A6B69')
T(1000, 668, 'J11', 15, w=600)
T(1248, 850, 'Pressed in: servos may run.', 16); T(1248, 876, 'Out: servo power is cut in hardware.', 16)
T(40, 985, 'The servo supply and USB share ground through J2. Never connect the servo supply to the UNO 5V pin. J2 pin 1 only feeds the driver chip.', 17, '#C8372D', w=600)
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1020" font-family="Segoe UI, Arial, sans-serif"><rect width="1600" height="1020" fill="#F7F9F8"/>{"".join(o)}</svg>'
(Path(__file__).parent/'Wiring.svg').write_text(svg, encoding='utf-8')
