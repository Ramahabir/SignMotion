# Build guide

Allow a weekend plus about 22 hours of printing. You need basic soldering and a multimeter. All parts and quantities are in the [BOM](../Procurement/SignMotion-R2-BOM.xlsx). Printed parts are also listed in [print-list.csv](../Mechanical/print-list.csv) and carrier board parts in [SM-08B-BOM.csv](../Electronics/Fabrication/SM-08B-BOM.csv).

![Exploded view](images/exploded.png)

## Safety

- Work with the adapter **and** USB unplugged. Wait until the amber LED D1 is dark.
- Pop the power button **out** before reaching into the hand. This cuts servo power without relying on software.
- Wear eye protection when cutting steel rod.
- Carry the robot by its base. The hand rests in its bearing and can lift out.
- Supervise children. Finger joints can pinch.

## 1. Print

Use PETG, a 0.4 mm nozzle and 0.20 mm layers. The files in `Mechanical/Sliced_P1S_PETG` were sliced for a Bambu Lab P1S with a generic PETG profile and a textured plate. For another printer, slice the STL files in `Mechanical/Plates`.

| Plate | Walls | Infill | Supports | Time |
|---|---|---|---|---|
| 00 Fit test | 3 | 15 % | No | 0.6 h |
| 01 Base | 3 | 15 % | No | 3.7 h |
| 02 Wrist | 4 | 25 % | No | 3.5 h |
| 03 Chassis | 4 | 20 % | Tree | 2.9 h |
| 04 Palm cover | 3 | 15 % | Tree | 1.4 h |
| 05 Digits | 4 | 25 % | No | 4.0 h |
| 06 Shell and face | 3 | 15 % | Tree | 3.6 h |
| 07 Hood | 3 | 15 % | No | 2.4 h |

**Print plate 00 first and stop.** Check that:

1. The 6808 bearing presses in by hand.
2. An MG90S drops into the rectangular pocket and its ears line up with the two holes.
3. A 2 mm rod turns freely in the hinge hole (the fourth small hole from the end with the smallest hole).

If something is tight, change your printer's hole compensation and repeat before printing the rest.

Clean the parts: run a 2.2 mm bit through the hinge holes, a 1.9 mm bit through the cord holes, and pass a wire through every cord path.

## 2. Build the carrier board

![Carrier board in the KiCad 3D viewer](../Electronics/Screenshots/kicad-3d-viewer.jpg)

1. Order `Electronics/Fabrication/SM-08B-gerbers.zip`: 2 layers, 1.6 mm, 1 oz copper. For factory assembly also upload the BOM and CPL files, and check part rotation in the preview.
2. If you solder by hand, start with U1, then Q1 to Q3, the 0805 parts, D3, and the tall parts last. The dot on U1 marks pin 1.
3. Inspect U1 for solder bridges.
4. Fit the 5 A fuse.

Measure with nothing connected:

| Test | Expected |
|---|---|
| Resistance, J1 pin 1 to pin 2 | Not a short |
| Resistance, any servo +5V pin to GND | Rises as C1 charges, not a short |
| Resistance, J2 pin 1 to pin 7 | Not a short |

## 3. Prepare the display

Many 2.42 inch modules ship in SPI mode. Follow the seller's drawing to select **I2C** (often two resistors to move) and address **0x3C**. The module must accept 3.3 V, because the Qwiic socket supplies 3.3 V.

## 4. Wire the electronics on the bench

![Wiring](images/wiring.png)

Do not connect any servo yet.

1. Check the adapter plug with a meter: 4.9 to 5.3 V. Find which pigtail wire is negative and put it in **J1 pin 1 (-)**, the positive in **pin 2 (+)**.
2. Connect the button to J11, the eight jumpers to J2, and the display to the Qwiic socket.
3. Open `Firmware/SignMotion_R2/SignMotion_R2.ino` in the Arduino IDE. Install the *Arduino UNO R4 Boards* package, choose *Arduino UNO R4 WiFi*, then upload. No other library is needed.
4. Open the Serial Monitor at 115200 baud with a newline ending. You should see `SignMotion ready` and a sleeping face.
5. Send `CAL 0` with the button out. It must answer that there is no servo power.
6. Press the button in and send `CAL 0` again. D1 lights. Pop the button out: D1 goes dark and the face looks worried. Send `OFF`.

Do not continue until step 6 works. It proves that the stop button works.

## 5. Centre the servos

Do this for all eight servos, one at a time, **before** fitting any horn.

1. Label the servos 0 to 7 and plug servo *n* into channel CH*n*. The brown wire goes to GND, nearest the board edge.
2. Send `CAL n`. The servo moves to its 1500 microsecond centre. Send `OFF`.

## 6. Assemble the wrist

1. Screw servo 6 into the cradle P02 from above with M2 x 12 screws and nuts, shaft up.
2. Press the bearing into the socket P03.
3. Stack base, cradle and socket. Fit four M3 x 50 screws from below with nuts in the top recesses. The screw tips must stay below the top of the socket, or the rotor will scrape.
4. Fit a straight double horn on servo 6, parallel to the front edge of the base, and secure it with the horn screw. Trim it to 26 mm if needed.
5. Screw standoffs to the base with M3 x 8 screws, then add the six feet. Keep the feet clear of the screw heads.

## 7. Assemble the hand

Work on the bench, not on the base.

1. Drop four M3 nuts into the traps in the chassis P05. Bolt the rotor P04 under it with M3 x 16 screws from below.
2. Fit servos 0 to 3 from the palm side with M2 x 12 screws and nuts, then servo 4 in the thumb corner the same way.
3. Fit servo 7 from the back with two M2 x 10 screws.
4. Screw a trimmed double horn to each drum P08, to the crank P09 and to the yoke P13 with 1.6 x 6 screws.
5. Cut eight hinge pins of 19 mm. Join each knuckle K to its proximal part F and tip D. Lock the pin ends with a tiny amount of gel glue, and keep glue out of the hinge. Each finger must fall under its own weight.

| Finger | Knuckle | Proximal | Tip | Servo |
|---|---|---|---|---|
| Index | K1 | F45 | D43 | 0 |
| Middle | K2 | F50 | D46 | 1 |
| Ring | K3 | F46 | D43 | 2 |
| Pinky | K4 | F37 | D35 | 3 |

6. **Elastic (back of the finger).** Knot it behind a bead in the pocket on the knuckle, thread it through both joints, pull it just snug, and knot it in the fingertip pocket.
7. **Cord (palm side).** Knot it in the fingertip pocket, thread it down through both joints and out of the knuckle. Leave 150 mm.
8. Place the knuckles on the chassis. Connect the links with M2 screws that still let them turn:
   - index link P10: crank top to index tail
   - ring link P11: crank bottom to ring tail
   - pinky link P12: ring tail to pinky tail, with its thick end at the pinky
   - use M2 x 10 at the ring and pinky tails and M2 x 6 elsewhere
9. Fit the crank on servo 7 with the fingers parallel.
10. Lead each cord down to its drum, through the hole, and knot it. Fit the drums on servos 0 to 3 near the open end of travel, with the cord just taut.
11. Close the palm cover P06 with four M3 x 16 screws. Add the five M2.5 x 25 screws: four are the finger pivots, the fifth stops the middle knuckle from turning. The other three knuckles must swing freely.
12. Fit the yoke on servo 4 through the round opening. Fit servo 5 in the yoke with M2 x 6 screws, glue the cap P18 over it, and fit the thumb P14 on its horn.
13. Move every joint by hand through its travel. Nothing may rub. Trim screw tips if they touch.

## 8. Final assembly

1. Fix the display behind the window of the face P15 with the two clamps, foam tape and four M2 x 6 screws. Screw the face to the base with two M3 x 12.
2. Mount the UNO and the carrier on the standoffs with M3 x 6 screws and nylon washers.
3. Lower the hand into the bearing so that the slot in the rotor drops over the wrist horn.
4. Run servo leads down through the slots in the rotor. Leave a loose loop so the wrist can turn 20 degrees both ways. Add cable ties at the base slots.
5. Fit the button in the hood P17, then close the hood and the back shell P07 with M3 x 12 screws.

## 9. Calibrate

In the Serial Monitor, set a WiFi key of 12 to 32 letters or digits with `WIFI yourkey`, then press reset. Join the network *SignMotion* and open `http://192.168.4.1`. Go to **Calibration**.

For each axis: select it, jog in small steps, mark the start, jog to the other end, mark the end, save. **Stop before the joint binds or the servo hums.**

| Axis | Start | End |
|---|---|---|
| 0 to 3 fingers | Straight, cord just taut | Both joints near 83 degrees |
| 4 thumb swing | Thumb points straight out from the hand | Thumb points 70 degrees past vertical, across the palm |
| 5 thumb lift | Thumb flat, parallel to the palm | Thumb tip lifted 62 degrees away from the palm |
| 6 wrist | 20 degrees to one side | 20 degrees to the other |
| 7 spread | Fingers parallel | Index 12 degrees outward |

Keep the fingers **open** and the thumb pointing **out** while you calibrate axes 4 and 5. Axis 4 with a closed fist can jam the thumb.

The wrist ends must sit evenly around 1500 microseconds, within 25. If they do not, move the horn by one spline tooth.

Then open **bench travel** for each axis and move slowly through 0, 25, 50, 75 and 100 percent.

## 10. First run

1. Press **Start hand**. The thumb lifts first, then the other joints join one by one until the hand is open.
2. Play `B`, then `5`, then `L`. Then `A`, and last `S`, which needs the most thumb clearance.
3. Watch the thumb. It must lift, cross and settle, in that order.

### Test record

Fill this in. These numbers belong on the project page.

| Test | Target | Measured |
|---|---|---|
| Servo rail while playing `WOW` | Above 4.7 V | |
| Stop button to no motion | Immediate | |
| Unplug WiFi client while moving | Off within 5 s | |
| Position after 100 cycles of `BS` | No visible drift | |
| Servo temperature after 15 minutes | Warm, not hot | |
| Letters recognised by ASL signers | Record per letter | |

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| "No servo power" | Button is out, fuse blown, adapter unplugged or sagging under 4.2 V |
| "Servo driver not answering" | J2 jumpers, SDA and SCL swapped, U1 solder joints |
| Display dark, hand works | Module still in SPI mode, wrong address, Qwiic cable |
| Fuse blows or voltage drops | A joint is binding, or cords are too tight. Do not fit a larger fuse |
| Finger does not open fully | Elastic too loose, hinge too tight |
| Tip curls before the base joint | Normal to a degree. Friction decides, so free the base hinge |
| WiFi network missing | Set the key over USB and press reset |
