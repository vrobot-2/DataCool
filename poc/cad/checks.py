"""Checks and exports. Run through build.py."""
import json, os, re
import numpy as np
import build as B
from meshcheck import read_stl, manifold, pieces, overhangs

PRINT = {'Base_shell': ('180,0,0', 'upside down, deck on the bed'), 'Tank': ('0,0,0', 'upright, grey'), 'Cooler': ('0,0,0', 'upright, grey'), 'Sleeve_red': ('0,90,0', 'standing on end, white, print two'),
         'Panel_tank': ('-90,0,0', 'outside on the bed, grey'), 'Panel_cooler': ('-90,0,0', 'outside on the bed, grey'), 'Bottom_plate': ('0,0,0', 'outside on the bed, white'), 'Grip_cover_1': ('90,0,0', 'front on the bed, grey, print four'), 'Joint_cover_1': ('0,90,0', 'lying flat, grey, print two'), 'Stand': ('0,90,0', 'lying on its side, white')}
FILE = {'Sleeve_red': 'Tube_sleeve', 'Grip_cover_1': 'Grip_cover', 'Joint_cover_1': 'Joint_cover'}   # both sleeves are the same print
# meant to bite: crush ribs on the foot, front bumps on the display boards, spring arms on the tubes, pins of the joint covers in the walls
INTENDED = {('Joint_cover_1', 'Tank'), ('Joint_cover_2', 'Cooler'), ('Tank', 'Joint_cover_1'), ('Cooler', 'Joint_cover_2'), ('Base_shell', 'Display_board_L'), ('Base_shell', 'Display_board_R'), ('Base_shell', 'Tank'), ('Base_shell', 'Cooler'), ('Tank', 'Tube_red'), ('Tank', 'Tube_blue'), ('Cooler', 'Tube_red'), ('Cooler', 'Tube_blue'), ('Sleeve_red', 'Tube_red'), ('Sleeve_blue', 'Tube_blue'), ('Panel_tank', 'Tank'), ('Cooler', 'Panel_cooler')}
# way in for the displays: tilt in degrees, z, y from the seated place. Found by a search over all tilts and places
WAY = [(1.5,.02,.2), (3,.1,.4), (4.5,.1,.6), (6,.1,.8), (7.5,.2,1), (9,.2,1), (9,.1,.4), (10.25,0,-.2), (11.75,-.1,-.8), (13.25,-.3,-1.4), (14.75,-.5,-2), (14.25,-1,-2.6), (12.75,-1.6,-3.2), (11.25,-2.2,-3.8), (9,-3.1,-4.7), (6,-4.3,-5.9), (3,-5.5,-7.1), (0,-6.7,-8.3), (0,-9.1,-10.7), (0,-11.5,-13), (0,-14,-13)]
# slide_clear returns the smallest gap on the way, below zero when it collides
ASSERTS = '''
_top = add([Tank, Cooler])
_tk = _core | intersect(bx(-130,30,0,130,-60,60))
_co = _core | intersect(bx(30,130,0,130,-60,60))
# Uno: sockets first, front end down, then swing up onto the pins. t = tilt in degrees about the board's back edge, s = how far it still has to go back
_uno = add([Uno_board, Uno_usb, Uno_jack, Uno_headers, Uno_wifi])
def upose(p,t,s) = p | move(0,UZ,-UY) | rot(t,0,0) | move(0,-UZ,UY) | move(0,-s*cos(t*0.0174533),-s*sin(t*0.0174533))
_fixed = _bnosnap | add(_clips) | add(_bumpsd)
#UNO#
assert clearance(_uno, Base_shell) >= 0, "Uno seated"
# its snap. usnap(d) = the bar bent to the front by d. A board 1.6 thick reaches 0.6 further down and bends the bar a little
_b10 = extrude2d([(7.5,-SE),(41.3,-SE),(41.3,-SE+20),(7.5,-SE+20)],UY-1,UY)
_b16 = extrude2d([(7.5,-SE),(41.3,-SE),(41.3,-SE+20),(7.5,-SE+20)],UY-1.6,UY)
assert slide_clear(_b10, usnap(0), dir=(0,0,-1), dist=0.12) < 0, "a board 1.0 thick has less than 0.12 of play in the snap"
assert clearance(_b16, usnap(0)) < 0, "control: a board 1.6 thick bends the bar"
assert clearance(_b16, usnap(0.56)) >= 0, "a board 1.6 thick is held with the bar bent 0.56"
assert slide_clear(_b16, usnap(0.56), dir=(0,0,-1), dist=0.12) < 0, "and has less than 0.12 of play"
assert slide_clear(_b10, usnap(1.1), dir=(0,0,-1), dist=4) < 0, "control: a board 1.0 thick has to push the bar at least 1.1 to the front to get out"
assert slide_clear(_b16, usnap(1.1), dir=(0,0,-1), dist=4) < 0, "control: a board 1.6 thick too"
assert slide_clear(_b10, usnap(SNAP_E+0.02), dir=(0,0,-1), dist=20) >= 0, "bent by the length of the hook it lets go"
assert slide_clear(_b16, usnap(SNAP_E+0.02), dir=(0,0,-1), dist=20) >= 0, "bent by the length of the hook it lets go, 1.6 thick"
_bar = usnap(SNAP_STOP) | intersect(bx(SX-SNAP_L/2,SX+SNAP_L/2,0,40,-60,60))
assert clearance(_bar, _bnosnap) >= -0.001, "the bar bends 1.5 before it meets the stop"
assert slide_clear(_bar, _snapends, dir=(0,-1,0), dist=0.1) < 0, "control: the stop"
assert clearance(usnap(0) | intersect(bx(SX-SNAP_L/2+0.5,SX+SNAP_L/2-0.5,0,40,-60,60)), _bnosnap) >= 0.45, "the bar stands free of the posts, so it does not stick to them when printed"
_near = add([Uno_headers, Uno_icsp_pins, Uno_chip, Uno_wifi, Plug_ICSP_5V, Plug_A5, Plug_D2])
assert clearance(usnap(0), _near) >= 0.5, "the snap clears headers, pins, plugs and chips"
assert clearance(_bar, _near) >= 0.5, "also when bent"
assert clearance(add([usnap(0), _bar, _snapends]), add([Display_L_CLK, Display_L_DIO, Display_L_VCC, Display_L_GND, Display_R_CLK, Display_R_DIO, Display_R_VCC, Display_R_GND, Dial_high, Dial_low, Dial_wiper, Lead_5v, Lead_gnd, Data_a, Data_b, Bottom_plate])) >= 3, "the snap stays 3 away from every wire and the bottom plate"
assert clearance(usnap(0), bx(18.8,33.6,-5,29,UZ+34.35,UZ+57.5)) >= 5, "the snap stays out of view of the LED matrix"
assert clearance(_snapends, _uno) >= 0.3, "the ends of the bar and the stop clear the board"
assert slide_clear(_uno, Base_shell, dir=(0,0,-1), dist=0.5) < 0, "control: the Uno cannot drop"
assert slide_clear(_uno, Base_shell, dir=(0,-1,0), dist=1) < 0, "control: the pins stop the Uno moving forward"
assert slide_clear(_uno, Base_shell, dir=(0,1,0), dist=1) < 0, "control: the pins stop the Uno moving back"
assert slide_clear(_uno, Base_shell, dir=(0,0,1), dist=1) < 0, "control: the posts take the push of the plugs"
assert clearance(Uno_usb, bx(-200,200,-50,100,-60,-BZ-0.001)) >= 0.05, "the USB-C socket does not stick out"
assert clearance(Uno_usb, bx(-200,200,-50,100,-60,-BZ+0.001)) <= 0.15, "the USB-C socket is level with the back"
assert clearance(add([Uno_usb, Uno_jack]), Base_shell) >= PORT_GAP-0.05, "an even gap round both sockets"
assert clearance(bx(UX+8,UX+23,24,34,-95,-BZ-0.05), Uno_jack) >= 10, "the jack leaves room for any USB-C plug"
assert clearance(bx(18.8,33.6,-5,29,UZ+34.35,UZ+57.5), Bottom_plate) >= 2, "the window shows the whole LED matrix"
# displays with their plugs on: see WAY. _bopen = base with the clips held open and without the small bumps
_d = add([Display_board_L, Display_face_L, Display_chip_L, Display_pins_L, Display_plug_L, Display_board_R, Display_face_R, Display_chip_R, Display_pins_R, Display_plug_R])
def pose(p,t,z,y) = p | move(0,46.6,-28) | rot(t,0,0) | move(0,-46.6-z,28+y)
assert clearance(_d | move(0,-0.01,0), _bopen) >= 0, "displays seated"
#WAY#
_d3 = _d | move(0,14,-13)
assert slide_clear(_d3, add([_bopen, _uno]), dir=(0,0,-1), dist=45) >= 0, "displays leave through the bottom"
assert slide_clear(Display_plug_L, add([Base_shell, Display_pins_L, Display_board_L, Display_chip_L]), dir=(1,0,0), dist=6) >= 0, "left plug also goes on in place"
assert slide_clear(Display_plug_R, add([Base_shell, Display_pins_R, Display_board_R, Display_chip_R]), dir=(1,0,0), dist=6) >= 0, "right plug also goes on in place"
# clips: 2 of travel to open, nothing in the way
_co = add([_clips | move(-2.1,0,0) | intersect(add([bx(-105,-95,2,30,20,50), bx(45,56,2,30,20,50)])), _clips | move(2.1,0,0) | intersect(add([bx(-55,-45,2,30,20,50), bx(95,105,2,30,20,50)]))])
assert clearance(_co, add([_bopen, _d, Display_L_CLK, Display_L_DIO, Display_L_VCC, Display_L_GND, Display_R_CLK, Display_R_DIO, Display_R_VCC, Display_R_GND])) >= 0.05, "clips open far enough to free the boards"
# hold, smallest display: body 30.2 x 14.0, board 41.5 x 23.2 x 1.2. It must stop within 0.3 each way
_small = add([bx(DX-15.1,DX+15.1,SILL+0.07,SILL+14.07,47,55), bx(DX-21.25,DX+20.25,6.7,29.9,45.15,46.35)]) | cut([hz(DX-0.5+x,18.3+h,1.3,44,48,24) for x in [-19.2,19.2] for h in [-9.95,9.95]])
assert clearance(_small, Base_shell) >= 0, "smallest display fits between the bumps"
assert slide_clear(_small, Base_shell, dir=(1,0,0), dist=0.15) < 0, "control: stops sideways, right"
assert slide_clear(_small, Base_shell, dir=(-1,0,0), dist=0.15) < 0, "control: stops sideways, left"
assert slide_clear(_small, Base_shell, dir=(0,0,1), dist=0.15) < 0, "control: stops upwards"
assert slide_clear(_small, Base_shell, dir=(0,0,-1), dist=0.15) < 0, "control: stops downwards"
assert slide_clear(_small, Base_shell, dir=(0,-1,0), dist=0.2) < 0, "control: stops forwards"
assert slide_clear(_small, Base_shell, dir=(0,1,0), dist=0.2) < 0, "control: a push on the digits meets the stops"
assert slide_clear(_small, _bopen, dir=(0,1,0), dist=0.2) < 0, "control: the fixed stops alone hold the top edge"
assert slide_clear(_small | intersect(bx(0,120,0,20,40,60)), Base_shell, dir=(0,1,0), dist=0.2) < 0, "control: the clips hold the lower corners"
# largest display: body 30.8 x 14.4, board 42.5 x 24.2 x 1.8. Only the bumps give way
_large = add([bx(DX-15.4,DX+15.4,SILL+0.05,SILL+14.45,46.8,55), bx(DX-21.75,DX+20.75,6.2,30.4,45.01,46.81)])
assert clearance(_large, _bopen | add(_clips)) >= 0, "largest display fits, only the small bumps are pressed flat"
# tank and cooler: straight down into the deck. _core is both without crush ribs and springs
assert slide_clear(_core, Base_shell, dir=(0,0,1), dist=60) >= 0, "scene lowers straight into the deck"
assert slide_clear(_top, Base_shell, dir=(0,0,1), dist=1) < 0, "control: the ribs bite"
assert slide_clear(_core, Base_shell, dir=(0,0,-1), dist=0.3) < 0, "control: the seat stops the scene"
assert slide_clear(_core, Base_shell, dir=(1,0,0), dist=0.5) < 0, "control: located in x"
assert slide_clear(_core, Base_shell, dir=(0,1,0), dist=0.5) < 0, "control: located in z"
assert slide_clear(_tk, Base_shell, dir=(0,0,-1), dist=0.3) < 0, "control: the seat stops the tank"
assert slide_clear(_co, Base_shell, dir=(0,0,-1), dist=0.3) < 0, "control: the seat stops the cooler"
assert slide_clear(Tank, Base_shell, dir=(0,0,1), dist=1) < 0, "control: the tank's ribs bite"
assert slide_clear(Cooler, Base_shell, dir=(0,0,1), dist=1) < 0, "control: the cooler's ribs bite"
assert slide_clear(_co, Base_shell, dir=(1,0,0), dist=0.5) < 0, "control: cooler located in x"
assert slide_clear(_co, Base_shell, dir=(-1,0,0), dist=0.5) < 0, "control: cooler located in x"
assert slide_clear(_co, Base_shell, dir=(0,1,0), dist=0.5) < 0, "control: cooler located in z"
assert clearance(Tank, Cooler) >= 60, "tank and cooler are separate"
assert clearance(_top, Uno_board) >= 3, "foot stays 3 mm above the Uno, room for solder tails"
assert clearance(Base_shell, bx(UX+1.3,UX+3.8,UY+0.1,UY+2.2,UZ+18.3,UZ+64.3) | add([bx(UX+49.5,UX+52.1,UY+0.1,UY+2.2,UZ+26.4,UZ+64.5), bx(UX+21,UX+30,UY+0.1,UY+2.2,UZ+62,UZ+67.8)])) >= 0, "header solder tails clear the frame"
# tubes: up and back along the slots, spring arms pushed open. _core has no bumps
assert slide_clear(Tube_red, _core, dir=(0,0.70711,0.70711), dist=40) >= 0, "red tube slides in from the back"
assert slide_clear(Tube_blue, _core, dir=(0,0.70711,0.70711), dist=40) >= 0, "blue tube slides in from the back"
assert slide_clear(Tube_blue, Tube_red, dir=(0,0.70711,0.70711), dist=40) >= 0, "blue tube passes the red tube"
_fat = add([cx(h+BH,TZ+SZ,8.1,-9.5,69.5,96) for h in [HOT,COLD]])
_thinr = add([cx(h+BH,TZ+SZ,7.9,-9.5,69.5,96) for h in [HOT,COLD]])
assert slide_clear(_fat, _core, dir=(0,0.70711,0.70711), dist=8) >= 0, "16.2 mm tubes also go in"
assert clearance(_thinr | move(0,0.06,-0.23), _core) >= 0, "15.8 mm tubes sit down in the seat"
assert clearance(_thinr | move(0,0.06,-0.23), _bumps) < 0, "control: the arms still press on 15.8 mm tubes"
# test rods 1.2 thinner than the tubes: even these cannot leave
_rod = add([cx(h+BH,TZ+SZ,7.4,-9.5,69.5,96) for h in [HOT,COLD]])
assert clearance(_rod, _top) >= 0, "test rods start free"
assert slide_clear(_rod, _top, dir=(0,0.70711,0.70711), dist=5) < 0, "control: the arms stop the tubes on their way out"
assert slide_clear(_rod, _top, dir=(0,1,0), dist=3) < 0, "control: a straight pull back does not free the tubes"
assert slide_clear(_rod, _top, dir=(0,0,1), dist=3) < 0, "control: tubes stay in upside down"
assert slide_clear(_rod, _top, dir=(0,0,-1), dist=1.2) < 0, "control: tubes carried"
assert slide_clear(_rod, _top, dir=(1,0,0), dist=1) < 0, "control: tubes stopped on the right"
assert slide_clear(_rod, _top, dir=(-1,0,0), dist=1) < 0, "control: tubes stopped on the left"
# strips
_t1 = add([Strip_tank_1, LED_tank_01, LED_tank_02, LED_tank_03, LED_tank_04]) | move(0.5,0,0)
assert slide_clear(_t1, _core, dir=(0,1,0), dist=20) >= 0, "tank strip 1 goes in from the back, then 0.5 to the left. _core has no nubs: the strip bends past them"
_t2 = add([Strip_tank_2, LED_tank_05, LED_tank_06, LED_tank_07, LED_tank_08]) | move(0.5,0,0)
assert slide_clear(_t2, _core, dir=(0,1,0), dist=20) >= 0, "tank strip 2 goes in from the back, then 0.5 to the left. _core has no nubs: the strip bends past them"
_t3 = add([Strip_tank_3, LED_tank_09, LED_tank_10, LED_tank_11, LED_tank_12]) | move(0.5,0,0)
assert slide_clear(_t3, _core, dir=(0,1,0), dist=20) >= 0, "tank strip 3 goes in from the back, then 0.5 to the left. _core has no nubs: the strip bends past them"
_ts = add([Strip_tank_1, Strip_tank_2, Strip_tank_3])
assert clearance(_ts, _top) >= 0, "strips seated behind their nubs"
assert slide_clear(_ts, _top, dir=(1,0,0), dist=0.2) < 0, "control: the nubs stop the strips moving right, out of the lip"
assert slide_clear(_ts | move(0.14,0,0), _top | cut([bx(x-8,x-4,40,120,-15,20) for x in COL]), dir=(0,1,0), dist=0.5) < 0, "control: the nubs alone hold the right edges"
assert slide_clear(_ts | move(0.14,0,0), _top | cut([bx(x+4,x+8,40,120,-15,20) for x in COL]), dir=(0,1,0), dist=1) < 0, "control: the lips alone hold the left edges, even with the strip pushed right"
assert clearance(_nubs, add([Link_12_5v, Link_12_data, Link_12_gnd, Link_23_5v, Link_23_data, Link_23_gnd])) >= 0.3, "the nubs clear the link wires"
_led = add([LED_tank_01, LED_tank_02, LED_tank_03, LED_tank_04, LED_tank_05, LED_tank_06, LED_tank_07, LED_tank_08, LED_tank_09, LED_tank_10, LED_tank_11, LED_tank_12])
_led5 = _led | move(0.5,0,0)
assert slide_clear(_led, _top, dir=(0,-1,0), dist=0.55) >= 0, "LEDs can sit in the thin spots"
assert slide_clear(_led5, _top, dir=(0,-1,0), dist=0.55) >= 0, "also while the strip is 0.5 to the right, going in"
assert slide_clear(_led, _top, dir=(0,-1,0), dist=0.75) < 0, "control: white is left in front of the LEDs"
assert slide_clear(Strip_tank_2, _top, dir=(0,1,0), dist=1) < 0, "control: the lip holds the strip"
assert slide_clear(Link_12_5v, _top, dir=(0,1,0), dist=25) >= 0, "link 12 5v drops in from the back"
assert slide_clear(Link_12_data, _top, dir=(0,1,0), dist=25) >= 0, "link 12 data drops in from the back"
assert slide_clear(Link_12_gnd, _top, dir=(0,1,0), dist=25) >= 0, "link 12 gnd drops in from the back"
assert slide_clear(Link_23_5v, _top, dir=(0,1,0), dist=25) >= 0, "link 23 5v drops in from the back"
assert slide_clear(Link_23_data, _top, dir=(0,1,0), dist=25) >= 0, "link 23 data drops in from the back"
assert slide_clear(Link_23_gnd, _top, dir=(0,1,0), dist=25) >= 0, "link 23 gnd drops in from the back"
assert slide_clear(Strip_red, Tube_red, dir=(-1,0,0), dist=80) >= 0, "strip slides into its tube"
# sleeves
_lit = add([Strip_red, LED_red_01, LED_red_02, LED_red_03, LED_red_04])
assert slide_clear(_lit, Sleeve_red, dir=(1,0,0), dist=80) >= 0, "strip with its LEDs slides through the sleeve"
assert slide_clear(sleeve(HOT,0.01), Tube_red, dir=(1,0,0), dist=80) >= 0, "sleeve slides into its tube, arms pressed in"
assert slide_clear(_lit, Sleeve_red, dir=(0,-1,0), dist=1) < 0, "control: the lips hold the strip on the flat"
assert slide_clear(_lit, Sleeve_red, dir=(0,0,1), dist=1) < 0, "control: the strip cannot shift up"
assert clearance(Sleeve_red, _top) >= 0.2, "sleeve stays clear of the tube holders"
assert clearance(Sleeve_blue, _top) >= 0.2, "sleeve stays clear of the tube holders"
# covers
assert slide_clear(panel_t(-0.1), _top, dir=(0,1,0), dist=20) >= 0, "tank panel pushes on from the back"
assert slide_clear(panel_c(-0.1), _top, dir=(0,1,0), dist=20) >= 0, "cooler panel pushes on from the back"
assert clearance(panel_t(-0.1), Base_shell) >= 0.2, "tank panel clears the deck"
assert clearance(Panel_tank, _top) < 0, "control: the forks grip"
assert clearance(Panel_cooler, _top) < 0, "control: the forks grip"
_rest = add([Uno_board, Uno_headers, Uno_usb, Uno_jack, Display_plug_L, Display_plug_R, Display_board_L, Display_board_R])
assert slide_clear(plate(0.29), Base_shell, dir=(0,0,-1), dist=20) >= 0, "bottom plate goes in from below, arms pressed in"
assert slide_clear(Bottom_plate, _rest, dir=(0,0,-1), dist=20) >= 0, "and passes the Uno and displays"
assert slide_clear(Bottom_plate, Base_shell, dir=(0,0,-1), dist=2) < 0, "control: the arms hold the plate"
assert slide_clear(Bottom_plate, Base_shell, dir=(0,0,1), dist=1) < 0, "control: the stops carry the plate"
assert clearance(add([Display_L_CLK, Display_L_DIO, Display_L_VCC, Display_L_GND, Display_R_CLK, Display_R_DIO, Display_R_VCC, Display_R_GND, Lead_5v, Lead_gnd, Data_a, Data_b]), Bottom_plate) >= 0.5, "wires clear the bottom plate"
# coil: pops straight in from the front. _core has no tongues. The wire rises 0.65 over the lip
assert clearance(Condenser_coil, _top) >= 0, "coil sits in its grips"
def wd(r,a,b) = add([cx(h+BH+b,z+SZ+a,r,-101,-15,48) for (z,h) in RUNS])
assert slide_clear(Condenser_coil, _core, dir=(0,-0.70711,0.70711), dist=0.92) >= 0, "coil rises over the lips, tongues lifted"
assert slide_clear(Condenser_coil | move(0,-0.65,0.65), _core, dir=(0,-1,0), dist=30) >= 0, "coil goes straight in from the front"
assert slide_clear(wd(1.55,0,0), _core, dir=(0,-0.70711,0.70711), dist=0.92) >= 0, "3.1 mm wire goes in too"
assert slide_clear(wd(1.55,0.65,0.65), _core, dir=(0,-1,0), dist=30) >= 0, "3.1 mm wire goes in too"
assert clearance(wd(1.55,0,0), _top) >= 0, "3.1 mm wire fits the grips"
assert slide_clear(Condenser_coil, _top, dir=(0,-1,0), dist=3) < 0, "control: the coil does not slide out to the front"
assert slide_clear(Condenser_coil, _top, dir=(0,0,1), dist=1) < 0, "control: the coil does not lift out"
assert slide_clear(wd(1.45,0,0), _top, dir=(0,-0.70711,0.70711), dist=0.92) < 0, "control: the tongues hold 2.9 mm wire on its way out"
assert slide_clear(wd(1.45,0,0), _top, dir=(0,-0.9659,0.2588), dist=2) < 0, "control: the tongues hold 2.9 mm wire on its way out"
# dial: goes in from below, before the display wires
_dial = add([Dial_pot, Dial_pins])
assert clearance(_dial, Base_shell) >= 0.04, "the dial fits its hole"
assert slide_clear(Dial_pot, Base_shell, dir=(0,0,-1), dist=45) >= 0, "the dial leaves straight down"
assert clearance(_dial | move(-DIAL[0],DIAL[1],0) | rot(0,0,8) | move(DIAL[0],-DIAL[1],0), Base_shell) < 0, "control: the tab stops the dial from turning"
assert clearance(Dial_nut, Dial_knob) >= 0.2, "the knob clears the nut"
assert clearance(cyl(9, 8, at=(DIAL[0],-DIAL[1],YD-5)), Base_shell) >= 0.05, "room for an 18 mm body"
assert clearance(_dial, add([Display_board_L, Display_face_L, Display_plug_L])) >= 2, "the dial clears the display"
assert clearance(Dial_knob, Tank) >= 1.5, "fingers clear the tank, the knob does not touch it"
assert clearance(add([Dial_high, Dial_low, Dial_wiper]), Base_shell) >= 0.05, "dial wires clear the base and their slots"
# grip covers
_gc = add([Grip_cover_1, Grip_cover_2, Grip_cover_3, Grip_cover_4])
_gc0 = add([gcover(x,0) for x in GRIPS])
assert clearance(_gc, Tank) >= 0.03, "grip covers seated, bumps in their dimples"
assert clearance(_gc, Condenser_coil) >= 0.2, "grip covers clear the coil"
assert slide_clear(_gc0, add([Tank, Condenser_coil]), dir=(0,-1,0), dist=30) >= 0, "grip covers go on from the front, arms sprung open"
assert slide_clear(_gc, Tank, dir=(0,-1,0), dist=1.5) < 0, "control: the bumps hold the grip covers"
# side stand
assert clearance(Stand, add([Base_shell, Cooler])) >= 10, "the stand is a separate piece beside the model"
# joint covers: jcl and jcr = left and right cover, -0.1 = without the bite of the ribs on their pins
_jl = jcl(-0.1)
_jr = jcr(-0.1)
_jc = add([_jl, _jr])
_tubes = add([Tube_red, Tube_blue])
assert clearance(_jc, _top) >= 0.04, "joint covers lie flat against the walls, pins in their holes"
assert clearance(Joint_cover_1, Tank) < 0, "control: the ribs on the pins bite into the tank wall"
assert clearance(Joint_cover_2, Cooler) < 0, "control: the ribs on the pins bite into the cooler wall"
assert slide_clear(_jl, Tank, dir=(0,1,0), dist=0.4) < 0, "control: the pins locate the cover, back"
assert slide_clear(_jl, Tank, dir=(0,0,1), dist=0.4) < 0, "control: the pins locate the cover, up"
assert clearance(add([Joint_cover_1, Joint_cover_2]), _tubes) >= 0.4, "joint covers are loose on the tubes"
assert clearance(add([Joint_cover_1, Joint_cover_2]), add([cx(h+BH+a,TZ+SZ+b,8.1,-9.5,69.5,96) for h in [HOT,COLD] for (a,b) in [(0.15,0),(-0.15,0),(0,0.15),(0,-0.15)]])) >= 0.2, "16.2 mm tubes that sit 0.15 off the middle do not touch them either"
assert slide_clear(_jl, add([_tubes, _top]), dir=(1,0,0), dist=20) >= 0, "the left cover slides to the middle"
assert slide_clear(_jr, add([_tubes, _top]), dir=(-1,0,0), dist=20) >= 0, "the right cover slides to the middle"
assert slide_clear(add([_jl | move(5,0,0), _jr | move(-5,0,0)]), _core, dir=(0,0.70711,0.70711), dist=40) >= 0, "tubes leave with the covers on them"
assert clearance(_jc | intersect(add([bx(-6,-4.05,0,140,-60,60), bx(64.05,67,0,140,-60,60)])), add([cx(h+BH,TZ+SZ,SO,-7,67.5,96) for h in [HOT,COLD]])) >= 0.3, "the pins stay out of the reach of the spring arms and the tubes"
assert clearance(_jc, add([Link_3_red_5v, Link_3_red_data, Link_3_red_gnd, Link_red_blue_5v, Link_red_blue_data, Link_red_blue_gnd])) >= 0.5, "joint covers clear the LED wires"
assert clearance(add([Joint_cover_1, Joint_cover_2]), add([Panel_tank, Panel_cooler, Base_shell])) >= 0.05, "joint covers clear the back panels and the base"
_open = add([slot(h,a,b) for h in [HOT,COLD] for (a,b) in [(-4.2,-4),(64,64.2)]]) | add([slit(h,a,b) for h in [HOT,COLD] for (a,b) in [(-4.2,-4),(64,64.2)]]) | intersect(bx(-10,70,0,78,-35.9,9))
assert clearance(_open | move(0,-SZ,BH), add([bx(-10,70,-10,140,-0.6,20), bx(-10,70,-10,42.6,-30,20), bx(-10,70,115.4,140,-30,20)])) >= 0, "a joint cover hides the whole slot" 
# cables: they lie in their slots, the necks are narrower than the cable
_cab = add([Display_L_CLK, Display_L_DIO, Display_L_VCC, Display_L_GND, Display_R_CLK, Display_R_DIO, Display_R_VCC, Display_R_GND])
assert clearance(_cab, Base_shell) >= 0.05, "display wires clear the base and its cable slots"
assert clearance(add([Lead_5v, Lead_gnd, Data_a, Data_b]), Base_shell) >= 0.05, "LED wires clear the base and their slots"
assert slide_clear(Display_L_CLK, Base_shell, dir=(0,0,-1), dist=2) < 0, "control: the neck holds the wire"
assert slide_clear(Display_R_GND, Base_shell, dir=(0,0,-1), dist=2) < 0, "control: the neck holds the wire"
assert slide_clear(Data_a, Base_shell, dir=(0,0,-1), dist=2) < 0, "control: the neck holds the wire"
assert clearance(Lead_5v, _core) >= 0.05, "LED wires pass the hole in the foot and lie on its floor"
assert clearance(Data_b, _core) >= 0.05, "LED wires pass the hole in the foot and lie on its floor"
assert clearance(Lead_gnd, _core) >= 0.05, "LED wires pass the hole in the foot and lie on its floor"
'''
UNO_WAY = [(t, 0) for t in (.5, 1, 2, 3, 4, 5, 6, 7, 8)] + [(8, s) for s in (.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.4, 6, 9)]
ASSERTS = ASSERTS.replace('#UNO#', '\n'.join(f'assert clearance(upose(_uno,{t},{s}), add([_fixed, usnap(SNAP_E+0.02)])) >= -0.001, "Uno on its way in, tilt {t}, {s} to go, snap bent"' for t, s in UNO_WAY))
ASSERTS = ASSERTS.replace('#WAY#', '\n'.join(f'assert clearance(pose(_d,{t},{z},{y}), _bopen) >= 0, "displays on their way in, tilt {t}"' for t, z, y in WAY))
PLUGS = [('Uno_headers', p, d) for p, d in (('Plug_D2', '(0,0,-1)'), ('Plug_D6', '(0,0,-1)'), ('Plug_IOREF', '(0,0,-1)'), ('Plug_5V', '(0,0,-1)'))] + [('Base_shell', p, '(0,0,-1)') for p in ('Plug_D2', 'Plug_D3', 'Plug_D4', 'Plug_D5', 'Plug_D6', 'Plug_GND_L', 'Plug_IOREF', 'Plug_5V', 'Plug_GND_LED', 'Plug_GND_R', 'Plug_ICSP_5V')]


def snap_strain():   # the Uno's bar: held at both ends, pushed in the middle. Bending plus stretch, at the outer face
    v = {k: float(re.search(rf'^{k} = ([\d.]+)', B.source(), re.M)[1]) for k in ('SNAP_T', 'SNAP_L', 'SNAP_E', 'SNAP_STOP')}
    bend = lambda d: 12 * d * v['SNAP_T'] / v['SNAP_L'] ** 2 + (3.1416 * d / v['SNAP_L']) ** 2 / 4
    force = lambda d: 192 * 2500 * (7.6 * v['SNAP_T'] ** 3 / 12) / v['SNAP_L'] ** 3 * d      # N, PLA 2500 N/mm2, bar 7.6 high
    return bend(v['SNAP_E']), bend(v['SNAP_STOP']), bend(.56), force(v['SNAP_E'])
LIMIT = 1.5 * 1.2 * .4 / 7.6 ** 2     # strain of the bottom plate's arms: 1.2 thick, 7.6 long, bent 0.4. They bend across their layers, the bar along its lines


def run():
    j = lambda *p: os.path.join(B.HERE, *p); rep = {'parts': {}}; src = B.source()
    for d in ('step', 'stl', 'renders'): os.makedirs(j(d), exist_ok=True)
    a = B.sculta(src, '--scene', '--critique', '--out', j('datacool-model.glb')); names = list(a['parts'])
    nw = [n for n, p in a['parts'].items() if not p['watertight'] or p['non_manifold_edges']]
    print(len(names), 'solids; not watertight:', nw or 'none', '; approximate booleans:', a['boolean_approximate'])
    hits = [(c['a'], c['b']) for c in a['lint']['contacts'] if c['kind'] == 'Intersecting']; vols = {}
    if hits:
        r = B.sculta(src + ''.join(f'\nXV_{i} = {x} | intersect({y})' for i, (x, y) in enumerate(hits)), '--no-strict')
        vols = {h: r['parts'].get(f'XV_{i}', {}).get('volume', 0) for i, h in enumerate(hits)}
    bad = [h for h in hits if h not in INTENDED]
    for h, v in vols.items(): print('  overlap', 'BAD' if h in bad else 'intended', h, round(v, 3), 'mm3')
    click, stop, thick, push = snap_strain(); print(f'Uno snap: strain {click:.2%} as it clicks, {stop:.2%} at the stop, {thick:.2%} held on a 1.6 board; limit {LIMIT:.2%}; {push:.1f} N to bend it')
    assert click <= LIMIT and thick <= LIMIT / 2, 'Uno snap bends too far'
    rep['uno_snap'] = dict(strain_click=round(click, 4), strain_stop=round(stop, 4), strain_held_1_6=round(thick, 4), limit=round(LIMIT, 4), newton=round(push, 1))
    t = ASSERTS + ''.join(f'assert slide_clear({p}, {o}, dir={d}, dist=20) >= 0, "{p} pulls off"\n' for o, p, d in PLUGS)
    B.sculta(src + t); print('assembly moves: all', t.count('assert '), 'checks pass')
    for n, (rot, note) in PRINT.items():
        B.sculta(src + f'\nExport = {n}\n', '--out', j('step', FILE.get(n, n) + '.step'), name=n)
        B.sculta(src + f'\nExport = {n} | rot({rot}) | align_z0(0) | align(x,center,0) | align(y,center,0)\n', '--out', j('stl', FILE.get(n, n) + '.stl'), name=n)
        v = read_stl(j('stl', FILE.get(n, n) + '.stl')); s = np.ptp(v.reshape(-1, 3), 0); p = a['parts'][n]
        rep['parts'][n] = dict(size=s.round(1).tolist(), fits_245=bool(s.max() <= 245), manifold=manifold(v), bodies=pieces(v), step_solids=open(j('step', FILE.get(n, n) + '.step')).read().count('MANIFOLD_SOLID_BREP('),
                               volume_cm3=round(p['volume'] / 1000, 1), grams_if_solid=round(p['volume'] / 1000 * 1.24), print=note, overhangs=overhangs(v))
        q = rep['parts'][n]; print(n, {k: x for k, x in q.items() if k != 'overhangs'}); [print('   flat or steep underside', o) for o in q['overhangs']]
    ok = not bad and not nw and all(p['fits_245'] and p['manifold'] and p['bodies'] == 1 and p['step_solids'] == 1 for p in rep['parts'].values())
    rep.update(solids=len(names), not_watertight=nw, overlaps=[dict(a=h[0], b=h[1], mm3=round(v, 3), intended=h in INTENDED) for h, v in vols.items()], assembly_checks=t.count('assert '), wire_gap_mm=round(float(B.check_wires()[1]), 2), ok=ok)
    json.dump(rep, open(j('check-report.json'), 'w'), indent=1)
    print('GLB MB', round(os.path.getsize(j('datacool-model.glb')) / 1e6, 2)); print('ALL OK' if ok else 'PROBLEMS')
