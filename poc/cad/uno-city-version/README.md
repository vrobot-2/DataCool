# DataCool printable model, Uno version

Real parts for the tabletop model. It is a dry demo. No liquid goes in it.
The CAD is made with Sculta 0.5.1. No other CAD tool is used.
The older Pico version is kept in `pico-version/`.

**On hold:** the city, plant room, exchanger core, street pipes and tank may be replaced. They are still in the files and still pass the checks. Do not print them yet. The data hall, deck halves and LED strips may change with them. The base, displays, Uno, clips and test coupon do not depend on that choice.

## Files

| Path | What it is |
| --- | --- |
| `src/0_common.sculta` | helpers, clearances (`C_...`), clip shapes, `LIFT` |
| `src/1` to `src/4` `.sculta` | base, deck, scenery, bought parts |
| `src/5_wiring.sculta` | wires, LEDs and snap keys, written by `build.py` |
| `test-coupon.sculta` | the fit test |
| `build.py`, `checks.py`, `render.py` | wires, checks and exports, pictures |
| `stl/` | 27 different printed parts, plus `test-coupon.stl`. Already turned for the printer |
| `step/` | the same 27 parts in their place in the model (Z up, front is -Y) |
| `datacool-model.glb` | whole model in metres, Y up. Nodes: `Base` and `Deck` |
| `wiring.csv` | every wire: from, to, colour, length to cut |
| `check-report.json`, `renders/` | results and pictures |

Run `python build.py` (about 2 minutes), then `python render.py`. Python needs `numpy`. Sculta runs on Node from `tools/`.

To move scenery, edit the lists under `DECK PATTERN` in `src/2_deck.sculta`, and `KEYS` in `build.py`.

## Size

400 x 160 mm. The base is 44 mm high and the deck top is at 47 mm. Both are 10 mm higher than in the Pico version.
The jack stands 2 mm out at the back. The displays stand 1 mm out at the front.

Height of the electronics: floor 3, gap 3.5, Uno 1.6, header 8.5, shield header 2.5, shield 1.6, pin base 2.5, plug 14, wire bend 4. That comes to 41.3 mm. The deck underside is at 44 mm.

## Power

- The DC jack feeds the LED strips directly, through a 2-way plug and two lever connectors.
- The jack also feeds the shield's blue screw terminal. That powers only the two displays.
- **Take the SEL jumper off the shield. Keep it off.**
- The Uno runs from its USB port. Use a computer or a phone charger.
- So the model needs two cables: the 5 V supply and USB. With SEL off, they never join at 5 V. Only ground is shared. Both can be plugged in together.
- Plug in the 5 V supply first, then USB.
- Never plug the supply into the Uno's own black jack. The base wall covers it.

Why: with SEL on, the outside 5 V also feeds the Uno's 5 V pin. The [shield seller](https://protosupplies.com/product/sensor-shield-v5-0/) says not to use the terminal with SEL on, because it may do damage. The [community schematic](https://github.com/lonelycorn/uno-sensor-shield) shows the same connection. [Arduino](https://docs.arduino.cc/retired/boards/arduino-uno-rev3-with-long-pins) advises against feeding the 5 V pin.

One cable would work with SEL on, but only if USB is **never** plugged in at the same time. A mistake could push current into the computer. It is not the recommended way.

No current rating was found for the shield's 5 V track. That is why the strips do not take power from the shield.

38 LEDs at full white draw about 2.3 A. The power plug is rated 3 A per contact with 22 AWG wire. Use a 5 V supply and a jack rated 3 A or more. Limit brightness in the firmware as well.

## Pins

| Pin | Goes to |
| --- | --- |
| D2, D3 | data centre display CLK, DIO |
| D4, D5 | city display CLK, DIO |
| D6, D7 | red tube, blue tube |
| D8, D9 | tank LEDs, city LEDs (may move) |

D2 and D4 use a 3-pin plug (G, V, S). D3 and D5 use a 1-pin plug on S. D6 with D7, and D8 with D9, use 2-pin plugs on S.

## Things to buy

| Item | Number |
| --- | --- |
| Arduino Uno R3 | 1 |
| Sensor Shield V5.0 | 1 |
| TM1637 4-digit display | 2 |
| WS2812B strip, 60 per metre, 10 mm wide | 1 m (38 LEDs used) |
| DC-022 panel jack, 5.5 x 2.1 mm, 3 A or more | 1 |
| 5 V supply, 3 A or more | 1 |
| USB-B cable, and a charger if there is no computer | 1 |
| 1000 uF 10 V capacitor, 10 x 20 mm | 1 |
| 330 ohm resistor and heat-shrink | 4 |
| Lever connector, 5-way (WAGO 221-415) | 2 |
| JST SM 2-way plug pair, 22 AWG wires | 1 |
| Female Dupont housings: four 1x3 or 1x4 for the displays, two 1x1, two 1x2 | 8 |
| Cable ties, 2.5 mm wide | about 12 |
| Clear tube, 16 mm outside, 12 mm inside, 200 mm long | 2 |

The Dupont housings are: two 1x3 and two 1x1 at the shield, two 1x4 at the displays, two 1x2 for LED data.
No screws or inserts are needed. The jack keeps its own nut. The shield terminal has its own two screws.
For the tank, only if it stays: 2 mm acrylic (two 64 x 50, two 34 x 50), two tinted sheets 59.4 x 36 mm, 300 mm of 2 mm copper wire.

## Printing

- 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15 % infill. No supports.
- **PETG:** `Snap_key` (print 29), `Deck_latch` (4), `Uno_latch` (2) and the coupon. Print them solid and lying flat, as exported.
- PLA or PETG for everything else. The 4 tube collars are better in PETG, because they spring open.
- Largest part: 207 x 160 mm. The strip carriers are 202 mm long. All fit a 220 mm bed.
- **Print `test-coupon.stl` first.** It has key holes, latch slots and dovetails at gaps of 0.15, 0.2 and 0.3 mm (1, 2 and 3 dots). It also has one of each clip.
- Put the gap that fits best into `C_KEY`, `C_SLOT` and `C_DOVE` in `src/0_common.sculta`. Then run `build.py` again.

## How parts are held

| Joint | How |
| --- | --- |
| Deck to base | 4 latches. A lip inside the wall takes side loads |
| Base halves | 3 upright dovetails, locked by 2 snap keys |
| Deck halves | splice bar on two dovetail ribs, locked by 2 snap keys |
| Uno | fixed lip on the left, 2 latches on the right, 4 pins, solid stops at both ends |
| Displays | clamp frame, 2 snap keys each |
| Hall, tube post, tank foot, plant room, city rows | snap keys from under the deck |
| Lever connectors | bar with 1 snap key |
| LED strips under the deck | slide into tunnels in the deck |
| Exchanger core | slides in grooves. The deck closes the end |
| Street pipes | their ends sit under the building walls |
| Tubes | split collars |
| Tank walls | stand in a groove. The lid lifts off |

Not a snap: the DC jack nut (it comes with the jack), the shield terminal, the cable ties, the collars (spring fit) and the tank lid (it only rests, so the tank must stay upright). Strip carriers are held by a loose fit and their wires. They can slide out to the left.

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

1. Push the 4 deck latches and 2 Uno latches up through the floor until they click.
2. Fit the displays and clamp frames. One snap key at each end.
3. Lower the right base half onto the dovetails of the left half. Push in 2 snap keys from the left.
4. Take the SEL jumper off the shield. Solder two red wires to the jack's centre tab and two black wires to the other tab. Fit the jack.
5. Tilt the Uno. Put its left edge under the lip, then press the right side down until both latches click. Press the shield on.
6. Tie the capacitor to its saddle. Put its legs and the two supply wires in the blue terminal. The stripe goes to GND.
7. Plug in the displays. Tie the wires down. Tie the black half of the power plug to its cradle.
8. Join the deck halves. Slide the splice bar on from the front. Push in 2 snap keys.
9. Solder leads to the LED strips. Put each 330 ohm resistor in its green wire, under heat-shrink. Slide the strips into the deck tunnels.
10. Fit the two lever connectors, wires and bar. Fit the bar with the levers closed.
11. Fit the scenery. Tubes go into the hall before the plant room goes on. The tank foot goes in after the tubes.
12. Plug in the two data plugs and the power plug. Lower the deck and press until all 4 latches click.

To open it: unplug the supply and USB. Press the two latch pads at one end, front and back, and lift that end a little. Do the same at the other end. Lift straight up.
**Do not lift more than 60 mm before unplugging.** The shortest lead goes tight at 73 mm. Pull the power plug first, then the two data plugs.

Hold the shield down with a finger when you pull a plug off it.

To remove a snap key, squeeze its two tips through the part, or pull the head with pliers. Expect to replace it.

## Merged parts

| Merged | Result |
| --- | --- |
| 3 fan caps, now cut into the hall roof | 3 fewer parts |
| Blade rack, now part of the tank foot | 1 fewer part, and no acrylic floor to cut |
| 3 strip trays, now tunnels in the deck | 3 fewer parts and 6 fewer clips |
| 6 buildings, now 2 rows | 4 fewer parts and 4 fewer clips |

Not merged:

- Spinning fans: the hall prints on its back, so each fan would start in mid-air.
- Deck latches as part of the base: the arms would stand up and could snap between layers. An arm lying in the wall needs supports.
- Exchanger core: it would lose its amber colour. It needs no clip anyway.

There are 24 large printed parts, down from 34. There are also 35 small clips.

## For the website

- Everything on the deck is 10 mm higher. The deck top is at 47, the red tube at 101, the blue tube at 73.
- The display centres are 5 mm higher, at 22.
- `Base`, `Deck`, all `LED_*`, `Bubble_*`, `Condenser_coil`, `Display_digits_L/R` and `Window_paper_*` are still there.
- Gone: `Building_1` to `6` (now `City_row_back`, `City_row_front`), `Fan_cap_*`, `Blade_rack`, `Tank_floor`, `Strip_tray_*`, all Pico, breadboard, buffer and diode parts, and all screws and inserts.
- The material names `pcb_green` and `brass` are no longer used.

## Open questions

- **Nothing has been printed.** Fits, holding force, wear and strength are not proven.
- **Shield positions.** No drawing was found. Row, terminal and header positions are scaled from a photo, about 0.5 mm. Shops list the board at about 57 x 57 mm. The photo gives 55.3 x 56.2 mm. Clones differ. Measure yours.
- **Uno.** Board, holes, USB and jack positions are from the [Arduino data sheet](https://docs.arduino.cc/resources/datasheets/A000066-datasheet.pdf). One hole (13.97 mm) and the outlines of USB and jack are scaled from that drawing. Heights of USB (11 mm), headers (8.5 mm) and plugs (14 mm) are common values without a proper source.
- **USB plug.** The wall opening is 14 x 13.8 mm. It was checked with a 12 x 11.5 mm plug body. Plug sizes vary.
- **JST SM 2-way.** Its width is the 3-way data sheet size minus one 2.5 mm pitch.
- **Display boards.** 42 x 24 mm comes from shop pages.
- **City LEDs.** The 2nd and 4th LED in each city strip sit under solid deck.
- **Two cables.** If one cable matters more than the safety margin, see Power.
- **Labels.** The wall has no labels for USB or 5 V. Use stickers.
