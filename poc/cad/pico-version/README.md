# DataCool printable model

Real parts for the tabletop model. It is a dry demo. No liquid goes in it.
The CAD is made with Sculta 0.5.1. No other CAD tool is used.

## Files

| Path | What it is |
| --- | --- |
| `src/0` to `src/4` `.sculta` | the design, written by hand |
| `src/5_wiring.sculta` | wires, LEDs and screws, written by `build.py` |
| `build.py`, `checks.py`, `render.py` | wire routes, checks and exports, pictures |
| `stl/` | 34 printed parts, already turned the right way up for the printer |
| `step/` | the same 34 parts, in their place in the model (Z up, front is -Y) |
| `datacool-model.glb` | whole model in metres, Y up, same origin as `model.js`. Nodes: `Base` and `Deck` |
| `wiring.csv` | every wire: from, to, colour, length to cut |
| `check-report.json` | check results |
| `renders/` | pictures |

Run `python build.py`, then `python render.py`. Python needs `numpy`. Sculta runs on Node from `tools/`.

## Print settings

- PLA or PETG, 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15 % infill. Use 4 walls for the bases and the splice bar.
- No supports. The longest bridges are the plant room roof (27 mm) and the building roofs (21 mm).
- Largest part: 203 x 160 mm. The strip carriers are 202 mm long. Both fit a 220 mm bed.
- The STL files are already turned. Print each file once.

| Part | Goes on the bed |
| --- | --- |
| Base halves | floor |
| Deck halves, tank lid, fan caps | top face |
| Data hall | back wall |
| Tube post | left face |
| Collars | end |
| Strip carriers | flat face |
| Exchanger core | back plate |
| Buildings, plant room | open side |
| Splice bar, trays, foot, blade rack, pipes, clamps | flat side, as exported |

Print one collar, one building and the splice bar first. They test the fits.

## Holes and gaps

- M3 brass inserts (4.6 mm outside, 5.7 mm long): 4.2 mm hole. Use 4.0 mm if your printer makes holes large.
- M3 screws: 3.4 mm hole. M2 screws: 2.4 mm hole, 1.7 mm hole where they bite.
- Tubes in the hall, post and plant room: 0.2 mm gap all round.
- Collars: 15.8 mm bore on a 16 mm tube, so they spring on. This is the only planned overlap.
- Base joint: 0.25 mm gap.

## Things to buy

| Item | Number |
| --- | --- |
| M3 x 8 button head screws (deck 8, splice bar 6) | 14 |
| M3 x 10 button head screws (base joint) | 3 |
| M3 x 5.7 brass inserts | 17 |
| M2 x 8 self-tapping screws | 26 |
| M2 x 6 self-tapping screws (tank foot 4, strip trays 6) | 10 |
| JST SM 3-way pairs (SMP-03V-BC and SMR-03V-B) with contacts | 4 |
| Cable ties, 2.5 mm wide | about 20 |
| 2 mm clear acrylic: two 64 x 50, two 34 x 50, one 60 x 34 mm | 1 set |
| 1 mm blue tinted sheet, 59.4 x 36 mm | 2 |
| 2 mm copper wire | about 300 mm |

The electronics are in the main parts list. Never use M2 x 8 in the tank foot or the strip trays. It is too long there.

## Assembly order

1. Press the inserts in with a soldering iron: 8 in the base posts, 3 in the right base joint, 6 in the splice bar.
2. Fit both displays, then the clamp frames. Do this before fitting the breadboard, so a screwdriver fits.
3. Slide the base halves together. Fit three M3 x 10 screws from the left.
4. Fit the DC jack, breadboard, capacitor and wiring. Tie the wires to the blocks.
5. Tie the base half of each connector (SMP, black) into its cradle.
6. Join the deck halves with the splice bar. The pins line them up.
7. Glue the exchanger core into the plant room. Put tracing paper in the buildings.
8. Screw on the hall, tank foot and buildings from below. **Leave the plant room and the tank off.** Press the fan caps in.
9. Stick each LED strip to its tray. Solder the leads. Screw the trays under the deck.
10. Stick the tube strips to the carriers. Solder the leads. Slide each carrier into its tube from the left.
11. Put on each tube, in this order from the left: collar, post (shared by both tubes), collar.
12. Push the left ends into the hall, about 30 mm too far.
13. Lower the plant room straight down. Screw it on from below.
14. Slide the tubes right, into the plant room. Screw the post down. Push the collars against the walls.
15. Feed the tube leads through the deck slot. Crimp the connectors on after that. Tie the leads under the deck.
16. Build the tank and stand it in the foot. Bend the coil ends after they are through the lid.
17. Plug in the four connectors. Lower the deck. Fit the 8 screws.

The plant room must go on after the tubes. The tubes are 200 mm long and the gap between the walls is 161 mm.

To open it: undo the 8 screws, lift the deck straight up, and unplug the connectors.
**Do not lift more than 70 mm before unplugging.** The shortest leads go tight at 80 mm.

The Pico USB port is reached through the slot in the left wall. The deck can stay on.

## Changes from the visual model

| Change | Why |
| --- | --- |
| Breadboard, Pico and buffer moved about 93 mm left | USB was about 100 mm from the wall. Now a plug reaches it |
| Displays raised 3 mm | the 24 mm board hit the floor |
| Clamp frame behind each display | boards vary. It holds boards up to 45 mm wide with any hole pattern |
| DC jack hole is 12.4 mm, not 8.2 mm | a DC-022 jack has a 12 mm thread |
| Capacitor moved, now in rail rows 24 and 25 | it hit the jack. Same connections |
| Base joint: inner walls, two keys, three M3 screws | the halves only touched before |
| Deck joint: splice bar with pins and six M3 screws | same. A lap joint in a 3 mm deck is too thin |
| Bigger screw posts | the old 8 mm posts were thin around an insert |
| Tubes moved 6 mm right | the leads had 4 mm to turn beside the tank. Now they have about 10 mm |
| Tube post moved 27 mm left, foot made one-sided | it hit the splice bar and hid an LED. It now prints flat |
| Collars are split rings | they hold the tubes. No glue needed |
| New strip carriers in the tubes | a 10 mm strip fits a 12 mm bore but had nothing to stick to |
| New strip trays under the deck | the LEDs face up, so the strips had nothing to stick to. Some LEDs hit the deck |
| Round light holes under the buildings (16 mm) | leaves room for screws |
| Front city strip is fed from the back strip pads | it had no wires. Both rows show the same five pixels |
| Tank foot has a light window. Tank has a clear floor | the solid foot blocked the tank light |
| Tank strip moved 4 mm forward, blades 3.5 mm back | the blades covered the LEDs. Now they shine up in front of the blades, through the beads |
| "Fluid" is two tinted sheets | a solid block cannot share space with the blades |
| Coil ends leave through the lid | they ran through the tank wall and into the LED tubes |
| Blades are one printed rack, beads are glued to the front sheet | they were floating |
| Street pipes are two flat printed strips | the rods crossed through each other |
| Exchanger plates are one printed insert | loose plates had no support |
| Unused deck hole under the plant room removed | nothing passed through it |
| Four JST SM connectors, cable-tie blocks, slack in the leads | so the deck comes off |

The pin map and signal connections have not changed.

## For the website

- Move the `Deck` node to lift the deck. The deck half of each connector and its leads move with it.
- LEDs are `LED_red_01` to `12`, `LED_blue_01` to `12`, `LED_tank_01` to `04`, `LED_city_back_01` to `05` and `LED_city_front_01` to `05`.
- Equal parts share one mesh and one material. Clone the material before lighting LEDs one by one.
- `Bubble_01` to `20` and `Condenser_coil` are separate, so boiling can be animated.
- `Display_digits_L` and `Display_digits_R` are fixed. Hide them if the page draws its own numbers.

## Open questions

- **Power.** 38 LEDs at full white can draw about 2.3 A. One DC-022 data sheet says 1 A. One breadboard maker says 2 A. Buy a jack rated for 3 A or more, and limit LED brightness in the firmware.
- **Display holes.** No drawing was found. 42 x 24 x 12 mm and 38 x 20 mm come from shop pages. The clamp avoids the holes. Boards taller than 24 mm need a check.
- **Not confirmed by a data sheet:** LED strip thickness (0.4 mm plus 1.6 mm LEDs), capacitor size (10 x 20 mm), wire outside diameters, tube tolerance, chip positions on the Pico. Measure your parts first.
- **Breadboard.** Modelled at 82.6 x 55 x 9.3 mm. Boards up to 84.3 mm long fit. The lips stop it sliding. Its own foam tape holds it down.
- **JST SM.** Sizes are from the JST data sheet. The small side latches are not modelled.
- **Wire lengths.** They follow the modelled path plus stripping. Add 10 mm if unsure.
- **Walls.** All walls are designed at 1.6 mm or more. There is no automatic wall check.
- **Capacitor legs.** The routes are 24 and 35 mm long. If the legs are shorter, solder on sleeved wire.
- **City LEDs.** The 2nd and 4th LED in each city strip sit under solid deck. Turn them off in the firmware to save current.
- **Not tested.** Nothing has been printed. Strength, screw grip and snap fits are not proven.
- **Look.** The red, green and black tube leads show beside the tank. A black sleeve would hide them. Labels on the deck and front are not modelled. Use stickers.
