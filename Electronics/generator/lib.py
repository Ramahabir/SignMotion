"""Parts table and symbol access for the SignMotion servo carrier, Rev B."""
import re, uuid
from pathlib import Path
from functools import lru_cache
KICAD = Path('C:/Program Files/KiCad/10.0/share/kicad')
CLI = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT/'KiCad'/'SignMotion-R2'
PROJECT = BOARD.name
uid = lambda key: str(uuid.uuid5(uuid.NAMESPACE_URL, 'signmotion/carrier/RevB/'+str(key)))
SHEET = uid('sheet')


@lru_cache(maxsize=None)
def symbol(name):
    library, part = name.split(':')
    text = (KICAD/'symbols'/(library+'.kicad_sym')).read_text(encoding='utf-8')
    marker = '\t(symbol "'+part+'"'
    start = text.index(marker)
    data = text[start:text.index('\n\t)', start)+3]
    pins = {}
    for m in re.findall(r'\(pin ([^()]+)\s*\(at ([^ ]+) ([^ ]+) (\d+)\).*?\(name "([^"]*)".*?\(number "([^"]+)"', data, re.DOTALL):
        typ, x, y, angle, label, number = m
        pins[int(number)] = (float(x), float(y), int(angle), label, typ.rstrip())
    return data.replace(marker, '\t(symbol "'+name+'"', 1), pins


R, C, LED = ('Resistor_SMD:R_0805_2012Metric', 'Capacitor_SMD:C_0805_2012Metric', 'LED_SMD:LED_0805_2012Metric')
HEAD = 'Connector_PinHeader_2.54mm:PinHeader_1x0{}_P2.54mm_Vertical'
LOGIC, MOTOR, GND = '+5V_LOGIC', '+5V_MOTOR', 'GND'
NAMES = ['INDEX', 'MIDDLE', 'RING', 'PINKY', 'SWING', 'LIFT', 'WRIST', 'SPREAD']


def parts():
    chip = [GND]*5+['PWM'+str(i) for i in range(8)]+[GND]+[None]*8+['OE_N', GND, GND, 'SCL', 'SDA', LOGIC]
    r = lambda v, a, b: ('Device:R', v, R, [a, b])
    c = lambda v, a, b: ('Device:C', v, C, [a, b])
    fet = 'Transistor_FET:IRF7404'
    p = {
        'U1': ('Driver_LED:PCA9685PW', 'PCA9685PW', 'Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm', chip),
        'J1': ('Connector_Generic:Conn_01x02', '5V DC IN', 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal', [GND, 'VIN']),
        'J2': ('Connector_Generic:Conn_01x08', 'UNO R4 WiFi', HEAD.format(8), [LOGIC, 'SDA', 'SCL', 'OE_N', 'MOTOR_EN', 'VSENSE', GND, GND]),
        'J11': ('Connector_Generic:Conn_01x02', 'STOP (NC)', 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical', ['STOP', GND]),
        'F1': ('Device:Fuse', '5A mini blade', 'Fuse:Fuseholder_Blade_Mini_Keystone_3568', ['VIN', 'VFUSED']),
        'D3': ('Device:D_TVS', 'SMBJ5.0CA', 'Diode_SMD:D_SMB', ['VFUSED', GND]),
        'Q1': (fet, 'DMP2022LSS-13', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', ['VMID']*3+['PGATE']+['VFUSED']*4),
        'Q2': (fet, 'DMP2022LSS-13', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', ['VMID']*3+['PGATE']+[MOTOR]*4),
        'Q3': ('Transistor_FET:Q_NMOS_GSD', '2N7002', 'Package_TO_SOT_SMD:SOT-23', ['MOTOR_EN', 'STOP', 'NDRAIN']),
        'C1': ('Device:C_Polarized', '1000u / 16V', 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm', [MOTOR, GND]),
        'C2': c('100n', LOGIC, GND), 'C3': c('10u', LOGIC, GND), 'C4': c('100n', 'PGATE', MOTOR), 'C5': c('100n', 'VSENSE', GND),
        'R9': r('4k7', 'SDA', LOGIC), 'R10': r('4k7', 'SCL', LOGIC), 'R11': r('10k', 'OE_N', LOGIC),
        'R12': r('1k', MOTOR, 'MOTOR_LED'), 'R13': r('1k', LOGIC, 'LOGIC_LED'),
        'R14': r('47k', 'PGATE', 'VMID'), 'R15': r('10k', 'PGATE', 'NDRAIN'), 'R16': r('100k', 'MOTOR_EN', GND),
        'R17': r('10k', MOTOR, 'VSENSE'), 'R18': r('10k', 'VSENSE', GND),
        'D1': ('Device:LED', 'Amber', LED, [GND, 'MOTOR_LED']), 'D2': ('Device:LED', 'Green', LED, [GND, 'LOGIC_LED']),
    }
    for n in range(8):
        p[f'J{n+3}'] = ('Connector_Generic:Conn_01x03', NAMES[n], HEAD.format(3), [GND, MOTOR, 'SIG'+str(n)])
        p[f'R{n+1}'] = r('220', 'PWM'+str(n), 'SIG'+str(n))
    for n in range(1, 5):
        p['H'+str(n)] = ('Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', [])
    return p
