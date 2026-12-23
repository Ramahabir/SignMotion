# SignMotion R2

An eight-servo robotic hand that teaches ASL fingerspelling at your pace, with a small face that reacts to how you feel.

![SignMotion, rendered from the CAD model](Docs/images/cover.png)

*Rendered from the CAD model. Not a photo.*

> **Status: complete design, not yet built.** The files pass the digital checks listed below. No physical unit has been printed, wired or tested yet, and the handshapes have not been reviewed by a Deaf ASL signer.

## What it does

- Shows A, B, I, L, S, U, V, W, Y, the digits 4 and 5, and the I-love-you sign.
- Shows approximations of C, D, F and O, marked as such in the app.
- Runs its own WiFi network and web app. No internet, account or cloud service.
- Asks how each letter felt. *Hard* slows down and repeats, *Easy* speeds up and celebrates, and the least comfortable letters return first.
- Shows eight expressions on an OLED face, waves, and turns its wrist 20 degrees each way.

It is a practice tool for handshapes. It is not an interpreter: ASL also uses movement, two hands, space and facial grammar.

## Where things are

| Folder | Contents |
|---|---|
| [Docs/Build-guide.md](Docs/Build-guide.md) | Print, solder, wire, assemble, calibrate and test |
| [Mechanical](Mechanical) | CAD source, custom parts as [STEP](Mechanical/STEP) and [STL](Mechanical/STL), print plates and sliced files |
| [Mechanical/Fusion](Mechanical/Fusion) | Assembled Autodesk Fusion file with joints (`.f3d`), STEP assembly, and the scripts that make them |
| [Electronics](Electronics) | [KiCad project](Electronics/KiCad), schematic [PDF](Electronics/Review/Schematic.pdf) and [SVG](Electronics/Review/Schematic.svg), Gerbers, assembly files, ERC and DRC reports |
| [Firmware](Firmware) | Arduino sketch and tests |
| [Procurement/SignMotion-R2-BOM.xlsx](Procurement/SignMotion-R2-BOM.xlsx) | Full bill of materials: parts, prices in rupiah (listed or estimated), printed parts and tools |

## Schematic and PCB

Screenshots of the project files open in KiCad 10. The board is the SM-08B servo carrier.

**Schematic Editor** (zoomable copy exported from KiCad: [SVG](Electronics/Review/Schematic.svg), [PDF](Electronics/Review/Schematic.pdf))

![Schematic in KiCad Schematic Editor](Electronics/Screenshots/kicad-schematic-editor.jpg)

**PCB Editor** (copper layers exported from KiCad: [front](Electronics/Review/pcb-front.svg), [back](Electronics/Review/pcb-back.svg))

![Board layout in KiCad PCB Editor](Electronics/Screenshots/kicad-pcb-editor.jpg)

**3D Viewer**

![Board in KiCad 3D Viewer](Electronics/Screenshots/kicad-3d-viewer.jpg)

## Wiring

Point-to-point wiring between the boards, drawn by [make_wiring.py](Docs/make_wiring.py). The KiCad schematic above is the reference for the carrier circuit.

![Wiring diagram](Docs/images/wiring.png)

Vector version: [Wiring.svg](Docs/Wiring.svg)

## CAD

The assembly in Autodesk Fusion, at rest and with some joints moved. It has 27 joints and 8 motion links.

| At rest | Joints moved |
|---|---|
| ![Fusion assembly at rest](Mechanical/Fusion/Screenshots/fusion-rest.png) | ![Fusion assembly with joints moved](Mechanical/Fusion/Screenshots/fusion-joints-moved.png) |

## Digital checks

| Check | Result |
|---|---|
| Printed parts | 30 valid, watertight solids |
| Collision check | 422 positions, 0 overlaps between parts |
| Slicing for Bambu Lab P1S | 8 plates, no warnings, 22.1 hours, 671 g PETG |
| Schematic rules | 0 errors, 0 warnings |
| Board rules | 0 violations, 0 unconnected pads, matches the schematic |
| Firmware logic | 9 test groups pass, including all 225 letter pairs |
| Web app in a browser | 4 cases pass, phone and desktop |
| Compile for UNO R4 WiFi | 40 % flash, 45 % RAM |

The collision check uses ideal rigid parts. It does not cover cords, wires, screw heads, print tolerance, friction or strength.

## Rebuild from source

```text
Mechanical   python build.py          STL, STEP, plates and assembly (CadQuery 2.8)
             python validate.py       collision check
Electronics  generator/schematic.py, then board.py with KiCad's Python, then fabricate.py
Firmware     python make_shapes.py    handshape table from Mechanical/shapes.json
             zig c++ -std=c++17 tests/state.cpp -o state && ./state
```

## License

Copyright (c) 2026 Rama Habir.

| Applies to | License |
|---|---|
| Source code: everything in `Firmware`, and all `.py` files in the other folders | [MIT](LICENSE) |
| Hardware design and documentation: everything else in `Electronics`, `Mechanical`, `Docs` and `Procurement` | [CERN-OHL-P v2](LICENSE-HARDWARE) |

Symbols, footprints and 3D models from the KiCad libraries keep the [KiCad library license](https://www.kicad.org/libraries/license/). Product names and trademarks belong to their owners.
