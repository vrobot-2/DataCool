# Build checklist

Work from top to bottom and tick each box. The diagram is [wiring.svg](../app2d/public/mockup/wiring.svg); full notes are in the [build guide](cad/README.md).

## Pick your tubes first

- **Clear tubes:** buy one, cut two pieces, and print a white sleeve for each.
- **Printed tubes:** print `Light_tube.stl` twice in white. Then skip the clear tube, the cutting and the sleeves.

Steps marked *clear* or *printed* are only for that choice.

## 1. Buy

Links and prices are in [SHOPPING.md](SHOPPING.md).

- [ ] Arduino Uno R4 WiFi
- [ ] USB-C cable, and a USB charger rated 5 V, 1 A or more
- [ ] 2 TM1637 displays, 0.36 inch (the 6-pack leaves 4 spares)
- [ ] WS2812B LED strip, 5 V, 60 per metre, 10 mm wide
- [ ] Jumper wires, 30 cm, mixed ends
- [ ] 330 Ω resistor
- [ ] 10k linear potentiometer (marked B10K), 6 mm shaft, M7 thread. A nut and a knob probably come with it
- [ ] Knob for a 6 mm shaft, at most 16 mm wide, only if the ones with the dial do not fit
- [ ] *Clear:* clear tube, 16 mm outside, 12 mm inside
- [ ] Copper-coloured wire, 3 mm, soft enough to bend by hand (310 mm is used)
- [ ] White full-sheet sticker paper that suits your printer
- [ ] 4 stick-on rubber feet, 0.5 inch (13 mm) wide, 0.1 inch (2.5 mm) tall
- [ ] Have ready: grey and white PLA, soldering iron and solder, multimeter, electrical tape or heat-shrink for bare joints, craft knife. No glue

## 2. Test first

- [ ] Print a small grey square 0.45 mm thick and hold an LED behind it. If the light is too dim, stop and change the tank wall first
- [ ] Plug in the Uno and open [datacool.ino](arduino/datacool/datacool.ino) in the Arduino IDE
- [ ] In Boards Manager, install **Arduino UNO R4 Boards**. In Library Manager, install **Adafruit NeoPixel**
- [ ] Choose board **Arduino UNO R4 WiFi** and its port, then **Upload**. First a start-up show of about 6 seconds, then bubbles rise on the board's own LED matrix. `BOOT` at the top of the program sets its length, 0 turns it off
- [ ] Unplug the Uno
- [ ] **Measure before printing the base:** the thickness of the Uno's board (the model expects 1.0 mm), and the dial: thread 7 mm, body at most 18 mm, tab 7.8 mm from the shaft. If one differs, change it first: see [Not proven](cad/README.md#not-proven)

## 3. Print

For a smooth finish, use the settings in the [build guide](cad/README.md#printed-parts).

Easiest: open [datacool-p2s.3mf](print/datacool-p2s.3mf) in Bambu Studio. All parts lie on five plates with the settings below already made. Press **Slice**, look at the preview, then print. Bed: **Textured PEI**. Filament 1 is white, filament 2 is grey. Bambu Studio warns that the bed is warm for PLA: open the door or the lid.

| Plate | Time | Plastic |
|---|---|---|
| White 1: base and bottom plate | 5 h 02 min | 184 g |
| White 2: stand, sleeves, bending guide | 2 h 47 min | 63 g |
| Grey 1: tank and cooler | 7 h 26 min | 135 g |
| Grey 2: panels and covers | 1 h 27 min | 39 g |
| Optional: printed tubes and dial nut | 1 h 04 min | 12 g |

Times and weights are Bambu Studio's own estimates. With printed tubes, delete the two sleeves from White 2. Delete the parts you do not need from the optional plate.

- [ ] Data center tank, `Tank.stl`: **grey**, no supports, wall generator set to Arachne
- [ ] Outdoor cooler, `Cooler.stl`: **grey**, no supports
- [ ] In the slicer preview, the 12 round spots in the tank wall are filled in, not holes
- [ ] Base, `Base_shell.stl`: **white**, no supports
- [ ] *Clear:* tube sleeve test: in the slicer, cut `Tube_sleeve.stl` down to its lowest 15 mm and print it in **white**, standing on end, with a brim, Arachne on. It should slide into the clear tube with a light push, the strip should slide under its lips, and an LED should glow through it. Too dim or too tight: see the [build guide](cad/README.md#tube-sleeves)
- [ ] *Clear:* then the full `Tube_sleeve.stl`, **2 copies**, same settings, no supports
- [ ] *Printed:* tube test: print the lowest 15 mm of `Light_tube.stl` in **white**, standing on end, with a brim, Arachne on. The strip should slide under its lips, and an LED should glow through the thin side
- [ ] *Printed:* then the full `Light_tube.stl`, **2 copies**, same settings, no supports. It should press into the holders at the back of the tank and cooler
- [ ] Back panels, `Panel_tank.stl` and `Panel_cooler.stl`: **grey**, lying flat as they load, no supports
- [ ] Bottom plate, `Bottom_plate.stl`: **white**, lying flat as it loads, with a brim if the corners lift, no supports
- [ ] Coil clip covers, `Grip_cover.stl`: **grey**, **4 copies**, lying as they load, with a brim, no supports
- [ ] Tube joint covers, `Joint_cover.stl`: **grey**, **2 copies**, lying flat with the pins up, no supports
- [ ] Only if no nut came with the dial: `Dial_nut_print.stl`, three trial rings with 1, 2 and 3 notches, any colour, full walls
- [ ] **Cut the four small tabs** at the back of the tank and the cooler, two on each, with a craft knife. Each one joins the tip of a spring arm to the wall above it. They are only there for printing. Now each arm can bend
- [ ] Side stand, `Stand.stl`: **white**, lying on its side as it loads, no supports
- [ ] Wire bending guide, `Wire_guide.stl`: any colour, no supports
- [ ] The tank and the cooler push into the base and come out again
- [ ] One display clicks into its window: top edge first, leaning about 15 degrees, then swing it forward until both clips close
- [ ] Sticker sheet, [labels.pdf](../app2d/public/mockup/labels.pdf): both pages sideways, 100%, and the check line on page 1 measures 10 cm

## 4. Displays

- [ ] USB is unplugged
- [ ] Find CLK, DIO, VCC and GND **printed on the back of each display**
- [ ] Set the multimeter to DC volts, plug in USB, and check that ICSP pin 2 reads 5 V to GND. Unplug again

| Display pin | Chip display (left) | Water display (right) |
|---|---|---|
| CLK | D2 | D4 |
| DIO | D3 | D5 |
| VCC | IOREF | ICSP pin 2 |
| GND | GND beside D13 | GND on the power side |

- [ ] Chip display wired as in the table
- [ ] Water display wired as in the table
- [ ] VCC and GND checked a second time on both. Swapping them can kill a display
- [ ] Plug in USB: the left shows about 65°C and the right about 40°C. With no dial yet, the numbers may wander. Unplug

## Load dial

- [ ] Fit the sticker first (see part 6). Push the dial up through its round hole from inside, pins to the back, then tighten the nut on top. No nut: measure the neck. If it is 7 mm outside, try the printed rings, tightest first (1 notch), wide side of the hole down. Use the tightest one that goes on by hand, do not force it. If none holds, buy a nut that fits the thread you measured. The rings are an estimate for an M7 x 0.75 thread and are not tested
- [ ] Solder three wires to its pins. Seen from the front, the left pin goes to **D8**, the middle to **A5**, the right to **D7**
- [ ] Turn it fully left, then push the knob on with its mark at the thinnest line of the LOAD scale
- [ ] Plug in USB: turning right gives more and faster bubbles, and both numbers slowly rise. Wrong way round: swap D7 and D8. Unplug

## 5. Lights

- [ ] Cut the LED strip into 5 pieces of 4 LEDs, only on the cut lines
- [ ] Lay them out in order: tank left, tank middle, tank right, red tube, blue tube
- [ ] The arrows on every strip point from IN to OUT
- [ ] Solder 5V to 5V, OUT to IN and GND to GND between strips, using the lengths in [wiring.csv](cad/wiring.csv)
- [ ] Put the 330 Ω resistor in the wire from D6 to the first strip's IN
- [ ] Join 5V and GND on the first strip to the Uno's 5V and GND
- [ ] Meter check: no connection between 5V and GND
- [ ] Cover every bare joint with electrical tape or heat-shrink
- [ ] Plug in USB: white dots run through the tank strips, then red and blue run along theirs. Unplug
- [ ] If the Uno keeps restarting, use a stronger charger, or change `LED_LIMIT_MA` to 150 in the program and upload it again

## 6. Put it together

- [ ] Stick on the front sticker: cut the outline, both windows and the round hole for the dial, crease it, line the crease up with the top front edge, then smooth it down
- [ ] Cut out the 4 server strips. Stick each into the shallow bed on the left of a server front: 01 on the left server, then 05, 09 and 13
- [ ] Put the plugs on each display, then click it into its window with the digits upright
- [ ] Press the display wires into their slots in the base
- [ ] Hold the Uno parts down, front end about 10 mm lower. Slide the USB-C socket and round jack into their openings, then swing the front edge up onto the 4 pins until the clip clicks over it. No glue. To take it out, pull the clip's tab away from the board with a fingertip or a screwdriver
- [ ] Keep the wires clear of the LED matrix: it shows through the window in the bottom plate
- [ ] Slide the 3 tank strips in from the back, LEDs facing the front, left edge under the lip first. Press the right edge in until it clicks behind the three small nubs. No tape
- [ ] *Clear:* cut two tubes, 79 mm each, and smooth the ends
- [ ] *Clear:* push a white sleeve into each tube
- [ ] Slide the strips under the lips in the sleeves or printed tubes: blue through the red tube first, then into its own, then red. LEDs face the thin curved side
- [ ] Feed the 3 LED wires down through the hole in the deck, then push the tank and the cooler into the base
- [ ] Push both tubes through the two joint covers, one at each end, and leave them about 12 mm in from the ends. They are loose. The side with the short pins faces the wall
- [ ] Turn the thin curved side to the front, then press both tubes in from the back together until they snap. Then slide each cover out to its wall and press it in until it sits flat
- [ ] Cut 310 mm of copper wire. Bend it on the guide: START, around 1, lift it over bar 2, around 2, then trim at CUT
- [ ] Hold the coil level in front of its grips and push it straight in until each run clicks, lowest run first. Press right at the grips
- [ ] Push a clip cover over each of the 4 grips from the front until it clicks
- [ ] Plug all the wires into the Uno again, using the diagram

## 7. Final check

- [ ] No bare metal touches anything else
- [ ] Plug in USB. Start-up show: the matrix fills, a line runs round both displays and all their segments light up, the tank fills with light, red runs out and blue comes back, and the numbers climb from 20. Anything that stays dark has a bad connection
- [ ] After it, both displays, the dial and all 20 lights work
- [ ] Tip the model back: bubbles, then a snowflake, show through the bottom window
- [ ] After 10 minutes, nothing is hot or smells
- [ ] Unplug. Press the bottom plate into the base until all 5 arms click, then stick the 4 rubber feet into the round recesses
- [ ] Push the back panels onto the tank and the cooler
- [ ] Scan the QR code on the card with a phone. Stick the card into the bed on the side stand
- [ ] Carry it by the base, never by the tubes
