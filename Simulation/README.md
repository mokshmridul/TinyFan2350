# Simulation

The numbers behind [Build it](../Production) and the notes in [Set it up](../Klipper#7-notes).

- The `.cir` files are SPICE decks, each complete on its own: `ngspice -b <file>` runs it and its `.control` block
  prints the results. [results.txt](./results.txt) is that output, from the ngspice that ships with KiCad 10.0.8.
- [power_paths.py](./power_paths.py) is a DC model of the board's power copper. It writes
  [power_paths_results.txt](./power_paths_results.txt) and the four pictures in this folder.

The final layout (release v1.41) has the circuit of the first one, part for part, so the SPICE results stand as
they were. The power paths are calculated again, on the new copper.

**None of this is a measurement.** The board has not been built. The models are fitted to typical datasheet curves
and the fans are assumptions. Three results also rest on values that no data sheet gives: the voltage at which the
MOSFET avalanches, the reverse voltage at which an LED starts to conduct, and the voltage at which an RP2350 pin
does. Use the numbers to see where the margins are thin and what to measure first.

## Results (v1.4)

|Deck|Question|Result|
|---|---|---|
|[fan_switching.cir](./fan_switching.cir)|Drain voltage and current when a 2P channel switches a 0.6 A fan|a fan with its own input capacitor: the drain stays at the supply, and switching on recharges that capacitor through the MOSFET with 22 A peak (1 µF assumed). An inductive fan: 34.2 V, because the board has no flyback diode. See [Fan switching](#fan-switching)|
|[tach_input.cir](./tach_input.cir)|What the RP2350 sees on the tach wire of a fan on 2P|the fan voltage whenever the fan is off: 24.0 V with a 24 V fan. The pin is rated for 5.5 V. See [Tach input](#tach-input)|
|[indicator_led.cir](./indicator_led.cir)|What the green LED of a channel sees while a 2P fan is off|19 V in reverse with a 24 V fan, 7 V with a 12 V fan. The LED is rated for 5 V. See [Indicator LEDs](#indicator-leds)|
|[fan_pwm_line.cir](./fan_pwm_line.cir)|PWM pin of a 4-wire fan at 25 kHz|swings 0 - 5 V with 0.19 V of overshoot, rises in 1.0 µs, falls in 29 ns. A 4.0 µs low pulse arrives 4.6 µs long. The indicator LED takes 14 mA while the line is low|
|[led_data.cir](./led_data.cir)|How much of a data pulse reaches the first LED|at 150 pF a 200 ns pulse keeps 154 ns. See [LED data](#led-data)|
|[rgb_channel.cir](./rgb_channel.cir)|One channel of the RGB port: WS2811 output, 74HC14, MOSFET, 1 A strip on 24 V|the strip is on 0.65 µs longer than the WS2811 asks for (2.65 µs instead of 2 µs, 20.65 µs instead of 20 µs): about a third of one brightness step of a WS2811 that switches at 2 kHz. Gate at 5.0 V, 26 mV across the MOSFET, 24.8 V at the drain when the strip switches off|
|[thermistor_input.cir](./thermistor_input.cir)|Error from the protection diodes, and a thermistor wire that touches 12 V or 24 V|leakage shifts the reading by 0.16 mV at most (about 0.03 K) with the board at 60 °C. 12 V on the wire: 3.88 V at the ADC pin behind 2.37 kΩ, 28 mW in R2. 24 V: 3.93 V, but 170 mW in R2, a 0603 resistor rated for 100 mW, and 13 mA into the module's 3.3 V rail|
|[power_paths.py](./power_paths.py)|Voltage at every plug, and where the copper gets warm|a typical build loses 0.13 V at most on the way to a plug, and 0.09 W in the copper. With both inputs at their limit of 5.25 A it is 0.19 V and 0.35 W. No track limits this layout any more. See [Power paths](#power-paths)|

### Fan switching

On 2P the MOSFET switches the fan's minus wire. Its gate is driven with 5 V through 500 Ω and takes 1.0 µs to rise.
v1.3 had a diode from that wire back to the fan supply (D4 - D8). v1.4 has none.

- **A fan with a capacitor across its supply** (most fans with electronics inside): the capacitor takes the
  current at switch-off and the drain stays at the supply.
- **A fan that looks like a coil** (40 Ω in series with 1 mH here): at switch-off the current has nowhere to go, so
  the drain rises until the MOSFET breaks down. The AO3400A is guaranteed to block 30 V; the deck takes 34 V. Each
  switch-off then puts 238 µJ into the MOSFET at 24 V (47 µJ at 12 V). At 100 Hz that is 24 mW, which is
  nothing as heat; at 25 kHz it would be several watts in a SOT-23. With the diode of v1.3 the same fan peaks
  at 24.3 V.

So a fan on 2P gets a `cycle_time` of 0.01 or longer, never the 25 kHz of a 4-pin fan. Even then the MOSFET is
used in a way its data sheet does not rate: it gives no avalanche energy. The same edge reaches the
[tach wire](#tach-input) and the [indicator LED](#indicator-leds).

### Tach input

Each fan's tach pin goes straight to a GPIO. v1.0 - v1.2 had a diode in between, v1.3 a resistor, a transistor and
a capacitor; v1.4 has nothing.

On **4P** that is fine: the fan's minus stays on ground and its tach output only ever pulls the wire down.
On **2P** the board switches the fan's minus. The tach output hangs on that minus, so while the channel is off the
wire is lifted to the fan voltage, and on the switching edges it goes below ground or above the supply.

Each cell: the voltage at the pin while the fan is off; the lowest and highest voltage on the edges; the current
the fan pushes into a pin that starts to conduct at 6 V. The first two are for a pin that does not conduct upwards.

|Fan, tach output|24 V fan|12 V fan|5 V fan|
|---|---|---|---|
|1 µF fan, open-drain output|24.0 V; -1.34 … 24.0 V; 363 mA|12.0 V; -0.98 … 12.0 V; 108 mA|5.0 V; -0.70 … 5.0 V; none|
|1 µF fan, NPN output|23.2 V; -0.86 … 23.2 V; 1.4 mA|12.0 V; -0.84 … 12.0 V; 1.0 mA|5.0 V; -0.69 … 5.0 V; none|
|inductive fan, open-drain output|24.0 V; 0.00 … 34.3 V; 591 mA|12.0 V; -0.57 … 34.2 V; 295 mA|5.0 V; -0.59 … 34.2 V; 122 mA|
|inductive fan, NPN output|23.2 V; 0.01 … 23.5 V; 1.2 mA|12.0 V; -0.54 … 22.6 V; 1.1 mA|5.0 V; -0.57 … 19.1 V; 1.1 mA|

- The RP2350 allows -0.5 V to 5.5 V on a pin, and more than 3.63 V only while its own 3.3 V is on.
- 12 V and 24 V fans exceed that all the time the fan is off. The current depends on the fan's tach output: an
  open-drain MOSFET can push several hundred mA through its body diode; an NPN transistor about 1 mA in this
  model, which rests on its reverse gain, a value no fan data sheet gives.
- A 5 V fan stays inside the rating while it is off, but not on the edges if it is inductive.
- Switching on a fan with an input capacitor drags its minus, and the tach wire with it, below ground for about
  2 µs: up to 106 mA is pulled out of the pin through its clamp diode (24 V, open-drain output), 38 mA at 12 V.

That is why [Set it up](../Klipper#3-wire-it) says: a fan on 2P must not have its tach wire connected. It cannot
be fixed in the config. A board that reads the RPM of a switched fan needs parts between the wire and the pin, as
v1.3 had.

### Indicator LEDs

The green LED of each fan channel (D5 - D9) and its 150 Ω sit between the board's 5V rail and the switched pin, so it
lights while the MOSFET is on. While a 2P fan is off, the fan pulls that pin up to its own supply and the LED is
reverse biased by the fan voltage less 5 V: 19 V with a 24 V fan, 7 V with a 12 V fan, and 29 V for a moment
when an inductive fan switches off. A 0603 LED is rated for 5 V in reverse. Where it starts to conduct is not in
its data sheet, so the deck steps that voltage (fan: 0.2 A at its rated voltage):

|Fan supply|LED conducts in reverse from|Across the LED|Through the LED into the 5V rail|Left across the fan that is off|
|---|---|---|---|---|
|24 V|20 V or more|19.0 V|none|0 V|
|24 V|15 V|15.6 V|13 mA|1.5 V|
|24 V|10 V|10.8 V|30 mA|3.7 V|
|24 V|7 V|7.9 V|41 mA|4.9 V|
|12 V|7 V or more|7.0 V|none|0 V|

If an LED does conduct, current flows from VIN through the fan that is supposed to be off into the 5V rail. That
wears the LED out, can make the fan hum or creep, and lifts the 5V rail if little else draws from it. On 4P the LED
only sees the fan's PWM pull-up. With a 5 V fan on 2P only the switch-off spike of an inductive fan reaches it.

### LED data

Time the first LED's data input spends above 3.5 V (0.7 x 5 V), for a 200 ns and a 250 ns pulse (a Klipper "0" bit
lies in that range) and an 833 ns pulse (a "1" bit). The load is the cable plus the LED's input as one capacitor;
three-wire LED lead is roughly 100 - 150 pF per metre.

|Load|200 / 250 / 833 ns pulse arrives as|
|---|---|
|50 pF|185 / 235 / 818 ns|
|100 pF|170 / 220 / 803 ns|
|150 pF|154 / 204 / 788 ns|
|200 pF|135 / 188 / 773 ns|
|400 pF|40 / 103 / 712 ns|

The data lines are driven by a 74AHCT125 at 5 V through 330 Ω (R34, R36, R38): a real 0 - 5 V signal, and a driver
instead of the pull-up of v1.3, which kept 114 ns of a 200 ns pulse at 150 pF. Up to about 200 pF, or 1.5 m of
lead, a short pulse loses a third at most; at 400 pF hardly anything of it is left. Only the wire to the first LED
counts: every LED sends a fresh signal to the next one.

### Power paths

[power_paths.py](./power_paths.py) cuts the copper of the board (tracks, pads, vias and the filled zones, read from
the board file by [dump_copper.py](../Tools/dump_copper.py)) into 0.1 mm cells and solves it as one resistor
network. Fuses, jumper caps, connector contacts and MOSFETs are single resistors, every load is an ideal current
sink. "At the plug" is the voltage between the supply pin and the return pin of a connector, with exactly 24 V
(12 V) and 5 V at the wires in the screw terminals.

The board prints no current limits, so the cases go up to the ones in
[Limits and safety](../Production#limits-and-safety). The last three put more than 3.75 A on an input and are
calculated with the 7 A fuses that this needs.

|Case|Load|At the plug|Heat|
|---|---|---|---|
|[typical](./power_paths_typical.png)|five 0.2 A fans and a 1.5 A RGB strip on 24 V, two 1.2 A strips on 5 V: 2.5 A on VIN, 2.4 A on 5V|fans 23.93 - 23.95 V, RGB 23.87 V, ARGB 4.91 V|copper 0.09 W, fuses 0.14 W, jumper caps 0.08 W|
|[rail limit](./power_paths_rail_limit.png)|both inputs at their limit: five 0.6 A fans and a 2.25 A RGB strip on 24 V, two 2.6 A strips on 5 V: 5.25 A on VIN, 5.2 A on 5V|fans 23.86 - 23.88 V, RGB 23.81 V, ARGB 4.82 - 4.83 V|copper 0.35 W, fuses 0.41 W, jumper caps 0.33 W, MOSFETs 0.11 W|
|[fans on 5V](./power_paths_fans_on_5v.png)|everything on the 5V input: five 0.5 A fans and two 1.3 A strips, 5.1 A|fans 4.86 V, ARGB 4.88 V|copper 0.19 W, fuses 0.20 W, jumper caps 0.09 W|
|[1 A fans on 12 V](./power_paths_fans_1a_12v.png)|five 1 A fans on a 12 V supply, 5 A on VIN|fans 11.84 - 11.85 V|copper 0.15 W, fuses 0.19 W, MOSFETs 0.16 W, jumper caps 0.15 W|

The voltage holds up in every case and the copper stays cool: with both inputs at their limit the whole board
turns 0.35 W into heat in its copper and 0.85 W in its fuses, jumper caps and MOSFETs. No track limits this
layout. The limits come from the fuse of each input, from the 3 A of a connector contact and a jumper cap, and
for a single port from its own short tracks. The IPC-2221 estimate for those, on 35 µm copper of an outer layer:

|Copper|Width|Carries|Warmer than the board around it|
|---|---|---|---|
|VIN to the LED ports, along the bottom edge|4 mm|5.25 A, if the LED ports draw all of it|6 K|
|Supply of one LED port|1.5 mm|3 A|9 K|
|One colour of the RGB port|1.0 mm|1 A|1 K|
|One fan channel|0.6 mm|1 A|3 K|
|5V to the VOLT jumper of one fan, on the bottom|0.2 mm|0.5 A|4 K (at 1 A: 20 K)|

The fans take VIN from a copper area 9 mm wide, which stays cooler than any of these. Only two kinds of place
carry more than 3 A per mm of copper width, and both are short:

- the 0.2 mm link from each fan MOSFET's source to ground, 1.3 mm long: 5 A/mm with a 1 A fan, about 3 mW;
- a neck in the 5V plane between the top board edge and pin 1 of the module socket, 0.23 mm wide and 1.5 mm
  long: with 5.1 A on the 5V input it carries about 1.2 A, which is 5 A/mm and 7 mW.

A 0.05 mm grid gives the same plug voltages within 3 mV and the same heat in the copper within 0.01 W
(`python power_paths.py 0.05`).

**Against the first layout.** In release v1.4 a single 2.5 mm track carried VIN to every port. The same loads
on both layouts: the first one from the
[results of release v1.4](https://github.com/mokshmridul/TinyFan2350/blob/v1.4/Simulation/power_paths_results.txt),
the final one from [power_paths_results_v1.4_cases.txt](./power_paths_results_v1.4_cases.txt), which
`python power_paths.py v1.4-cases` writes.

|Load|Heat in the copper, first layout|Final layout|
|---|---|---|
|typical, as above|0.13 W, of which 0.07 W in the VIN copper|0.09 W, 0.03 W|
|6 A on VIN, 3.2 A on 5V|0.55 W, 0.36 W|0.33 W, 0.16 W|
|11 A on VIN, from 12 V|1.70 W, 1.38 W|0.88 W, 0.62 W|
|11.5 A on 5V|0.73 W|0.69 W|

The last three loads are more than the board may carry and are here only to compare the copper. The VIN copper
loses less than half of what it did. The 5V copper loses about the same: the wide VIN area took room from the 5V
plane on the top, and the new 5V tracks on the bottom make up for it.

The IPC-2221 estimate for the VIN track itself. In the first layout it carried every load on VIN, now only what
the LED ports draw:

|Current in the track|3.75 A|5.25 A|7 A|9 A|12 A|
|---|---|---|---|---|---|
|2.5 mm, first layout|6 K|13 K|25 K|45 K|86 K|
|4 mm, final layout|3 K|6 K|12 K|21 K|40 K|

Current per millimetre of copper width, typical build (top) and both inputs at their limit (bottom):

![Current density, typical build](./power_paths_typical.png)
![Current density, both inputs at their limit](./power_paths_rail_limit.png)

## Assumptions

- **Copper:** as drawn in the board file, 35 µm (1 oz) at 20 °C, 0.49 mΩ per square; via barrels with 20 µm of
  plating. A finished board has 30 - 40 µm, and copper at 60 °C has 16 % more resistance.
- **Contacts and parts:** screw terminal 1.5 mΩ, chip fuse 12 mΩ (the 5 A fuse of the parts list, cold; the
  7 A fuse of the same series has 7.5 mΩ), jumper cap 15 mΩ, JST-XH contact 10 mΩ, AO3400A 32 mΩ (the data
  sheet's maximum at 4.5 V gate drive). Typical values, not measured ones.
- **Loads:** ideal current sinks. A real strip or fan draws less when its voltage sags.
- **MOSFET:** a simple model fitted to the AO3400A data sheet (threshold 0.9 V, 26 mΩ at 5 V gate drive,
  its gate and output capacitances). It has no breakdown of its own; a diode that conducts at 34 V stands for it.
- **Drivers:** 74AHCT125 with a 25 Ω output, 74HC14 with a 40 Ω output and typical thresholds (1.6 V and 2.7 V at
  5 V). WS2811 output: a 20 Ω switch to ground.
- **RP2350 pin:** as Klipper sets up a tach input: 50 kΩ pull-up, 5 pF plus 50 pF of wire, a clamp diode to ground
  and none to 3.3 V.
- **Fans:** assumed, not taken from a data sheet. 40 Ω with a 1 µF input capacitor and 0.25 µH per supply wire, or
  40 Ω in series with 1 mH. Tach output: a MOSFET (20 Ω, with its body diode) or an NPN transistor with 0.1 mA of
  base current. A 4-wire fan pulls its PWM input up to 5 V with 2.2 kΩ.
- **Indicator LED:** 2.9 V at 15 mA forwards. Its reverse behaviour is the unknown that
  [indicator_led.cir](./indicator_led.cir) steps through.
- **Thermistor input:** each half of a BAV99 leaks 30 nA at 25 °C, the data sheet's maximum, and more when warm.
  The two halves leak in opposite directions and nearly cancel. With only one half the error at 60 °C would be
  2.2 mV, about 0.35 K for a 100 kΩ thermistor at room temperature.
