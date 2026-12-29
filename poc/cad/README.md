# DataCool tabletop model: servers cooled by boiling

Two printed parts, one USB cable, no liquid. All sizes in mm. Whole model: 240 x 110 x 118.

> **POWER LIMIT. Read this before you write the firmware.**
> Everything runs from one USB cable through the Uno's 500 mA fuse. 20 LEDs at full white would need about 1200 mA.
> The firmware must cap the LEDs before the first `show()`:
> The program in `poc/arduino/datacool/datacool.ino` already does this: `LED_LIMIT_MA = 250`. It needs no libraries.
> Also set both displays to low brightness. Use a USB port or charger that gives at least 500 mA.

![model](renders/assembly.png)

## What you see

- Left: the boiling tank. 4 server blades with red chips. LEDs behind a thin white wall make glowing dots. Let them run upward: these are the bubbles. The copper coil sits on top.
- Middle: two clear tubes. Red takes heat out. Blue comes back.
- Right: the outdoor cooler.
- Front: two displays, "Chip" and "Water". Add the words with stickers.

## Printed parts

| File in `stl/` | Colour | Size as printed | Grams if solid |
|---|---|---|---|
| `Base_shell.stl` | grey | 240 x 110 x 40 | 139 |
| `Scene.stl` | white | 224 x 45 x 83 | 208 |

The files already lie the right way. No supports. PLA, 0.4 nozzle, 0.2 layers. Your slicer will show less weight with infill.
`Base_shell` prints with the deck on the bed. `Scene` prints upright.
Longest bridges: 36 mm in the tank roof, 30 mm over the display windows. The front wall is 1.2 mm thick next to the displays, to make room for the plugs. The light wall is 0.9 mm thick. Behind each bubble dot is a round thin spot, 8 mm wide, where 0.45 mm is left. The front is smooth.

**Slicer check for the thin spots.** 0.45 mm is one line with a 0.4 nozzle. Bambu Studio may drop it.
1. In the print settings, look for the wall generator. Use `Arachne`, or use `Classic` and turn on `Detect thin wall`. ([Bambu wiki](https://wiki.bambulab.com/en/software/bambu-studio/wall-generator). I only saw a search summary of that page, so the menu names may differ.)
2. Slice, then look at the layers through the 12 spots. There must be one unbroken line across each spot. If there is a hole, try the other setting, or raise `SPOT_WALL` to 0.5.
3. Want to test the light first? Print one standing 20 x 20 square 0.45 thick and one 0.9 thick. Hold them in front of an LED.

Colour the 8 raised squares (10 x 10) with a red marker, paint or stickers.

## Things to buy

| Item | Amount |
|---|---|
| Arduino Uno R3 and USB cable | 1 |
| TM1637 display, 0.36 inch, 3642BS face 30 x 14, board 42 x 23, side pins | 2 (a 6-pack leaves 4 spare) |
| WS2812B strip, 60 LEDs/m, 10 mm wide, IP30 (no silicone) | 20 LEDs = 333 mm, in 5 pieces of 4 |
| Clear tube, 16 outside, 12 inside | 2 pieces of **79 mm** |
| Soft copper-coloured craft wire, 3 mm | **300 mm**, only for the coil |
| Jumper wires, 30 cm | 7 male-female, 1 female-female, 3 with a male end for the LEDs |
| Thin wire, AWG 28 | 12 links, about 0.95 m in total |
| 330 ohm resistor | 1 |
| Tape, a few dabs of hot glue | |

## Wiring

All wires with length are in `wiring.csv`. 24 wire pieces, 29 solder joints. Display wires only plug in.

**Display pins:** the order of CLK, DIO, VCC and GND in the drawing is a guess (GND on top). Read the names printed on your board and follow those. Swapped VCC and GND can kill the display.

| From | To |
|---|---|
| D2, D3 | left display CLK, DIO |
| IOREF, GND next to D13 | left display VCC, GND |
| D4, D5 | right display CLK, DIO |
| ICSP pin 2 (5V), GND | right display VCC, GND |
| D6 through 330 ohm | data in of the first strip |
| 5V, other GND | first strip 5V, GND |

- IOREF is joined to 5 V on the Uno R3 (Arduino data sheet).
- **Check the ICSP pin with a meter first.** Pin 2 should be the outer corner pin nearest D0 to D13. It must read 5 V to GND.
- Do not use the round power jack. It is behind the wall.

**LED chain.** One line on D6, 20 LEDs. Order: column 1 up, column 2 down, column 3 up, red tube left to right, blue tube right to left.

| Chain | Nodes in the GLB |
|---|---|
| 0-3 | `LED_tank_01` to `04` |
| 4-7 | `LED_tank_08` down to `05` |
| 8-11 | `LED_tank_09` to `12` |
| 12-15 | `LED_red_01` to `04` |
| 16-19 | `LED_blue_04` down to `01` |

## Power

| | Highest | Typical |
|---|---|---|
| LEDs, capped in firmware | 250 mA | 250 mA |
| 2 displays | 160 mA | 54 mA |
| Uno | about 50 mA | about 50 mA |
| Total | **460 mA** | 354 mA |

The fuse holds 500 mA. It fits, but the highest case leaves only 40 mA. If the Uno resets, cap the LEDs at 200 mA.
The display values are [seller data](https://wiki.seeedstudio.com/Grove-4-Digit_Display/) (27 typical, 80 highest). The Uno value is an estimate. Measure the total once.

## Putting it together

1. Put the 4 plugs on each display first. The right one has little room at the side wall (8 mm behind the plug). Then push the display into its window from inside, digits upright. Two ribs squeeze the black body and stop the board. Add a dab of glue on each side.
   The holder is the same left and right, so the pins may point either way. Pins behind the board or wires soldered on also fit. Boards up to 43 x 25 fit.
2. Put the Uno under the deck, parts facing down. Hold it a little low, slide the USB socket through the back wall, then push the board onto the 4 pins. **Put a dab of hot glue on two pins.** The pins only place the board. The glue holds it.
3. Solder the 5 strips together with the links, outside the model. Follow the arrows on the strips.
4. From the back, slide each tank strip behind the lip on its left. Each LED sits behind its thin spot. Tape the right edge so the LEDs stay pressed forward. The links drop into the notches in the fins.
5. Slide the red and blue strips into their tubes (blue goes through the red tube first), LEDs to the front. The 10 mm strip wedges in the 12 mm tube. Its own tape helps.
6. Set each tube in its slot from the back and let it slide down. The blue one first. Gravity holds it.
7. Bend the coil: 3 runs, 7.8 mm apart, 97 mm wide. Set it in the 4 open hooks on the blades.
8. Put the 3 LED wires through the hole in the foot of the scene and the opening in the deck. Press the scene straight down until it sits on the deck. Press over the tank and the cooler, not on the tubes.
9. Turn the model on its back. Plug in the wires as in the table.

To take it apart: unplug the 3 LED wires, then push the foot up from below. Do not pull on the tubes or the tank roof.

**How the two parts join.** The scene has a foot, 5 mm deep. It plugs into an opening in the deck. 14 small ribs on the foot get squeezed and hold it. No pins, no clips, no glue.
Too tight: sand the ribs a little, or lower `JOINT_BITE` (now 0.1). Too loose: raise `JOINT_BITE` to 0.2 and print the scene again, or add tape. If the foot does not go in at all, raise `JOINT_GAP` (now 0.25).

## Positions for the website

x right, y up, z front. y = 0 is the table. The centre of the base is x = 0, z = 0. LEDs are 16.67 apart.

| Thing | x | y | z |
|---|---|---|---|
| `LED_tank_01..04`, `05..08`, `09..12` | -88, -58, -28 | 53.0, 69.7, 86.4, 103.0 (01 is lowest) | 3.2 |
| `Glow_tank_01..12` | same | same | 5.1 |
| `LED_red_01..04` | 5.0, 21.7, 38.3, 55.0 | 93 | -16.1 |
| `LED_blue_01..04` | same | 65 | -16.1 |
| `Tube_red`, `Tube_blue` | -9.5 to 69.5 | 93, 65 | -14 |
| `Blade_chip_01..08`, two per blade, low one first | -103, -73, -43, -13 | 57, 75 | 20.5 |
| `Condenser_coil` | -106 to -9 | 87.6 to 106.3 | 15 to 16 |
| `Display_digits_L`, `_R` | -75, 75 | 19 | 55.1 |

- Top nodes are `Base` and `Deck`. The printed parts are `Base_shell` and `Scene`.
- `Glow_tank_*` is not a part. It shows the light dot, 8 mm wide, that you see on the front of the white wall. The LEDs themselves are hidden behind it.
- Free for stickers: front wall x -57 to 57, y 3 to 37. Above each display y 28 to 38. Tank roof 108 x 45.

## Files

`src/` Sculta source. `4_wiring.sculta` is written by `build.py`. `python build.py` makes everything and runs the checks. `python render.py` makes the pictures.
`stl/`, `step/`, `datacool-model.glb`, `wiring.csv`, `check-report.json`.
Older designs: `clips-version/`, `boiling-bars-version/`, `uno-city-version/`, `pico-version/`.

## Not proven

- **Nothing has been printed.** Fits, bridges and strength are untested. Change the fit values at the top of `src/0_common.sculta` if needed.
- **Light.** How bright and sharp the dots look through 0.45 mm white PLA is a guess.
- **Displays.** Board size, thickness and pins are from the seller's picture. Body size 30.2 x 14 and pin height (4 mm over the board) are common values or read from that picture. Pin heights from 2 to 5 mm fit. If the body is tight, lower `DISP_BITE` or raise `C_DISP`.
- **Joint.** How hard it holds is not tested. Lift the model by the base.
- **Tubes** rest in the slots and can turn or rattle a little. Do not carry the model by them.
- **Strip pads.** The order of 5V, data and GND differs between makers. Read the print. Keep bare joints apart with tape.
- **Uno.** Holes and pins are from the [data sheet](https://docs.arduino.cc/resources/datasheets/A000066-datasheet.pdf). USB, jack and ICSP are scaled from its drawing. Heights are common values. Clones differ.
- **USB plug.** The opening is 13.6 x 14.2. Checked with a 12 x 11.5 plug.
