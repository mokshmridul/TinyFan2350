# Set it up

1. [Flash the RP2350-Zero](#1-flash-the-rp2350-zero)
2. [Set the jumpers](#2-set-the-jumpers)
3. [Wire it](#3-wire-it)
4. [Klipper config](#4-klipper-config)
5. [Ports in Klipper](#5-ports-in-klipper)
6. [Pinout](#6-pinout)
7. [Notes](#7-notes)

This page is for board **v1.4**, in both of its layouts (release v1.4 and the final one, release v1.41): they
have the same pins and plugs. The connectors are wired differently from v1.3, and so are several GPIOs: a plug
or a config file made for v1.3 does not fit. The v1.3 pages are in
[release v1.31](https://github.com/mokshmridul/TinyFan2350/tree/v1.31).

## 1. Flash the RP2350-Zero

[Katapult](https://github.com/Arksine/katapult) is a small bootloader that stays on the RP2350. With it, Klipper is
flashed and updated over USB without pressing a button again. You need the BOOT button only once, to put Katapult on the board.

![Flashing](../Images/TinyFan2350_Flashing.png)

### With Katapult (recommended)

**Flash Katapult (once)**

1. On the Pi, get Katapult and the serial library its flash tool needs:
   ```
   cd ~
   git clone https://github.com/Arksine/katapult
   sudo apt update
   sudo apt install python3-serial
   ```
2. `cd ~/katapult && make menuconfig`, set it up like this, then `make clean && make`:

   ![Katapult menuconfig](../Images/Menuconfig_Katapult.png)

   Leave the status LED off: the LED on the RP2350-Zero is an addressable RGB LED, which Katapult cannot drive.
3. Hold **BOOT** on the RP2350-Zero while plugging it into the Pi (or hold BOOT and tap RUN, the reset button).
   `lsusb` must show `2e8a:000f Raspberry Pi RP2350 Boot`.
4. `make flash` (alternative: copy `~/katapult/out/katapult.uf2` onto the `RP2350` USB drive that appears).
5. `ls /dev/serial/by-id/*` must now show `usb-katapult_rp2350_XXXX-if00`.
   If it does not, press **RUN** twice quickly.

**Flash Klipper through Katapult**

1. `sudo systemctl stop klipper`
2. `cd ~/klipper && make clean`. Build from the Klipper that is installed on the Pi; it has to be from 2025 or newer
   to know the RP2350. If yours is older, update Klipper the way you normally do, which also means reflashing your
   other boards, instead of pulling a newer version just for this one.
3. `make menuconfig`, set it up like this, then `make`:

   ![Klipper menuconfig for Katapult](../Images/Menuconfig_Klipper_Katapult.png)

   The **Bootloader offset** must be `16KiB bootloader`, otherwise Klipper does not start behind Katapult.
4. Flash it, using the katapult address from above:
   ```
   python3 ~/katapult/scripts/flashtool.py -d /dev/serial/by-id/usb-katapult_rp2350_XXXX-if00 -f ~/klipper/out/klipper.bin
   ```
5. `ls /dev/serial/by-id/*` now shows `usb-Klipper_rp2350_XXXX-if00`. Put that into `TinyFan2350.cfg`.
6. `sudo systemctl start klipper`

**Later updates (no buttons)**

After you have updated Klipper on the Pi, rebuild and flash this board like your other ones:
```
sudo systemctl stop klipper
cd ~/klipper && make clean && make
python3 ~/katapult/scripts/flashtool.py -d /dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00 -f ~/klipper/out/klipper.bin
sudo systemctl start klipper
```
The flash tool asks Klipper to restart into Katapult, waits for it and uploads the new firmware.
`make flash FLASH_DEVICE=/dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00` from the Klipper folder does the same.

**Good to know**

- **Enter Katapult by hand:** double click **RUN** (twice within half a second). The board shows up as `usb-katapult_rp2350_...` and waits for a firmware.
- **Enter Katapult from the Pi:** `python3 ~/katapult/scripts/flashtool.py -r -d /dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00`
- **Klipper does not start after flashing:** it was most likely built with `No bootloader`. Double click RUN, rebuild with `16KiB bootloader` and flash again.
- **Update or remove Katapult:** hold BOOT while plugging in, then flash the new Katapult, or a Klipper built without a bootloader (below). Flashing Katapult erases Klipper, so flash Klipper again afterwards.
- **Other boards built in the same folder:** `make menuconfig` overwrites `~/klipper/.config`. If you build the firmware
  for your mainboard there too, give this board its own file by adding `KCONFIG_CONFIG=config.tinyfan` to every
  `make` command, e.g. `make menuconfig KCONFIG_CONFIG=config.tinyfan` and `make KCONFIG_CONFIG=config.tinyfan`.
- `XXXX` in the addresses stands for the serial number of your module. Copy the whole name from `ls /dev/serial/by-id/*`.
- These steps follow the Klipper and Katapult documentation. They have not been run on this board yet.

### Without a bootloader

Klipper is flashed directly with the BOOT button.

1. `sudo systemctl stop klipper`, then `cd ~/klipper && make clean`
2. `make menuconfig`, set it up like this, then `make`:

   ![Klipper menuconfig without a bootloader](../Images/Menuconfig_Klipper.png)
3. Hold **BOOT** while plugging the board into the Pi. `lsusb` must show `2e8a:000f Raspberry Pi RP2350 Boot`.
4. `make flash FLASH_DEVICE=2e8a:000f`
5. `ls /dev/serial/by-id/*` shows `usb-Klipper_rp2350_XXXX-if00`. Put that into `TinyFan2350.cfg`, then `sudo systemctl start klipper`.
6. Later updates: `make flash FLASH_DEVICE=/dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00` (no button needed).

## 2. Set the jumpers

Every fan has a MODE jumper under its connector (printed `2P  4P`) and a VOLT jumper beside it (printed `VIN  V  +5V`).
Each of the three LED ports has a VOLT jumper (printed `+5V  V  VIN`). A board made from the first layout
(release v1.4) prints `+24V` in place of `VIN`; it is the same pin.

![Jumpers](../Images/TinyFan2350_Jumpers.png)

## 3. Wire it

![Wiring](../Images/TinyFan2350_Wiring.png)

- **Power:** the RP2350-Zero runs from its USB-C cable. The **5V input is always needed**: it feeds the drivers of
  all fan and LED outputs, so without it no port can be switched. VIN (12V or 24V) is only needed for ports whose
  VOLT jumper points to `VIN`. Neither input is protected against reversed polarity.
- **Fans:** every fan needs a **4-position JST-XH housing**: pin 1 V+, pin 2 GND, pin 3 TACH, pin 4 PWM. That is
  **not** the order of v1.3 or of a PC fan plug, where pin 1 is GND: a plug wired for v1.3 feeds the fan backwards.
  A 2-wire fan uses positions 1-2.
- **Fans on 2P: no tach wire.** On 2P the board switches the fan's minus wire. While the fan is off, its tach wire
  then carries the fan voltage, and on this board that wire goes straight to the RP2350. With a 12V or 24V fan
  that is two to four times what the pin is rated for and can destroy it. Pull the tach contact out of the plug,
  or do not crimp it. See [Notes](#7-notes).
- **LED strips:** ARGB1 and ARGB2 take addressable strips (pin 1 V+, pin 2 DATA, pin 3 GND). RGB takes a plain
  4-wire strip with a common plus (pin 1 V+, pin 2 B, pin 3 G, pin 4 R). Keep the data wire to the first LED short
  (about 1.5 m at most).
- **Mounting:** non-conductive spacers are mandatory at all four mounting holes, such as nylon or rubber washers
  under the screw heads. Metal there can short VIN to 5V. See [Mounting](../Production#mounting).
- **Switch both supplies off and unplug USB** before you plug or unplug anything.

## 4. Klipper config

Copy [TinyFan2350.cfg](./TinyFan2350.cfg) next to your `printer.cfg`, add `[include TinyFan2350.cfg]` and enter your serial address:

```
[mcu tinyfan]
serial: /dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00
restart_method: command
```

The file defines the MCU, its temperature sensor, the onboard LED and a name for every pin (`FAN1_PWM`, `FAN1_RPM`,
`ARGB1`, `RGB`, `TH1`, ...), plus a commented example for every port.

## 5. Ports in Klipper

Examples, one per kind of port. They are alternatives: use each pin in one section only.

**4-pin PWM fan** (MODE jumper 4P)
```
[fan_generic tinyfan_fan1]
pin: !tinyfan:FAN1_PWM
tachometer_pin: ^tinyfan:FAN1_RPM
tachometer_ppr: 2
hardware_pwm: true
cycle_time: 0.00004
off_below: 0.10
```
Every fan has its own GPIO and hardware PWM slice, so all 5 fans run at independent speeds.
If the MCU is unpowered or resetting, 4-pin fans run at full speed.

**2-pin or 3-pin fan** (MODE jumper 2P)
```
[fan_generic tinyfan_fan2]
pin: tinyfan:FAN2_PWM
hardware_pwm: true
cycle_time: 0.01
kick_start_time: 0.5
off_below: 0.20
```
No `tachometer_pin` here: a fan on 2P must not have its tach wire connected. Keep `cycle_time` at 0.01 or longer.
The outputs have no flyback diode, so every switch-off of an inductive fan loads the MOSFET; at 25 kHz that
would overheat it.

**3-pin fan with RPM reading** (MODE jumper 4P)

A 3-pin fan on 4P runs at full speed whenever its supply is on, and its tach wire is safe to connect there.
To read the RPM without controlling the fan:
```
[fan_generic tinyfan_fan3]
pin: tinyfan:FAN3_PWM
tachometer_pin: ^tinyfan:FAN3_RPM
tachometer_ppr: 2
```
The `pin` only keeps Klipper satisfied; it does not change the fan's speed in this position.

**Addressable LED strip** (ARGB1 / ARGB2)
```
[neopixel tinyfan_argb1]
pin: tinyfan:ARGB1
chain_count: 20
color_order: GRB
```
`chain_count` is the number of LEDs on that port.

**Plain RGB strip** (RGB)
```
[neopixel tinyfan_rgb]
pin: tinyfan:RGB
chain_count: 1
color_order: RGB
```
A WS2811 on the board is the one "pixel"; its three outputs switch the strip's red, green and blue through MOSFETs.
The whole strip shows one colour, set with `SET_LED LED=tinyfan_rgb RED=1 GREEN=0.4 BLUE=0`. If red and blue come
out swapped, the strip is wired the other way round: use `color_order: BGR`.

**Thermistor** (TH1 - TH4)
```
[temperature_sensor chamber]
sensor_type: Generic 3950
sensor_pin: tinyfan:TH1
pullup_resistor: 4700
min_temp: -10
max_temp: 100
```

## 6. Pinout

![Pinout](../Images/TinyFan2350_Pinout.png)

|Port|GPIO|Port|GPIO|
|---|---|---|---|
|FAN1 PWM / TACH|GP0 / GP1|ARGB1|GP13|
|FAN2 PWM / TACH|GP2 / GP3|ARGB2|GP12|
|FAN3 PWM / TACH|GP4 / GP5|RGB|GP10|
|FAN4 PWM / TACH|GP6 / GP7|TH1 / TH2|GP29 / GP28|
|FAN5 PWM / TACH|GP9 / GP8|TH3 / TH4|GP27 / GP26|

GP11, GP14 and GP15 are not connected; GP16 is the LED on the module.

## 7. Notes

- **The tach inputs are not protected.** v1.0 - v1.3 had a diode or a transistor between each fan's tach wire and
  the RP2350; v1.4 connects them directly. That is fine for a fan on 4P, whose tach output only ever pulls to
  ground. On 2P the wire follows the fan's switched minus up to the fan voltage: simulated 24.0 V at the pin with a
  24 V fan, and the fan can push several hundred mA into it ([Simulation](../Simulation#tach-input)). The RP2350
  allows 5.5 V. So: tach only on 4P.
- **Fail-safe behaviour:** without a running MCU (USB unplugged, reset, Klipper stopped), 2P fans are OFF and
  4P fans are at FULL speed. Use 4P for anything that must keep cooling. The same happens while the 5V input is off.
  LED strips keep their last colour as long as their supply stays on.
- **RP2350 A2 errata (E9):** early RP2350 chips (marked `A2`) have a GPIO input leakage bug. The fan and LED outputs
  have 4.7k pull-downs and the tacho inputs use pull-ups, so they are fine. Check that the thermistors read room
  temperature correctly; modules with `A4` chips are not affected.
- **Current limits:** the board prints none and refers to the documentation: 1A per fan on VIN, 0.5A per fan on
  5V, 3A per LED port, and 3.75A per input with the 5A fuses of the parts list. The table is in
  [Build it](../Production#limits-and-safety).
- **Green LEDs:** the LED beside a fan port is lit while that port's MOSFET is on. On 2P it follows the fan's
  speed. On 4P it is the other way round: dark at full speed, brightest when the fan is told to stop.
- **LED ports:** 3A is the limit of one connector; all loads on an input together have to fit its fuse. 20 LEDs at
  full white take about 1.2A (RGB) or 1.6A (RGBW).
- **Thermistor inputs** are protected by two resistors and a diode pair each. A thermistor wire that touches 12V does
  no harm; 24V overloads one resistor after a while. Keep the wires away from 12/24V wiring all the same.
- More in [Limits and safety](../Production#limits-and-safety).
