# DataCool printable model: boiling immersion cooling

Real parts for the tabletop model. It shows servers cooled by a boiling liquid.
**The model stays completely dry.** The liquid is a tinted sheet, the bubbles are beads.
The CAD is made with Sculta 0.5.1. No other CAD tool is used.

Older versions: `uno-city-version/` (heat to homes, Uno) and `pico-version/`.

## What visitors see

1. **Boiling tank** (left). Red chips on 5 server blades. Beads rise from the chips to the liquid line. Above it: the copper coil, with drops under it.
2. **Red tube**: heat goes out to the cooler. **Blue tube**: cool water comes back.
3. **Outdoor cooler** (right): fins and two fans. The fans turn by hand. There is no motor.
4. **Energy bars** on the front wall: "Air" has 8 lights, "Boiling" has 1.

The 8 to 1 ratio is only the number of lights. Check it against your source before you call it a measured value.

## Files

| Path | What it is |
| --- | --- |
| `src/0_common.sculta` | helpers, clearances (`C_...`), clip shapes, heights |
| `src/1` to `src/4` `.sculta` | base, deck, tank and cooler, bought parts |
| `src/5_wiring.sculta` | wires, LEDs, beads and snap keys, written by `build.py` |
| `test-coupon.sculta` | the fit test |
| `build.py`, `checks.py`, `render.py` | wires, checks and exports, pictures |
| `stl/` | 25 different printed parts, plus `test-coupon.stl`. Already turned for the printer |
| `step/` | the same 25 parts in their place in the model (Z up, front is -Y) |
| `datacool-model.glb` | whole model in metres, Y up. Nodes: `Base` and `Deck` |
| `wiring.csv` | every wire: from, to, colour, length to cut |
| `check-report.json`, `renders/` | results and pictures |

Run `python build.py` (about 3 minutes), then `python render.py`. Python needs `numpy`. Sculta runs on Node from `tools/`.

To move scenery, edit the lists under `DECK PATTERN` in `src/2_deck.sculta`, and `KEYS` in `build.py`.

## Positions (mm)

x runs right from the middle, y up from the table, z to the front.

| What | x | y | z |
| --- | --- | --- | --- |
| Deck top | -200 to 200 | 47 | -80 to 80 |
| Tank outside | -191 to -33 | 47 to 149 | -30 to 20.6 |
| Tank window you look through | -187 to -37 | 54.4 to 143.5 | front sheet at 15.8 to 17.8 |
| Liquid line | -186.5 to -37.5 | 106 to 107.3 | 13.3 to 15.6 |
| Coil | -178 to -39.5 | 115, 122, 129, 136 | 2 |
| Blade centres | -173, -142.5, -112, -81.5, -51 | 52 to 98 | front face at -3 |
| Chip centres | same as the blades | 64 and 82 | front at -1.8 |
| Red tube | -38 to 97 | centre 136 | 2 |
| Blue tube | -38 to 97 | centre 115 | 2 |
| Cooler outside | 92 to 188 | 47 to 149 | -30 to 25.4 |
| Fan centres | 117 and 163 | 149.8 to 157.8 | -4 |
| Air windows (10 x 10) | -58.3 to 58.3, every 16.67 | centre 36 less 10 = 26 | wall front at 80 |
| Boiling window (10 x 10) | -58.3 | 12 | wall front at 80 |
| Display centres | -138 and 138 | 22 | 81 |

Free front wall for stickers:

- Title "Energy used for cooling": x -100 to 100, y 32 to 43.
- "Air": x -82 to -65, y 21 to 31. "Boiling": x -51 to 60, y 7 to 17, right of its window.
- "Chip" over the left display, "Water" over the right display: y 31 to 43.

The deck seam falls between Air windows 4 and 5.

## Lights

39 LEDs. All positions below count from the front view.

| Pin | Strip | LEDs | Chain order |
| --- | --- | --- | --- |
| D6 | red tube | 7 | 1 is at the cooler, 7 at the tank. `LED_red_01` is the left one, so it is chain 7 |
| D7 | blue tube | 7 | the same as red |
| D8 | tank columns | 16 | see the map |
| D9 | energy bars | 9 | 1 = Boiling, 2 to 9 = Air from left to right |

Tank map. Column 1 is the left one. The chain goes up column 4, down 3, up 2, down 1.
Each cell shows the node number, then the chain number.

| Row | Column 1 | Column 2 | Column 3 | Column 4 |
| --- | --- | --- | --- | --- |
| top | `LED_tank_04` = 13 | `08` = 12 | `12` = 5 | `16` = 4 |
| 3 | `03` = 14 | `07` = 11 | `11` = 6 | `15` = 3 |
| 2 | `02` = 15 | `06` = 10 | `10` = 7 | `14` = 2 |
| bottom | `01` = 16 | `05` = 9 | `09` = 8 | `13` = 1 |

Column centres: x -157.75, -127.25, -96.75, -66.25. Row centres: y 65.3, 82, 98.7, 115.3.
The columns are between the blades, 8 mm behind a white printed sheet. The top row lights the vapour space.
For heat going out, run the red tube from chain 7 to 1. For water coming back, run the blue tube from chain 1 to 7.

## Size

400 x 160 mm. The base is 44 mm high and the deck top is at 47 mm. The whole model is 158 mm high.
The jack stands 2 mm out at the back. The displays stand 1 mm out at the front.

## Power

- The DC jack feeds two lever connectors in the base. From there, 5 V goes to the energy bars, the shield terminal, the capacitor and the deck plug.
- The deck plug feeds two more lever connectors under the deck, for the tubes and the tank.
- The shield's blue screw terminal powers only the two displays.
- **Take the SEL jumper off the shield. Keep it off.**
- The Uno runs from its USB port. Use a computer or a phone charger.
- So the model needs two cables: the 5 V supply and USB. With SEL off, they never join at 5 V. Only ground is shared. Both can be plugged in together.
- Plug in the 5 V supply first, then USB.
- Never plug the supply into the Uno's own black jack. The base wall covers it.

Why: with SEL on, the outside 5 V also feeds the Uno's 5 V pin. The [shield seller](https://protosupplies.com/product/sensor-shield-v5-0/) says not to use the terminal with SEL on, because it may do damage. The [community schematic](https://github.com/lonelycorn/uno-sensor-shield) shows the same connection. [Arduino](https://docs.arduino.cc/retired/boards/arduino-uno-rev3-with-long-pins) advises against feeding the 5 V pin.

One cable would work with SEL on, but only if USB is **never** plugged in at the same time. A mistake could push current into the computer. It is not the recommended way.

No current rating was found for the shield's 5 V track. That is why the strips do not take power from the shield.

No current rating was found for the shield's 5 V track. That is why the strips do not take power from the shield.

39 LEDs at full white draw about 2.34 A (60 mA each). The deck plug carries 30 of them, about 1.8 A. The plug is rated 3 A per contact with 22 AWG wire. Use a 5 V supply and a jack rated 3 A or more. Limit brightness in the firmware as well.

## Pins

| Pin | Goes to |
| --- | --- |
| D2, D3 | left display "Chip": CLK, DIO |
| D4, D5 | right display "Water": CLK, DIO |
| D6, D7 | red tube, blue tube |
| D8 | tank columns |
| D9 | energy bars |

D2 and D4 use a 3-pin plug (G, V, S). D3, D5, D8 and D9 use a 1-pin plug on S. D6 with D7 use a 2-pin plug on S.

## Things to buy

| Item | Number |
| --- | --- |
| Arduino Uno R3 | 1 |
| Sensor Shield V5.0 | 1 |
| TM1637 4-digit display | 2 |
| WS2812B strip, 60 per metre, 10 mm wide | 1 m (39 LEDs used) |
| DC-022 panel jack, 5.5 x 2.1 mm, 3 A or more | 1 |
| 5 V supply, 3 A or more | 1 |
| USB-B cable, and a charger if there is no computer | 1 |
| 1000 uF 10 V capacitor, 10 x 20 mm | 1 |
| 330 ohm resistor and heat-shrink | 4 |
| Lever connector, 5-way (WAGO 221-415) | 4 |
| JST SM 2-way plug pair, 22 AWG wires | 1 |
| Female Dupont housings: two 1x3, four 1x1, one 1x2, two 1x4 | 9 |
| Cable ties, 2.5 mm wide | about 12 |
| Clear tube, 16 mm outside, 12 mm inside, 135 mm long | 2 |
| Clear acrylic, 153 x 93 x 2 mm | 1 |
| Blue tinted sheet, 153 x 55.8 x 1 mm | 1 |
| Soft wire, 3 mm, copper or copper-coloured aluminium | 600 mm |
| White or clear beads, 3.4 to 6 mm | 45 |
| Small drop-shaped beads, about 4 x 6 mm | 8 |
| White paper for the bar windows, clear glue | a little |

No screws or inserts are needed. The jack keeps its own nut. The shield terminal has its own two screws.

## Printing

- 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15 % infill. No supports.
- **PETG:** `Snap_key` (print 23), `Deck_latch` (4), `Uno_latch` (2) and the coupon. Print them solid and lying flat, as exported.
- PLA or PETG for everything else. The 4 tube collars are better in PETG, because they spring open.
- Print 2 each of `Collar_red`, `Collar_blue`, `Strip_carrier` and `Cooler_fan`. Print 10 `Blade_chip` in red.
- Print `Tank_diffuser` in white, solid.
- `Cooler_fan` prints as one job: the rotor turns round its core. Do not scale it. Break it free with a gentle twist.
- Largest part: 207 x 160 mm. All fit a 220 mm bed.
- **Print `test-coupon.stl` first.** It has key holes, latch slots and dovetails at gaps of 0.15, 0.2 and 0.3 mm (1, 2 and 3 dots). It has one of each clip. It also has 3 small fan bearings at gaps of 0.3, 0.4 and 0.5 mm.
- Put the gaps that fit best into `C_KEY`, `C_SLOT`, `C_DOVE` and `C_SPIN` in `src/0_common.sculta`. Then run `build.py` again.

## How parts are held

| Joint | How |
| --- | --- |
| Deck to base | 4 latches. A lip inside the wall takes side loads |
| Base halves | 3 upright dovetails, locked by 2 snap keys |
| Deck halves | splice bar on two dovetail ribs, locked by 2 snap keys |
| Uno | fixed lip on the left, 2 latches on the right, 4 pins, solid stops at both ends |
| Displays | clamp frame, 2 snap keys each |
| Energy bar frame | 2 snap keys |
| Lever connectors | 2 bars, 1 snap key each |
| Tank | the blade rack stands through the tank floor. 4 snap keys from under the deck clamp both |
| Tank lid | slides in a dovetail. 1 snap key through the back wall |
| Coil | drops into 8 open hooks |
| Front sheet, tinted sheet, diffuser | slots in the side walls. The lid closes them |
| Cooler | 4 snap keys from under the deck |
| Fins | slots in the cooler sides. The deck closes the way out |
| Fans | 1 snap key each, from inside the cooler |
| Tubes | split collars at both walls |

Not a snap:

- Glue: chips, beads, drops and the white liquid-line ledge. They are decoration and carry no load.
- Strip backing tape: tank columns and tube strips.
- The jack nut and the two terminal screws come with those parts. Cable ties hold wires.
- Collars are a spring fit. Strip carriers sit loose in the tubes and are held by their wires.

The four corner holes in the deck are spare. An M3 x 10 screw bites into the post if a latch ever breaks.

## Clip strain (calculated)

| Clip | Arm mm | Length mm | Bend mm | Strain | Limit | Push |
| --- | --- | --- | --- | --- | --- | --- |
| Snap key | 1.2 | 5.9 | 0.45 | 2.33 % | 2.5 %, once | 3.4 N per arm |
| Deck latch, deck pressed on | 2.6 | 25 | 1.0 | 0.62 % | 1.5 %, often | 3.4 N |
| Deck latch, finger on the pad | 2.6 | 25 | 1.3 | 1.26 % | 1.5 %, often | 13 N |
| Uno latch | 1.6 | 12.8 | 0.98 | 1.44 % | 1.5 %, often | 5.7 N |
| Deck latch foot | 1.2 | 5.4 | 0.35 | 2.16 % | 2.5 %, once | 11.5 N |
| Uno latch foot | 1.2 | 6.4 | 0.35 | 1.54 % | 2.5 %, once | 6.9 N |

The limits are my choice, on the careful side. PETG printed flat yields at [5.1 %](https://www.prusa3d.com/file/2765253/prusament-petg-technical-data-sheet.pdf), PLA at [2.9 %](https://www.prusa3d.com/file/808277/prusament-pla-technical-data-sheet.pdf). Half of 5.1 % is 2.5 %. For repeated use, one guide says [1.5 to 2 %](https://findnstart.com/learn/tracks/designing-for-3d-printing/designing-snap-fits).
Holding force and wear are **not measured**.

## Assembly order

Base:

1. Push the 4 deck latches and 2 Uno latches up through the floor until they click.
2. Fit the displays and clamp frames. One snap key at each end.
3. Lower the right base half onto the dovetails of the left half. Push in 2 snap keys from the left.
4. Slide the two bar strips into the bar frame from its left end. Solder the 3 link wires at that end, then the 3 feed wires through the opening. Put white paper over the cells. Lower the frame and push in 2 snap keys.
5. Take the SEL jumper off the shield. Solder one red wire to the jack's centre tab and one black wire to the other tab. Fit the jack.
6. Tilt the Uno. Put its left edge under the lip, then press the right side down until both latches click. Press the shield on.
7. Tie the capacitor to its saddle. Put the two lever connectors in place with their wires and the capacitor legs. The stripe goes to GND. Close the levers, then fit the bar and its key.
8. Plug in the displays and the bar wire. Tie the wires down. Tie the black half of the power plug to its cradle.

Tank:

9. Solder columns 4 and 3 together at the top, and columns 2 and 1 at the top. Check the arrows: up, down, up, down.
10. Drop each pair in from above and stick it to the back wall. Pass the bottom link wires through the middle light wall and solder them. Solder the feed wires to the bottom of column 4.
11. Slide the diffuser down its slots. Put the blade rack in from the front and lower its feet into the floor.
12. Bend the coil round a 4 mm rod. Hook it in from the front. Glue on the drops.
13. Glue the beads and the liquid-line ledge to the back of the tinted sheet. Drop in the tinted sheet, then the clear sheet.
14. Slide the lid in and push its key in from the back.

Deck:

15. Join the deck halves. Slide the splice bar on from the front. Push in 2 snap keys.
16. Lead the tank wires through the deck. Set the tank down. Push in 4 keys from below.
17. Push the fans on the cooler roof and fit their keys from inside with a pencil. Stick the tube strips on their carriers. The first LED is at the cooler end. Slide them into the tubes.
18. Push the tubes a little way into the cooler. Bring the 6 leads out below and through the deck. Slide in the fins. Set the cooler down and push in 4 keys.
19. Slide the tubes left into the tank wall, over the coil ends. Clip on the 4 collars.
20. Fit the resistors in the green wires, under heat-shrink. Fit the two lever connectors, wires and bar.
21. Plug in the two data plugs and the power plug. Lower the deck and press until all 4 latches click.

To open it: unplug the supply and USB. Press the two latch pads at one end, front and back, and lift that end a little. Do the same at the other end. Lift straight up.
**Do not lift more than 75 mm before unplugging.** The shortest lead goes tight at 91 mm. Pull the power plug first, then the two data plugs.

Hold the shield down with a finger when you pull a plug off it.

To remove a snap key, squeeze its two tips through the part, or pull the head with pliers. Expect to replace it.

## For the website

- Still there: `Base`, `Deck`, `Tube_red`, `Tube_blue`, `LED_red_*`, `LED_blue_*`, `LED_tank_*`, `Bubble_*`, `Condenser_coil`, `Blade_chip_*`, `Display_digits_L/R`.
- Number changes: tubes have `01` to `07`, tank has `01` to `16`, chips have `01` to `10`, bubbles have `01` to `45`.
- New: `Drop_1` to `8`, `LED_bar_air_1` to `8`, `LED_bar_boil_1`, `Bar_window_air_1` to `8`, `Bar_window_boil_1`, `Bar_frame`, `Cooler_body`, `Cooler_fins`, `Cooler_fan_1/2`, `Cooler_fan_core_1/2`, `Tank_body`, `Tank_blades`, `Tank_lid`, `Tank_diffuser`, `Tank_front`, `Tank_liquid`, `Tank_liquid_line`.
- To spin a fan, turn `Cooler_fan_1` or `2` about the upright axis at x 117 or 163, z -4. The core stays still.
- New materials: `drop`, `led_bar_air`, `led_bar_boil`, `bar_window_air`, `bar_window_boil`.
- Gone: hall, city, plant room, exchanger, street pipes, tank foot, tube post, `Window_paper_*`, `LED_city_*`, and the materials `led_city_*` and `window_glow`.

## Open questions

- **Nothing has been printed.** Fits, holding force, wear and strength are not proven.
- **Fans.** The bearing gap is 0.4 mm across. If it fuses, use the coupon to pick another gap. The fan still looks right if it does not turn.
- **Light.** How even the light looks through the 0.8 mm white sheet is not tested. A thicker sheet or paper is an easy change.
- **Strip pads.** The order of 5V, data and GND differs between strip makers. Read the print on the strip before you solder. The link wires may need to swap places.
- **Coil.** 3 mm solid copper is stiff at this bend. Aluminium craft wire is easier.
- **Shield positions.** No drawing was found. Row, terminal and header positions are scaled from a photo, about 0.5 mm. Clones differ. Measure yours.
- **Uno.** Board, holes, USB and jack positions are from the [Arduino data sheet](https://docs.arduino.cc/resources/datasheets/A000066-datasheet.pdf). One hole and the outlines of USB and jack are scaled from that drawing. Heights of USB (11 mm), headers (8.5 mm) and plugs (14 mm) are common values without a proper source.
- **USB plug.** The wall opening is 14 x 13.8 mm. It was checked with a 12 x 11.5 mm plug body. Plug sizes vary.
- **JST SM 2-way.** Its width is the 3-way data sheet size minus one 2.5 mm pitch.
- **Display boards.** 42 x 24 mm comes from shop pages.
- **Labels.** The wall has no labels for USB or 5 V. Use stickers.
