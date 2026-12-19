# Klipper TinyFan2350

A small Klipper fan / LED / thermistor controller based on the **Waveshare RP2350-Zero**, derived from [Gi7mo/TinyFan](https://github.com/Gi7mo/TinyFan).

<p align="center">
  <img src="./Images/TinyFan2350_top.png" width="49%" alt="Top side">
  <img src="./Images/TinyFan2350_iso.png" width="49%" alt="View from the LED ports">
</p>

|[• Build it](./Production)|[• Set it up](./Klipper)|[• Mount it](./Mount)|
|---|---|---|
|Order the PCB, parts list, soldering, known issues|Flashing, jumpers, wiring, Klipper config|Printable DIN rail mount|

## Features
- **5 fan ports** (JST-XH 4-pin) for 2-, 3- and 4-pin fans, 1A each on VIN and 0.5A on 5V
  - every fan has its own PWM output and tacho input -> independent speeds
  - per fan: mode jumper (**4P** = 4-pin PWM, **2P** = switched minus), voltage jumper (**VIN** or **5V**) and a green LED
- **2 addressable LED ports** (JST-XH 3-pin), data driven with 5V, VIN or 5V per port, 3A per connector
- **1 RGB port** (JST-XH 4-pin) for a plain 4-wire RGB strip on VIN or 5V: a WS2811 on the board switches the three
  colours through MOSFETs, so Klipper sets it like one neopixel
- **4 thermistor ports** (JST-XH 2-pin) on the RP2350 ADC, each protected by two resistors and a diode pair
- The fan MOSFETs and the LED data lines are driven with 5V by 74AHCT125 buffers, not straight from the RP2350
- Inputs: **12/24V (VIN)** and **5V** for the fans and LEDs, on screw terminals, each with a soldered 1206 fuse;
  no converters on board
- The RP2350-Zero is powered by its own **USB-C** cable, so the board cannot feed power back into the USB host
- 2 layers, 1 oz copper, black solder mask; every part is on the top side, the bottom is empty; socketed MCU
- 80 x 75 mm, 4x M3 mounting holes (73 x 68 mm). Non-conductive spacers, such as nylon or rubber washers, are
  [mandatory](./Production#mounting) there
- Printable [DIN rail mount](./Mount)

## Files
|[Pinout](./Images/TinyFan2350_Pinout.png)|[Schematic](./Production/TinyFan2350_Schematic.pdf)|[Klipper config](./Klipper/TinyFan2350.cfg)|[KiCad project](./KiCad)|[Simulation](./Simulation)|[Pictures](./Images)|[Download](https://github.com/mokshmridul/TinyFan2350/releases/latest)|
|---|---|---|---|---|---|---|

## Notes
- Original TinyFan by [Gi7mo](https://github.com/Gi7mo/TinyFan), idea by [Rama](https://github.com/Ramalama2).
- Board revision **v1.4** is a new board, designed by Biskut: smaller, one-sided, with the RGB port, 5V drivers,
  protected thermistor inputs and a LED per fan. See [New in v1.4](./Production#new-in-v14).
- **Release v1.41** holds the final layout of that board: the same circuit with wider copper for VIN and a new
  print. The board itself still reads `v1.4`. See
  [The final layout](./Production#the-final-layout-release-v141).
- **v1.4 has not been built or tested yet, and its design review found issues that decide how the board may be
  used:** the tach inputs are unprotected, so a fan on 2P must not have its tach wire connected; there are no
  flyback diodes; the indicator LEDs see reverse voltage on 2P; live copper lies under the mounting screws, so
  non-conductive spacers are mandatory there; and the board prints no current limits. Read
  [Known issues in v1.4](./Production#known-issues-in-v14) and
  [Limits and safety](./Production#limits-and-safety) before you order or wire one.
- v1.4 does not replace a v1.3 board plug for plug: the fan and LED connectors start with V+ at pin 1 now, several
  GPIOs moved and the EXP header is gone. Everything for v1.3 (board, config, mount, fan bridge) stays available as
  [release v1.31](https://github.com/mokshmridul/TinyFan2350/tree/v1.31).

## License
GPL-3.0, the same as the original TinyFan. See [LICENSE](./LICENSE).

## Disclaimer
This project is provided on an "as-is" basis, without any warranty of any kind. I am not responsible for any damage, injury, loss or other issues caused by building or using it. If you choose to build or use this board, you do so entirely at your own risk.
