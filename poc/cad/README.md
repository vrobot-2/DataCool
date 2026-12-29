# DataCool tabletop model: servers cooled by boiling

Three main printed parts, two small light sleeves, small covers, one USB cable, no liquid. All sizes in mm. Whole model: 240 x 110 x 118.

> **POWER LIMIT. Read this before you write the firmware.**
> Everything runs from one USB cable through the Uno. 20 LEDs at full white would need about 1200 mA.
> The firmware must cap the LEDs before the first `show()`:
> The program in `poc/arduino/datacool/datacool.ino` already does this: `LED_LIMIT_MA = 200`. It needs the Adafruit NeoPixel library.
> Also set both displays to low brightness. Use a USB port or charger rated 1 A or more.

![model](renders/assembly.png)

## What you see

- Left: the boiling tank. 4 servers with vents and printed strips. LEDs behind a thin grey wall make glowing dots. Let them run upward: these are the bubbles. The copper coil sits on top.
- Middle: two clear tubes. Red takes heat out. Blue comes back.
- Right: the outdoor cooler.
- Front: two displays, "Chip" and "Water", and a load dial. More load gives more bubbles, faster water and higher numbers.

## Printed parts

| File in `stl/` | Colour | Size as printed | Grams if solid |
|---|---|---|---|
| `Base_shell.stl` | **white** | 240 x 110 x 40 | 149 |
| `Tank.stl` | **grey** | 108 x 45 x 83 | 137 |
| `Cooler.stl` | **grey** | 48 x 45 x 83 | 61 |
| `Tube_sleeve.stl`, print **2** | **white** | 11.6 x 11.2 x 78 | 3 each |
| `Panel_tank.stl` | **grey** | 108 x 78 x 11 | 24 |
| `Panel_cooler.stl` | **grey** | 48 x 78 x 11 | 10 |
| `Bottom_plate.stl` | **white** | 236 x 106 x 12 | 59 |
| `Grip_cover.stl`, print **4** | **grey** | 5.3 x 24.4 x 10.9 | under 1 each |
| `Joint_cover.stl`, print **2** | **grey** | 73 x 22 x 4.8 | 4 each |
| `Stand.stl` | **white** | 106 x 52 x 80 | 58 |

One extra print, a tool and not part of the model: `Wire_guide.stl`, 111 x 38 x 6.5, 16 g, any colour. It helps you bend the coil.

Another extra: `Dial_nut_print.stl`, three trial nuts for the dial, 1 g. See below.

**The easy way: `../print/datacool-p2s.3mf`.** A Bambu Studio project for the P2S with a 0.4 nozzle, written by Bambu Studio itself. It is not sliced: open it, press Slice, check the preview. Filament 1 is white, 2 is grey, the bed is Textured PEI. Its settings are the ones described here.

| Plate | Parts | Time | Plastic |
|---|---|---|---|
| White 1 | base, bottom plate | 5 h 02 min | 184 g |
| White 2 | stand, 2 sleeves, bending guide | 2 h 47 min | 63 g |
| Grey 1 | tank, cooler | 7 h 26 min | 135 g |
| Grey 2 | 2 panels, 2 joint covers, 4 clip covers | 1 h 27 min | 39 g |
| Optional | 2 printed tubes, 3 trial nuts | 1 h 04 min | 12 g |

Bambu Studio's own estimates. `python plates.py` in `poc/` makes the project again after a CAD change. It slices every plate as a test and stops if something is wrong. It gives one warning on every plate: the bed is warm for PLA, so open the door or the lid.

The files already lie the right way. No supports. PLA, 0.4 nozzle, 0.2 layers. Your slicer will show less weight with infill.
`Base_shell` prints with the deck on the bed. `Tank` and `Cooler` print upright.
Longest bridges: 36 mm in the tank roof, 31 mm over the display windows. The front wall is 1.2 mm thick on the pin side of each display, to make room for the plugs. The light wall is 0.9 mm thick. Behind each bubble dot is a round thin spot, 8 mm wide, where 0.45 mm is left. The front is smooth.
The spring bar for the Uno starts as a 44 mm bridge, 3 mm above the deck. The first lines may sag a little. That does no harm as long as they do not touch the deck.

**Four tabs to cut.** At the back of the tank and the cooler, a tab of 0.8 x 0.5 mm joins the tip of each spring arm to the wall above it. Without it the slicer has to start that bit of wall in mid-air. Cut all four with a craft knife before you fit the tubes. An arm that is still joined cannot bend.

**For a smooth finish.** All outside edges are cut at 45 degrees, 0.8 on the tank and cooler and 0.5 elsewhere, so there are no sharp or bulging corners. The project has all of this set. None of it has been tried on these parts:
- Layer height 0.12 to 0.16 for `Tank`, `Cooler` and `Stand`. 0.2 is fine for the rest.
- Seam position: `Back` for `Tank` and `Cooler`, `Aligned` for the others.
- Outer wall speed about 60 mm/s, and 3 walls.
- Ironing: `Topmost surface` for `Tank` and `Cooler`. Leave it off for the others.
- Base, covers and plate: the side you see lies on the bed, so it copies the bed. The project uses the Textured PEI plate, for a matt look. Clean it first.
- Dry filament and a first layer that is not squashed too flat matter more than any setting.

**Slicer check for the thin spots.** 0.45 mm is one line with a 0.4 nozzle. Bambu Studio may drop it.
1. The project uses the wall generator `Arachne`. With your own settings use `Arachne`, or use `Classic` and turn on `Detect thin wall`. ([Bambu wiki](https://wiki.bambulab.com/en/software/bambu-studio/wall-generator). I only saw a search summary of that page, so the menu names may differ.)
2. Slice, then look at the layers through the 12 spots. There must be one unbroken line across each spot. If there is a hole, try the other setting, or raise `SPOT_WALL` to 0.5.

**Test the light in grey first.** Grey lets through much less light than white. The dots may be weak or not show at all.
Print a standing 20 x 20 square, 0.45 thick, in your grey. Hold it in front of a lit LED before you print `Tank`. Too dark: use white for `Tank`, or a lighter grey.

### Tube sleeves

![sleeve](renders/close-sleeve.png)

One white sleeve goes inside each clear tube. Its thin curved front (0.45) frosts the light. The LED strip lies on its flat back, under two small lips. Two springy arms behind press it forward in the tube.
Print it standing on end, with a brim, white PLA, wall generator `Arachne`, no supports. Print the lowest 15 mm first as a test (cut it in the slicer).
The settings are at the top of `src/0_common.sculta`:
- Does not go into the tube: lower `SLV_R` to 5.7. Rattles: raise it to 5.85.
- Too dim: lower `SLV_W` to 0.38, about the least for a 0.4 nozzle. Dots too sharp: raise it to 0.8.

### Or print the whole tube

![printed tube](renders/light-tube.png)

`Light_tube.stl` (16 x 16 x 79, 6 g, white, print **2**) replaces the clear tube and its sleeve. It fits the same holders and takes the strip the same way. The front is 0.45 thin between the holders. The back and both ends are 1.2, where the holders grip.
Print it standing on end, with a brim, `Arachne`, no supports. Test the lowest 15 mm first.
- For it: nothing to buy or saw, one part instead of two, and the LEDs sit about 2 mm further from the front, so the light is softer.
- Against it: it looks white, not like a clear water tube, and the thin front dents or splits more easily. Hold it by the ends.
- Settings: `LT_R` (fit in the holders) and `LT_W` (thin front) in `src/0_common.sculta`. Then run `python light_tube.py`.

### Back panels and bottom plate

![back](renders/assembly-back-iso.png)

All three print lying flat, outside on the bed, no supports. The covers are optional: the model works without them.
- **Back panels.** Two forks on each pinch the fins inside. Put them on last. Pull to take them off. Loose: raise `PAN_GRIP`. Too tight: lower it. With the panel on, the tubes cannot come out.
- **Bottom plate.** 5 arms click into grooves in the base walls, and 4 stops carry it. To open it, put a coin in the notch at the back edge. The window under the Uno shows its LED matrix, and the slots let warm air out. The project prints this part with 4 walls, because the arms bend about 0.4 mm.
- **Feet.** Four marks, 14 wide and 0.2 deep, for stick-on rubber feet 0.5 inch wide and 0.1 inch tall. They lift the base about 1.9. Other size: change `FOOT_R`.
- The base has matching grooves and stops. A base printed before 28 December 2026 does not have them.

- **Coil clip covers.** Four clips go over the coil grips from the front. Their arms pass above each wire and click into dimples. Falls off: raise `GC_SNAP`. Pull forward to remove. Print with a brim: the arms are thin and stand up.
- **Tube joint covers.** Two flat plates, each on both tubes, hide the slots where the tubes snap in. They go on the tubes before the tubes go in, and are loose on them. Then each one presses into its wall: four of its five short pins go into holes in the wall, and small ribs on them bite 0.1. The fifth hangs free in a tube slot. Both covers are the same print, one turned upside down. To take the tubes out, pull each cover off with a fingernail in the notch at its front edge, and slide it to the middle. Falls off: raise `JC_BITE`. Does not go in: lower it.
- **Dial nut.** Only needed if no nut came with your potentiometer. `Dial_nut_print.stl` holds three rings, 3 high and 12 across the flats, with holes of 6.7, 6.8 and 6.9 (1, 2 and 3 notches). The metal neck cuts its own thread. Measure the neck first: this is an estimate for an M7 x 0.75 thread, and it is not tested. Try the tightest ring that goes on by hand, wide side of the hole down, and do not force it. If none holds, buy a nut that fits the thread you measured. The model has 3.5 mm of neck above the deck. If yours has less than 2.5, do not rely on the ring. Settings: `dial_nut.py`.

- **Side stand.** One folded sheet, 4 thick, leaning back 18 degrees. The card is on page 2 of the sticker sheet: a short explanation and a QR code to app2d.vercel.app. It sticks into a bed 0.2 deep, with 0.15 of room all round, so it ends level with the face. Thicker paper: raise `CARD_T` in `src/3c_stand.sculta`.

**Server fronts.** The vents and seams are printed. The strips with the names, drives and lights are on the sticker sheet, in black and white. Each goes into a shallow bed, 6.4 wide and 0.2 deep.

## Things to buy

| Item | Amount |
|---|---|
| Arduino Uno R4 WiFi | 1 |
| USB-C cable, and a USB charger rated 5 V, 1 A or more | 1 |
| TM1637 display, 0.36 inch, 3642BS face 30 x 14, board 42 x 23, side pins | 2 (a 6-pack leaves 4 spare) |
| WS2812B strip, 60 LEDs/m, 10 mm wide, IP30 (no silicone) | 20 LEDs = 333 mm, in 5 pieces of 4 |
| Clear tube, 16 outside, 12 inside | 2 pieces of **79 mm** |
| Soft copper-coloured craft wire, 3 mm | **310 mm**, only for the coil. Must be soft (annealed) |
| Potentiometer 10k linear, 6 mm shaft, M7 thread, and a knob at most 16 wide | 1 |
| Jumper wires, 30 cm | 7 male-female, 1 female-female, 6 with a male end for the LEDs and the dial |
| Thin wire, AWG 28 | 12 links, about 0.95 m in total |
| 330 ohm resistor | 1 |
| Electrical tape or heat-shrink, for bare solder joints | |

## Wiring

All wires with length are in `wiring.csv`. 27 wire pieces, 32 solder joints. Display wires only plug in.

**Display pins:** seen from the front, digits upright, the pins are on the right. From top to bottom: CLK, DIO, VCC, GND. This is read from the seller's photos. Still read the names printed on your board and follow those. Swapped VCC and GND can kill the display.

| From | To |
|---|---|
| D2, D3 | left display CLK, DIO |
| IOREF, GND next to D13 | left display VCC, GND |
| D4, D5 | right display CLK, DIO |
| ICSP pin 2 (5V), GND | right display VCC, GND |
| D6 through 330 ohm | data in of the first strip |
| 5V, other GND | first strip 5V, GND |
| D8, A5, D7 | dial: left, middle, right pin, seen from the front with its pins to the back |

- IOREF and ICSP pin 2 are joined to 5 V on the Uno R4 WiFi ([data sheet](https://docs.arduino.cc/resources/datasheets/ABX00087-datasheet.pdf)). On USB power that rail is about 4.7 V.
- A pin may only carry 8 mA. Here pins only carry signals, and 0.5 mA for the dial.
- D8 stays high and D7 stays low, so the dial needs no 5 V or GND wire of its own. Turns the wrong way: swap them.
- Route the wires around the LED matrix, as in the model, so it stays visible through the bottom window.
- **Check the ICSP pin with a meter first.** Pin 2 should be the outer corner pin nearest D0 to D13. It must read 5 V to GND.
- Do not use the round power jack. It has an opening only so the board can sit further back. It sticks out about 1.5.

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
| LEDs, capped in firmware | 200 mA | 200 mA |
| 2 displays | 160 mA | 54 mA |
| Uno R4 WiFi | about 150 mA | about 100 mA |
| Total | **510 mA** | 354 mA |

The highest case is just over the 500 mA of an old computer port, so use a charger rated 1 A or more. If the Uno resets, cap the LEDs at 150 mA.
The display values are [seller data](https://wiki.seeedstudio.com/Grove-4-Digit_Display/) (27 typical, 80 highest). The Uno values are guesses. Measure the total once.

## Putting it together

Nothing in the model needs glue.

1. Displays. Lay the base with the deck down, so you see the inside.
   - Put the 4 plugs on the display. Hold it with the digits facing out and upright, pins on the right seen from the front.
   - Lean it about 15 degrees: the edge nearest the deck goes forward, the other edge back. Put the leaning edge in front of the two fixed blocks.
   - Move it towards the deck until the black body reaches the window. Then swing the other edge forward. Lift it about 1 mm more if it catches the window edge.
   - Press the two outer corners until both clips click behind the board.
   - Take it out: push both clips 2 mm outwards and swing the board back.
2. Hold the Uno with its parts facing down and its front end about 10 lower than the socket end. Slide the USB-C socket and the round jack into their openings, then swing the front end up until the board sits on the 4 pins. The USB-C socket ends level with the back, and the board's edge hides in a pocket behind the wall. A spring bar in front of the board moves aside, then its hook clicks over the board's front edge. Take it out: pull the tab below the hook away from the board, about 1.2, and swing the front end down. A stop keeps the bar from bending too far. The hook is sloped, so it holds boards from 1.0 to 1.6 thick.

   ![Uno snap](renders/close-uno-snap.png)
3. Solder the 5 strips together with the links, outside the model. Follow the arrows on the strips.
4. From the back, slide each tank strip behind the lip on its left. Each LED sits behind its thin spot. Tuck the left edge in first, then press the right edge in until it clicks behind three small nubs. The links drop into the notches in the fins.
5. Push a sleeve into each tube until it is level with both ends. Slide the strips under the lips of the sleeves (blue goes through the red tube first), LEDs towards the curved white side. Leave the paper on the strip's tape. Keep solder off the outer 0.5 mm of the strip edges, or it catches on the lips. Turn the curved white side to the front.
6. Put the 3 LED wires through the hole in the foot of the tank and the opening in the deck. Press the tank, then the cooler, straight down until they sit on the deck. Cut the four tabs if you have not yet. Put both tubes through the two joint covers, pins towards the walls, covers about 12 in from the ends. Push the tubes into their slots from the back together, down at 45 degrees. Press near both ends until the spring arms snap over it. The tubes now stay in when you turn the model over.
   Slide each cover to its wall and press it in until it sits flat. Take the tubes out: pull the covers off the walls, slide them to the middle, then pull near both ends, back and up at 45 degrees.
7. Bend the coil with the wire guide, see below. Then hold it level in front of the grips and push it straight back. Press the lowest run first, right at a grip. The wire slides over a small lip while a slanted tongue above it lifts about 0.2, then snaps back down.
   Take it out: pull each run forward at a grip.
8. Check that the coil is seated in all four grips.
9. Turn the model on its back. Plug in the wires as in the table.
10. Press the wires into the cable slots inside the base. Left display and right display have a comb with 4 slots each, the LED wires one with 3. One wire per slot. Each slot has its own depth, so the wires cross without a knot. This step is only for tidiness.

## Bending the coil

![wire guide](renders/wire-guide.png)

1. Cut **310 mm** of wire. Straighten it.
2. Lay it in the first channel, end against the stop at START. Hold it down there.
3. Bend 1 (left end): pull the wire round the end of bar 1. Lift it over the start of bar 2, then press it down between the bars.
4. Bend 2 (right end): pull it round the end of bar 2 and lay it along the bar.
5. Press both bends tight against the bars with your thumb. The wire is bent 1.5 degrees too far on purpose. It springs back.
6. Lift the coil out by the two loops, where the plate is cut away.
7. Cut the end at the line marked CUT.

Check it: 3 runs, 7.8 apart (middle to middle), 99 wide with the loops, 18.6 high. The grips forgive about 0.1 mm in height, so bend it carefully. The coil is flat, there are no other bends.
Runs spread apart: raise `SPRING` in `wire_guide.py`. Runs close up: lower it. You can also just bend it by hand a little.
The inside of each bend is only 2.4 mm. That is tight for 3 mm wire. Soft wire takes it, hard wire can crack. Bend slowly and once.

To take it apart: unplug the 3 LED wires, then push the foot up from below. Do not pull on the tubes or the tank roof.

**How they join.** The tank and the cooler each have a foot, 5 mm deep. It plugs into its own opening in the deck. Small ribs on the foot get squeezed and hold it. No pins, no clips, no glue.
Too tight: sand the ribs a little, or lower `JOINT_BITE` (now 0.1). Too loose: raise `JOINT_BITE` to 0.2 and print the part again. If the foot does not go in at all, raise `JOINT_GAP` (now 0.25).

## Positions for the website

x right, y up, z front. y = 0 is the table. The centre of the base is x = 0, z = 0. LEDs are 16.67 apart.

| Thing | x | y | z |
|---|---|---|---|
| `LED_tank_01..04`, `05..08`, `09..12` | -88, -58, -28 | 53.0, 69.7, 86.4, 103.0 (01 is lowest) | 3.2 |
| `Glow_tank_01..12` | same | same | 5.1 |
| `LED_red_01..04` | 5.0, 21.7, 38.3, 55.0 | 93 | -13.6 |
| `LED_blue_01..04` | same | 65 | -13.6 |
| `Tube_red`, `Tube_blue` | -9.5 to 69.5 | 93, 65 | -14 |
| `Condenser_coil` | -106 to -9 | 87.6 to 106.3 | 15.6 |
| `Display_digits_L`, `_R` | -75, 75 | 19 | 55.1 |

- Top nodes are `Base` and `Deck`. The printed parts are `Base_shell`, `Tank` and `Cooler`.
- `Glow_tank_*` is not a part. It shows the light dot, 8 mm wide, that you see on the front of the grey wall. The LEDs themselves are hidden behind it.
- Free for stickers: front wall x -57 to 57, y 3 to 37. Above each display y 28 to 38. Tank roof 108 x 45.

## Files

`src/` Sculta source. `4_wiring.sculta` is written by `build.py`. `python build.py` makes everything and runs the checks. `python render.py` makes the pictures. `python wire_guide.py` makes the wire guide, `python light_tube.py` the printed tube, `python dial_nut.py` the dial nuts, and `../plates.py` the Bambu Studio project.
Too tight or too loose? Every fit value is at the top of `src/0_common.sculta`, with a note on which way to change it.
`stl/`, `step/`, `datacool-model.glb`, `wiring.csv`, `check-report.json`.
Older designs: `clips-version/`, `boiling-bars-version/`, `uno-city-version/`, `pico-version/`.

## Not proven

- **Nothing has been printed.** Fits, bridges and strength are untested. Change the fit values at the top of `src/0_common.sculta` if needed.
- **Light.** How bright and sharp the dots look through 0.45 mm grey PLA is not known. Grey blocks much more light than white.
- **Displays.** Sizes come from the seller's photos and drawing. The holder takes a body of 30.2 to 30.8 x 14 to 14.4 and a board 1.2 to 1.8 thick. Measure one display first. The click and the grip are not tested.
- **Clips, tube arms and coil grips.** The forces are calculated, not measured. The coil grips depend on the wire being close to 3.0 mm and bent straight. Loose or too tight: change `COIL_POP`.
- **Tube sleeves and printed tubes.** The fit, the springy arms and the brightness are not tested. White PLA dims the dots.
- **Covers.** The grip of the forks, the click of the arms, the clip covers and the press fit of the joint covers are calculated, not tested.
- **Uno snap.** Calculated only: about 9 N to bend the bar, 1.1 % strain as it clicks, 1.5 % at its stop, and 0.5 % all the time with a board 1.6 thick, which may make it a little weaker over months. The front edge of your board must be free of parts for 7 mm, right of the ICSP header.
- **Strip nubs and dial nut.** The nubs reach 0.25 over the strip, so they need a strip close to 10.0 wide. The nut is an estimate.
- **Plates.** Sliced without floating parts, but not printed.
- **Wire guide.** The spring back (1.5 degrees per bend) is an estimate.
- **Joint.** How hard it holds is not tested. Lift the model by the base.
- **Tubes** are held by the spring arms. Do not carry the model by them.
- **Strip pads.** The order of 5V, data and GND differs between makers. Read the print. Cover bare joints with electrical tape or heat-shrink.
- **Uno.** Outline, holes, headers and USB-C are from the mechanical drawing in the [R4 WiFi data sheet](https://docs.arduino.cc/resources/datasheets/ABX00087-datasheet.pdf). The LED matrix is scaled from its board picture, about 0.3 off at most. Heights of the jack and WiFi module are common values.
- **USB-C level with the back.** Needs the socket to reach 0.5 past the board edge, as in the data sheet. Measure yours: change `UZ` if it differs, by 0.1 to 0.2 at most.
- **Port openings.** They follow the sockets with a gap of 0.4. **Measure the thickness of your Uno's board before you print the base.** The data sheet drawing gives 1.0, but many boards are 1.6. If yours is not 1.0, set `BOARD_T` in `src/0_common.sculta` and run `build.py`, or the ports will not line up. Jack size is a common value, so measure it too: 9 wide, 11 high.
- **Pocket.** The wall over the board's edge is 0.45, one printed line, so check it in the slicer.
- **Dial.** The nut clamps it to the deck, and its small tab sits in a pocket so it cannot turn. If your tab is not on the left or right, 7.8 from the shaft, change `DIAL_TAB` or break the tab off. The potentiometer and knob listings could not be read. The hole and space fit a common WH148 type: 17 body, M7 thread, 15 shaft. Measure yours before printing the base.
- **Program.** The start-up show (`BOOT`, 5.6 seconds, 0 for none) and the normal show were checked in a simulated Uno R3. It compiles for the R4 WiFi, checked with a stand-in for the Adafruit NeoPixel library. It has not run on a real board.
