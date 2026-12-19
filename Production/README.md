# Build it

Board **v1.4** in its final layout (release v1.41). Read [Known issues in v1.4](#known-issues-in-v14) before you
order: the board has not been built yet, and three of the issues decide how it may be used.

## Order the PCB

Files in this folder:

|File|Use|
|---|---|
|[GERBER-TinyFan2350.zip](./GERBER-TinyFan2350.zip)|the PCB (Gerbers + drill)|
|[JLC-Economic-BOM-top.csv](./JLC-Economic-BOM-top.csv)|JLCPCB assembly: parts list|
|[JLC-Economic-CPL-top.csv](./JLC-Economic-CPL-top.csv)|JLCPCB assembly: part positions|
|[TinyFan2350_Schematic.pdf](./TinyFan2350_Schematic.pdf)|schematic (one A2 page)|

**PCB only** (e.g. [jlcpcb](https://jlcpcb.com/) or [pcbway](https://www.pcbway.com/)): upload the Gerber zip.
It holds, shape for shape, the designer's own plot of the board.
2 layers, 1.6 mm, 1 oz copper, **black** solder mask. The colour is chosen when you order: the Gerber files and
the KiCad project do not set one, and black is what all pictures here show.

**PCB with the SMD parts fitted (JLCPCB Economic assembly)** - you only solder the through-hole parts:
1. Upload the Gerber zip, enable **PCB Assembly**, choose **Economic**, assembly side **Top Side**.
2. Upload the BOM and the CPL file.
3. Check every part in the placement preview: Q1 - Q8 and D1 - D4 (SOT-23), the cathode mark of the LEDs D5 - D9,
   and pin 1 of U2 - U5. If JLC shows a part rotated, fix it in the preview (usually 180° or 90°).

Of the 73 SMD parts, 54 are JLCPCB **Basic** parts (7 types). The other 19 are **Extended** parts (6 types), and
JLCPCB charges a fee for every Extended type. The schematic names a value or a type for each part but no maker, so
the BOM picks one: check each line in the JLC BOM step, where the library class and the stock can change. Two lines
differ from the schematic on purpose:

- **F1 F2:** the schematic gives the fuses no rating. The BOM fits 5 A, see [Limits and safety](#limits-and-safety).
- **R14 R17 R20 R23 R26 R35 R37 R39:** the schematic says 500 Ω, which is not a standard value. The BOM fits 510 Ω.

## Parts

|Reference|Qty|Part|LCSC|Fitted by|
|---|---|---|---|---|
|Q1 - Q8|8|AO3400A (SOT-23)|C20917|JLCPCB|
|D1 - D4|4|BAV99 (SOT-23)|C2500|JLCPCB|
|R1 R4 R7 R10 R13 R16 R19 R22 R25 R28 - R33 R40 - R42|18|4.7k 0603|C23162|JLCPCB|
|R14 R17 R20 R23 R26 R35 R37 R39|8|510R 0603|C23193|JLCPCB|
|R15 R18 R21 R24 R27|5|150R 0603|C22808|JLCPCB|
|R34 R36 R38|3|330R 0603|C23138|JLCPCB|
|C1 - C8|8|100nF 50V X7R 0603|C14663|JLCPCB|
|R2 R3 R5 R6 R8 R9 R11 R12|8|2.37k 1% 0603|C25964 (Extended, verify)|JLCPCB|
|D5 - D9|5|LED green 0603 (XL-1608UGC-04)|C965804 (Extended, verify)|JLCPCB|
|U3 U5|2|74AHCT125PW (TSSOP-14)|C148198 (Extended, verify)|JLCPCB|
|U4|1|74HC14PW (TSSOP-14)|C5606 (Extended, verify)|JLCPCB|
|U2|1|WS2811 (SOP-8)|C114581 (Extended, verify)|JLCPCB|
|F1 F2|2|Fuse 5A 32V fast, 1206 (Bourns SF-1206F500-2)|C48332 (Extended, verify)|JLCPCB|
|J25 J26|2|Screw terminal 2-pin, 7.5mm pitch, pins for 1.4mm holes (the footprint is XINYA XY305B-7.5-2P, the 3D model DEGSON DG365-7.5-02P)|-|you|
|J5 J10 J13 J16 J19 J20|6|JST B4B-XH-A|C144395 (verify)|you|
|J22 J23|2|JST B3B-XH-A|C144394 (verify)|you|
|J1 - J4|4|JST B2B-XH-A|C158012 (verify)|you|
|J6 - J9 J11 J12 J14 J15 J17 J18 J21 J24 J29|13|Pin header 1x3 2.54mm + jumper cap|C2937625 (verify)|you|
|U1 socket|2|Female header 1x9 2.54mm, 8.5mm high|C39576 (verify)|you|
|U1 socket|1|Female header 1x5 2.54mm, 8.5mm high|C50950 (verify)|you|
|U1|1|Waveshare RP2350-Zero (with pin headers)|-|plug in|

The seven Basic numbers were checked on 2026-12-08 against a public copy of the JLCPCB parts library; the six
Extended parts are not on its list of Basic parts. The numbers marked *verify* were looked up on the web and are
not confirmed: check the part, the package and the stock before you order.

## Solder the through-hole parts

Everything is on the **top**; the bottom has no parts at all. Solder the screw terminals (wire entry towards the
board edge), the JST connectors (as drawn on the board), the 13 jumper headers and the three female headers for the
RP2350-Zero.

![Top side without the RP2350-Zero](../Images/TinyFan2350_top_no_module.png)

U5 and five small parts (R13, R16, R19, R22, C5) sit between the socket rows, under the module. The 8.5 mm
sockets hold the module well clear of them.

Solder the male pin headers onto the RP2350-Zero, then plug it in with the USB-C pointing off the board edge,
between the two screw terminals.

## First power-up

Nobody has built this board yet, so bring the first one up step by step.

1. Nothing connected: measure between the two screws of each terminal, and from the 5V screw to the VIN screw.
   None of them may be shorted.
2. Set every jumper, see [Set it up](../Klipper#2-set-the-jumpers).
3. Check the polarity of both supplies with a multimeter before you connect them: **+ is the outer screw of each
   terminal, GND the one next to the RP2350-Zero**. The board has no protection against a reversed supply.
4. Power the 5V input alone, with nothing plugged in and no RP2350-Zero. A bench supply with a current limit is
   ideal. The board should draw a few mA and every LED should stay dark. Then add VIN: it should draw nothing.
5. Plug in the RP2350-Zero and its USB cable, flash it and start Klipper.
6. Switch every fan output on and off from Klipper with no fan plugged in. The green LED beside a port lights
   while that port's MOSFET is on: with a `pin:` that has no `!` it follows the fan speed, with `!` (4-pin fans)
   it is the other way round, brightest when the fan is told to stop.
7. Add the loads one by one. For the first 12V or 24V fan on **2P**, without its tach wire: switch it off and
   measure the voltage across that port's 150 Ω resistor. The board prints no part names: it is the small dark
   part directly below the port's LED, left of the MODE jumper (R15, R18, R21, R24, R27 in the schematic).
   It has to read 0 mV. Every 150 mV is 1 mA that flows backwards through the LED into the 5V rail (see
   [Known issues](#known-issues-in-v14)); do not run a board like that.
8. Mount the board. Non-conductive spacers are mandatory at all four holes, see [Mounting](#mounting).
9. Run everything at full load for 15 minutes in the place where the board will live. Then check, with a
   thermometer or carefully by hand, that the fuses, the screw terminals and the right-hand side of the board,
   where VIN runs, are warm at most, not hot.

## Board

- 80 x 75 mm, 4x M3 mounting holes 3.5 mm from the edges (73 x 68 mm). Non-conductive spacers are mandatory at
  all four: see [Mounting](#mounting)
- 2 layers, 1 oz copper, 1.6 mm FR4, black solder mask, white silkscreen. The top layer is a 5V plane, the
  bottom layer a ground plane
- All parts, SMD and through-hole, on the top
- VIN runs down the right-hand side in a copper area 9 mm wide, which feeds the five fan jumpers, and on to the
  LED ports in a 4 mm track along the bottom edge
- The board prints no current limits and refers to the documentation: they are in
  [Limits and safety](#limits-and-safety)
- Designed by Biskut in KiCad 10: [KiCad](../KiCad). The project is in this repository exactly as it was
  delivered. After a board change, [Tools](../Tools) regenerates the files in this folder

### New in v1.4

v1.4 is a new board, not a v1.3 with changes. Compared with v1.3:

- **Smaller and one-sided:** 80 x 75 mm instead of 100 x 65 mm, every part on the top.
- **RGB port** for a plain 4-wire strip, driven by a WS2811 on the board and three MOSFETs.
- **5 V drivers:** the fan MOSFETs and both LED data lines are driven by 74AHCT125 buffers, not straight from the
  RP2350.
- **Protected thermistor inputs:** two resistors and a diode pair in front of every ADC pin.
- **A green LED per fan port.**
- **Different plugs and pins:** fan and LED connectors start with V+ at pin 1; FAN5, the LED ports and the
  thermistor ports are on other GPIOs; the EXP header is gone. Plugs and config files made for v1.3 do not fit.
- **Gone:** the flyback diodes, the tach protection, the reverse-polarity diodes, the 5V surge clamp, the input
  capacitors and the blade fuse holders. The fuses are soldered 1206 chips now.

### The final layout (release v1.41)

Release v1.4 held the first layout of this board. Release v1.41 holds the final one. The circuit is the same,
part for part and pin for pin, and the board still reads `v1.4`. What changed is copper, print and drawing:

- **VIN copper:** the 2.5 mm track is now a 9 mm wide area along the fan jumpers and a 4 mm track to the LED
  ports. With the same load it loses less than half the heat (6 A: 0.16 W instead of 0.36 W).
- **5V copper:** a second, 2 mm wide way round the bottom layer to the fan jumpers, and a wider input.
- **Print:** `VIN` where the first layout said `+24V`, `F1` and `F2` at the fuses, and no current limits any
  more: the board now says "Please refer to documentation for current capacity". The part names are gone from
  the print.
- **Schematic:** redrawn in named blocks, with no-connect marks on the unused pins. ERC is clean now.
- F1 is turned upright; no other part moved. The outline, the holes and every connector are where they were, so
  cables and config do not change, and a mount printed for the first layout still fits.

You can tell the two layouts apart by the print at the bottom edge: the first one starts with "Max Current per
port", the final one with "VIN = Upto 24V".

### Known issues in v1.4

Found in a review of the design files and by [simulation](../Simulation). None of them has been seen on a real
board, because there is none yet. The final layout did not change the circuit, so 1 to 3 are as they were.

1. **The tach inputs are unprotected.** A fan on 2P puts its supply voltage on its tach wire whenever it is off,
   and that wire goes straight to an RP2350 pin rated for 5.5 V. Use the tach wire on 4P only
   ([details](../Simulation#tach-input)).
2. **No flyback diodes.** Switching off an inductive fan drives the MOSFET into breakdown. Keep a fan on 2P at a
   `cycle_time` of 0.01 or longer ([details](../Simulation#fan-switching)).
3. **The indicator LEDs see reverse voltage.** While a 12V or 24V fan on 2P is off, its port's LED is reverse
   biased by 7 V or 19 V; it is rated for 5 V. If it conducts, VIN leaks through the fan into the 5V rail
   ([details](../Simulation#indicator-leds)).
4. **Live copper under the mounting screws.** The 5V plane comes within 0.25 mm of every hole. At the hole next
   to FAN5 the widened VIN track now passes 2.0 mm from the hole's centre on the top, well under an M3 screw
   head (2.75 mm), and a 5V track passes 2.1 mm from it on the bottom, beside the ground plane. Only solder mask
   separates a metal screw head from VIN and 5V, and a metal standoff from 5V and ground. Non-conductive
   spacers, such as nylon or rubber washers, are therefore mandatory on both sides of the board: see
   [Mounting](#mounting).
5. **Pin 1 of every fan and LED plug is V+**, the opposite of v1.3 and of a PC fan plug, and of the five fan
   ports only FAN1 has its pins printed on the board.
6. **No protection on the inputs:** nothing against reversed polarity, no surge clamp, no capacitors.
7. **Everything needs the 5V input:** it feeds all drivers. Without it no fan and no LED can be switched, even if
   they run on VIN.
8. **The fuses have no rating** in the schematic or on the board, and the board itself names no current limit.
   The numbers are in [Limits and safety](#limits-and-safety).
9. Smaller things: the labels of the power terminals stand upside down. C1 - C8 use an LED footprint, whose pads
   are within 0.03 mm of a 0603 capacitor's. The gate resistors are drawn as 500 Ω, which is not a standard
   value. GP11, GP14 and GP15 are unused, so there is no EXP header.

Fixed in the final layout: the printed limit of 12 A per rail, the thin VIN track, the `+24V` print and the two
ERC errors.

A next revision should fix 1 to 4 on the board. Until then they are rules for the user, and
[Set it up](../Klipper) repeats them where they matter.

### Checked for v1.41

- KiCad ERC: no errors; the warnings are about libraries that are not part of the project. DRC: no errors, nothing
  unconnected, and the board matches the schematic (105 parts, 94 nets); one warning for a missing library. The
  zone fills stored in the board are up to date.
- The schematic connects the same 304 pins in the same 94 groups as the one of release v1.4. Three nets have new
  names (VIN, RED, BLUE).
- The files in this folder are generated from the delivered board without changing it. The Gerber and drill files
  hold the same shapes and holes as the designer's own plot of the board: both copper layers, solder mask, paste,
  print, outline, 142 plated and 4 unplated holes.
- BOM and placement file: 73 parts, the same parts, positions and angles as KiCad's own placement export. Against
  release v1.4 only F1 changed its place and angle.
- Fan switching, the tach inputs, the indicator LEDs, the PWM line, LED data, the RGB port and the thermistor inputs
  are simulated; the power paths are calculated again on the new copper: [Simulation](../Simulation).

**The board has not been built or measured yet.**

## Limits and safety

The board prints no current limits. These are the ones to keep:

|Port|Limit|Set by|
|---|---|---|
|Fan port on VIN|1A|the channel's 0.6 mm tracks and its jumper cap|
|Fan port on 5V|0.5A|a 0.2 mm track on the bottom that feeds the 5V pin of each fan jumper|
|ARGB1, ARGB2|3A each|the connector contact and the jumper cap|
|RGB|3A for the whole strip, 1A per colour|the one V+ contact all three colours share|
|VIN input, 5V input|3.75A each with the 5A fuses of the parts list|the fuse, loaded to 75% of its rating|

- **Load per input:** add up everything on an input: every fan whose VOLT jumper points to it and every LED port
  that uses it. With the 5A fuses of the parts list that sum may reach **3.75A continuously**. Example: 5 fans x
  0.3A + an RGB strip of 2A = 3.5A on VIN.
- **More than that:** 7A fuses of the same series (Bourns SF-1206F700-2, 32V) allow 5.25A per input, and that is
  the end. The copper is not the limit there: with 5.25A on each input it loses 0.35 W in all, and even with
  all 5.25A in the 4 mm VIN track, that track runs an estimated 6 °C warmer than the board. What sets the end
  is the largest fuse of this series, and that nothing above it has been calculated or tested.
- **The fuses are soldered.** A blown fuse means a soldering iron, so find the fault first. Their breaking
  capacity is 50A: behind a large supply a dead short can exceed that.
- **Fan ports:** there is no protection per channel: a shorted fan cable on 2P can destroy that channel's MOSFET
  before the fuse opens.
- **Fans on 2P:** no tach wire, and a `cycle_time` of 0.01 or longer. Both follow from the known issues above.
  To set a fan's speed and read its RPM as well, use a 4-pin PWM fan on 4P.
- **Tach inputs:** for fans on 4P with the usual open-collector tach output, which only pulls the wire to ground.
  A fan that pulls its tach wire up to its own 12V or 24V must not be connected on any setting.
- **LED ports:** 3A is what one connector carries, not what all ports may draw together: every load on an input
  shares its fuse. 20 addressable LEDs at full white take about 1.2A (RGBW: 1.6A); check your strip's data sheet.
- **LED data:** driven with 5V through 330 Ω. Keep the data wire to the first LED short; about 1.5 m is a sensible
  limit (simulated, not measured).
- **The 5V input must be on** whenever the board is in use. With VIN on and 5V off, fans on 2P stay off, fans on
  4P run at full speed and no LED port answers.
- **Wrong polarity:** nothing on the board forgives it. A reversed 5V input destroys the logic parts, a reversed
  VIN feeds every fan and strip backwards. Check with a multimeter before you connect a supply.
- **Wrong voltage:** 12V or 24V on the 5V input destroys the board and everything on a 5V port. A 5V fan or strip
  on a port whose jumper points to `VIN` is destroyed as well.
- **VIN:** 12V or 24V from a regulated supply. The MOSFETs are rated 30V and there is no surge clamp, so 24V is the
  highest nominal supply.
- **Mounting:** non-conductive spacers, such as nylon or rubber washers, are mandatory at all four mounting
  holes. See [Mounting](#mounting).
- **Thermistor inputs:** a thermistor wire that touches 12V does no harm. 24V overloads one resistor (170 mW in a
  part rated for 100 mW), so do not leave it there. Keep thermistor wires away from heater and 24V wiring.

### Mounting

**Non-conductive spacers are mandatory at all four mounting holes**, such as nylon or rubber washers. No metal
may touch the board there, on either side:

- **Top:** a non-conductive washer under every screw head, at least as wide as the head. A metal washer does
  not count. Nylon screws do the job as well.
- **Bottom:** the board rests on plastic or on a non-conductive washer. The printed [mount](../Mount) is
  plastic there and keeps its brass inserts 0.4 mm below the board. On metal standoffs or a metal plate, put a
  non-conductive washer between them and the board too, or use nylon standoffs.

The reason is [known issue 4](#known-issues-in-v14): only solder mask covers the copper around the holes, and
a screw head turns on it when it is tightened. At the hole next to FAN5 a metal screw head can join VIN to 5V,
which destroys everything on the 5V rail, and a metal standoff can join 5V to ground. At the hole next to the
VIN terminal a metal washer reaches the VIN copper as well.

### USB power

The RP2350-Zero is powered by its USB-C cable, not by this board: its 5V pin is not connected to anything here, so
the board cannot feed power back into a USB host that is switched off.

- No USB, no MCU: fans on 2P are off, fans on 4P run at full speed, and every LED port keeps its last colour
  (dark, if it has not been set since power-on).
- USB connected and the 5V input off: nothing can be switched, and nothing is fed back into the board's 5V rail.
