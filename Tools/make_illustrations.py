"""Draw the documentation pictures of the TinyFan2350 (pinout, jumpers, wiring, flashing).

Run after a board change:
    1. <KiCad python>  dump_layout.py          (reads the board in ../KiCad, writes layout.json)
    2. python          make_illustrations.py   (needs matplotlib; writes the PNG files into ../Images)
"""
import math
from pathlib import Path

import tinyfan_art as art
from tinyfan_art import BLUE, GREEN, INK, NOTE, RED, YELLOW, WIRE_BLACK

IMAGES = Path(__file__).resolve().parent.parent / "Images"

# GPIO of every port, as the schematic wires the RP2350-Zero
FAN_GPIO = [("GP0", "GP1"), ("GP2", "GP3"), ("GP4", "GP5"), ("GP6", "GP7"), ("GP9", "GP8")]     # PWM, TACH
THERMISTOR_GPIO = ["GP29", "GP28", "GP27", "GP26"]
LED_NAMES = [("ARGB1", "GP13"), ("ARGB2", "GP12")]
RGB_GPIO = "GP10"
CELL = 2.54


def title(axes, width, content):
    art.label(axes, width / 2, 62, content, size=46, ha="center")


def body_centre(reference):
    left, top, right, bottom = art.FOOTPRINTS[reference]["fab"]
    return (left + right) / 2, (top + bottom) / 2


# ---------------------------------------------------------------------------------------------
# Pinout
# ---------------------------------------------------------------------------------------------
def make_pinout():
    width, height = 2000, 1560
    figure, axes = art.new_sheet(width, height)
    title(axes, width, "TinyFan2350 v1.4 Pinout")

    frame = art.Frame(500, 330, 12)
    art.draw_board(axes, frame)
    board_left, board_top = frame.p(0, 0)
    board_right, board_bottom = frame.p(art.BOARD_LENGTH, art.BOARD_WIDTH)

    # Power inputs and USB along the top edge
    inputs = [
        (art.POWER_5V, "5V in", "", [(2, "+5V"), (1, "GND")]),
        (art.POWER_VIN, "VIN in", "12V or 24V", [(2, "GND"), (1, "VIN +")]),
    ]
    for reference, heading, volts, screws in inputs:
        left, top, right, _ = art.FOOTPRINTS[reference]["fab"]
        centre_x = frame.p((left + right) / 2, 0)[0]
        art.label(axes, centre_x, 150, heading, size=24, ha="center")
        art.label(axes, centre_x, 180, volts, size=15, ha="center", colour=NOTE)
        for number, name in screws:
            pad_x, pad_y = frame.p(*art.pad_position(reference, number))
            art.leader(axes, [(pad_x, pad_y - 34), (pad_x, 240)], dot=False)
            art.label(axes, pad_x, 222, name, size=19, ha="center")
    module = art.FOOTPRINTS[art.MODULE_REFERENCE]
    module_left, module_top, module_right, module_bottom = art.module_box(module)
    usb_x = frame.p((module_left + module_right) / 2, 0)[0]
    art.label(axes, usb_x, 124, "Waveshare RP2350-Zero", size=20, ha="center")
    art.label(axes, usb_x, 152, "in a socket", size=15, ha="center", colour=NOTE)
    art.label(axes, usb_x, 214, "USB-C", size=20, ha="center")
    art.label(axes, usb_x, 240, "power and data", size=14, ha="center", colour=NOTE)
    art.leader(axes, [(usb_x, frame.p(0, module_top + 1.4)[1]), (usb_x, 256)])

    # Thermistor ports on the left edge
    for index, reference in enumerate(art.THERMISTOR_PORTS):
        left, top, _, bottom = art.FOOTPRINTS[reference]["fab"]
        edge_x, centre_y = frame.p(left, (top + bottom) / 2)
        art.leader(axes, [(edge_x + 12, centre_y - 14), (330, centre_y - 14)])
        art.label(axes, 318, centre_y - 30, "TH%d" % (index + 1), size=27, ha="right")
        art.label(axes, 318, centre_y + 3, THERMISTOR_GPIO[index], size=15, ha="right")
    art.label(axes, 318, 404, "TH pins:  1 (inner) = signal", size=15, ha="right", colour=NOTE)
    art.label(axes, 318, 430, "2 (outer) = GND", size=15, ha="right", colour=NOTE)
    art.label(axes, 318, 456, "4.7k pull-up to 3.3V", size=15, ha="right", colour=NOTE)

    # ARGB1 on the left, ARGB2 and RGB along the bottom
    left, top, right, bottom = art.FOOTPRINTS["J22"]["fab"]
    edge_x, centre_y = frame.p(left, (top + bottom) / 2)
    art.leader(axes, [(edge_x + 16, centre_y + 30), (330, centre_y + 30)])
    art.label(axes, 318, centre_y + 14, "ARGB1", size=27, ha="right")
    art.label(axes, 318, centre_y + 47, LED_NAMES[0][1], size=15, ha="right")
    art.label(axes, 318, centre_y + 73, "1 V+   2 DATA   3 GND", size=15, ha="right")
    below = [
        ("J23", "ARGB2", "1 V+   2 DATA   3 GND      %s" % LED_NAMES[1][1], 640),
        (art.RGB_PORT, "RGB", "1 V+   2 B   3 G   4 R      %s" % RGB_GPIO, 1020),
    ]
    for reference, name, pins, label_x in below:
        left, top, right, bottom = art.FOOTPRINTS[reference]["fab"]
        start_x, start_y = frame.p((left + right) / 2, bottom - 0.9)
        art.leader(axes, [(start_x, start_y), (start_x, 1262), (label_x, 1296)])
        art.label(axes, label_x, 1322, name, size=27, ha="center")
        art.label(axes, label_x, 1355, pins, size=15, ha="center")
    art.label(axes, 1020, 1383, "plain 4-wire RGB strip, driven by a WS2811 on the board", size=14, ha="center", colour=NOTE)

    # Fan ports on the right edge
    for index, reference in enumerate(art.FAN_PORTS):
        silk = next(item for item in art.LAYOUT["silk"] if item["text"] == "FAN%d" % (index + 1))
        start_x, start_y = frame.p(silk["centre"][0] + 2.2, silk["centre"][1])
        art.leader(axes, [(start_x, start_y), (1500, start_y)], dot=False)
        art.label(axes, 1512, start_y - 15, "FAN%d" % (index + 1), size=27)
        art.label(axes, 1512, start_y + 18, "PWM  %s     TACH  %s" % FAN_GPIO[index], size=15)

    # Fan port detail, top right
    detail = art.frame_for("J5", 1500, 142, 22)
    art.draw_jst(axes, detail, art.FOOTPRINTS["J5"])
    art.label(axes, 1636, 114, "Fan port", size=22, ha="center")
    for number, name in [(4, "PWM"), (3, "TACH"), (2, "GND"), (1, "V+")]:
        pad_x, pad_y = detail.p(*art.pad_position("J5", number))
        art.leader(axes, [(pad_x, pad_y), (pad_x, 284)], dot=False)
        art.label(axes, pad_x, 302, str(number), size=17, ha="center")
        art.label(axes, pad_x, 326, name, size=14, ha="center")
    art.label(axes, 1800, 190, "V+ = VIN or 5V", size=14, colour=NOTE)
    art.label(axes, 1800, 214, "(VOLT jumper)", size=14, colour=NOTE)
    art.label(axes, 1500, 362, "Pin 1 is V+, not GND as on v1.3", size=15, colour=RED)

    # Notes, bottom left
    notes = [
        "F1 (VIN) and F2 (5V): soldered 1206 fuses, 5A in the parts list",
        "The RP2350-Zero is powered by its USB-C cable only",
        "The 5V input also feeds the fan and LED drivers:",
        "without it no port can be switched",
        "GP11, GP14 and GP15 are not connected",
    ]
    for index, content in enumerate(notes):
        art.label(axes, 40, 1392 + index * 27, content, size=16, colour=NOTE)
    art.label(
        axes, 40, 1392 + len(notes) * 27,
        "Mounting holes: non-conductive washers (nylon or rubber) are mandatory", size=16, colour=RED,
    )

    # Jumper legend, bottom right
    art.label(axes, 1440, 1262, "Jumpers", size=24)
    mode = art.Frame(1468, 1326, 15)
    for column in range(3):
        art.draw_header_cell(axes, mode, (column * CELL, 0))
    art.draw_jumper_cap(axes, mode, (CELL, 0), (2 * CELL, 0), BLUE)
    art.label(axes, 1600, 1300, "MODE  (under each fan port)", size=17)
    art.label(axes, 1600, 1328, "right pair = 4P :  4-pin PWM fan", size=15)
    art.label(axes, 1600, 1354, "left pair = 2P :  2- or 3-pin fan", size=15)
    volt = art.Frame(1506, 1410, 15)
    for row in range(3):
        art.draw_header_cell(axes, volt, (0, row * CELL))
    art.draw_jumper_cap(axes, volt, (0, 0), (0, CELL), RED)
    art.label(axes, 1600, 1410, "VOLT  (right of each fan port)", size=17)
    art.label(axes, 1600, 1438, "upper pair = VIN  (12V or 24V)", size=15)
    art.label(axes, 1600, 1464, "lower pair = 5V", size=15)
    art.label(axes, 1600, 1504, "LED ports: one VOLT jumper each,", size=14, colour=NOTE)
    art.label(axes, 1600, 1528, "printed  +5V  V  VIN", size=14, colour=NOTE)

    art.save_sheet(figure, IMAGES / "TinyFan2350_Pinout.png")


# ---------------------------------------------------------------------------------------------
# Jumpers
# ---------------------------------------------------------------------------------------------
def option_card(axes, x, y, colour, horizontal, capped, prints, heading, lines):
    """One jumper position: a 3-pin header on a piece of board, plus its meaning.

    capped = which two of the three pins carry the cap (0 = first two, 1 = last two);
    prints = the board's print at the two ends of the header.
    """
    card_width, card_height = 690, 330
    art.rect(axes, x, y, card_width, card_height, "#fafafa", radius=14, line=1.4, edge="#9a9a9a", z=1)
    art.rect(axes, x + 22, y + 22, 204, 286, art.BOARD, radius=10, line=1.8, z=2)
    scale = 27
    if horizontal:
        scale = 23
        header = art.Frame(x + 124 - scale * CELL, y + 150, scale)
        cells = [(index * CELL, 0) for index in range(3)]
        art.label(axes, x + 66, y + 222, prints[0], size=19, ha="center", colour=art.BOARD_PRINT)
        art.label(axes, x + 182, y + 222, prints[1], size=19, ha="center", colour=art.BOARD_PRINT)
    else:
        header = art.Frame(x + 124, y + 165 - scale * CELL, scale)
        cells = [(0, index * CELL) for index in range(3)]
        art.label(axes, x + 124, y + 52, prints[0], size=19, ha="center", colour=art.BOARD_PRINT)
        art.label(axes, x + 124, y + 280, prints[1], size=19, ha="center", colour=art.BOARD_PRINT)
    for cell in cells:
        art.draw_header_cell(axes, header, cell)
    art.draw_jumper_cap(axes, header, cells[capped], cells[capped + 1], colour)
    art.label(axes, x + 250, y + 62, heading, size=25)
    for index, content in enumerate(lines):
        if content.startswith("  "):
            art.code_text(axes, x + 262, y + 116 + index * 36, content.strip(), size=18, colour=INK)
        else:
            art.label(axes, x + 250, y + 116 + index * 36, content, size=17)


def make_jumpers():
    width, height = 2000, 1330
    figure, axes = art.new_sheet(width, height)
    title(axes, width, "TinyFan2350 v1.4 Jumpers")

    # One fan channel, enlarged
    region = (53.6, 8.4, 77.6, 23.4)
    scale = 21
    channel = art.Frame(40 - scale * region[0], 180 - scale * region[1], scale)
    art.draw_board_piece(axes, channel, region, ["J5", "J6", "J7"])
    art.draw_jumper_cap(axes, channel, *art.jumper_pads("J6", 1, 2), colour=BLUE)
    art.draw_jumper_cap(axes, channel, *art.jumper_pads("J7", 2, 3), colour=RED)
    art.label(axes, 292, 150, "One fan channel (FAN1)", size=20, ha="center")
    mode_x, mode_y = channel.p(*art.pad_position("J6", 2))
    volt_x, volt_y = channel.p(*art.pad_position("J7", 2))
    art.leader(axes, [(mode_x, mode_y + 52), (mode_x - 30, 566)], dot=False)
    art.leader(axes, [(volt_x, volt_y + 110), (volt_x, 566)], dot=False)
    art.label(axes, mode_x - 30, 592, "MODE jumper", size=21, ha="center")
    art.label(axes, mode_x - 30, 622, "(under the port, blue)", size=15, ha="center", colour=NOTE)
    art.label(axes, volt_x, 592, "VOLT jumper", size=21, ha="center")
    art.label(axes, volt_x, 622, "(beside it, red)", size=15, ha="center", colour=NOTE)

    # LED ports: where their jumpers are
    art.label(axes, 40, 700, "LED ports: one VOLT jumper each", size=20)
    led_region = (2.4, 45.6, 44.0, 66.6)
    led_scale = 12.6
    leds = art.Frame(40 - led_scale * led_region[0], 728 - led_scale * led_region[1], led_scale)
    art.draw_board_piece(axes, leds, led_region, ["J21", "J22", "J23", "J24", art.RGB_PORT, art.RGB_VOLT_JUMPER], skip=("V", "D", "G", "B", "R"))
    for reference in art.LED_VOLT_JUMPERS + [art.RGB_VOLT_JUMPER]:
        art.draw_jumper_cap(axes, leds, *art.jumper_pads(reference, 1, 2), colour=RED)
    led_notes = [
        "The cap sits on the middle pin and on the",
        "pin printed +5V or VIN.",
        "+5V is at the top of the ARGB1 jumper and",
        "at the bottom of the fan jumpers:",
        "read the print, not the position.",
    ]
    for index, content in enumerate(led_notes):
        art.label(axes, 40, 1030 + index * 30, content, size=16)

    # The four positions of a fan channel
    art.label(axes, 600, 150, "MODE jumper  -  what kind of fan", size=22)
    art.label(axes, 1306, 150, "VOLT jumper  -  which supply", size=22)
    option_card(
        axes, 590, 176, BLUE, True, 1, ("2P", "4P"), "4P  =  4-pin PWM fan",
        ["The fan's minus is always connected,", "the MOSFET pulls the PWM wire.", "In Klipper:",
         "  pin: !tinyfan:FAN1_PWM", "  cycle_time: 0.00004"],
    )
    option_card(
        axes, 590, 526, BLUE, True, 0, ("2P", "4P"), "2P  =  2- or 3-pin fan",
        ["The MOSFET switches the fan's minus.", "Leave the tach wire out of the plug!", "In Klipper:",
         "  pin: tinyfan:FAN1_PWM", "  cycle_time: 0.01"],
    )
    option_card(
        axes, 1296, 176, RED, False, 0, ("VIN", "+5V"), "VIN  =  12V or 24V",
        ["The port is fed from the VIN input,", "so it gets whatever you connect", "there: 12V or 24V.", "",
         "12V / 24V fans and LED strips"],
    )
    option_card(
        axes, 1296, 526, RED, False, 1, ("VIN", "+5V"), "5V  =  5V input",
        ["The port is fed from the 5V input.", "", "", "",
         "5V fans, WS2812B / SK6812 strips"],
    )

    # Warnings
    art.rect(axes, 590, 890, 1396, 400, "#fff4f2", radius=14, line=1.8, edge=RED, z=1)
    art.label(axes, 620, 934, "Set every jumper BEFORE power-on!", size=27, colour=RED)
    warnings = [
        "A 5V fan or a 5V LED strip on VIN (12V / 24V) will be destroyed  -  check twice.",
        "No MODE jumper = the fan never runs.     No VOLT jumper = the port has no power.",
        "A 2- or 3-pin fan set to 4P runs at full speed whenever its supply is on.",
        "2P with the tach wire connected puts the fan voltage on the RP2350: on 12V or 24V that can destroy it.",
        "A 3-pin fan: on 4P its RPM can be read, but it always runs at full speed. On 2P its speed can be set,",
        "but its tach wire has to stay out of the plug.",
        "Nothing can be switched without the 5V input: it feeds the drivers of the fan and LED outputs.",
        "VIN is whatever you feed into the VIN input: a port on VIN gets 12V if that input gets 12V.",
    ]
    for index, content in enumerate(warnings):
        art.label(axes, 620, 984 + index * 38, content, size=17.5)

    art.save_sheet(figure, IMAGES / "TinyFan2350_Jumpers.png")


# ---------------------------------------------------------------------------------------------
# Wiring
# ---------------------------------------------------------------------------------------------
def fan_icon(axes, x, y, radius):
    art.rect(axes, x - radius, y - radius, 2 * radius, 2 * radius, "#4a4a4c", radius=radius * 0.22, line=1.6, z=4)
    art.circle(axes, x, y, radius * 0.86, "#e9e9e9", line=1.4, z=4.1)
    for blade in range(5):
        angle = 2 * math.pi * blade / 5
        tip = (x + radius * 0.78 * math.cos(angle), y + radius * 0.78 * math.sin(angle))
        side = (x + radius * 0.6 * math.cos(angle + 0.75), y + radius * 0.6 * math.sin(angle + 0.75))
        art.polygon(axes, [(x, y), tip, side], "#9a9a9a", line=1.1, z=4.2)
    art.circle(axes, x, y, radius * 0.3, "#4a4a4c", line=1.3, z=4.3)


FAN_PIN_NAMES = {1: "V+", 2: "GND", 3: "TACH", 4: "PWM"}


def fan_case(axes, x, y, wires, heading, lines, loose=None):
    """A fan port, as it sits on the board, with the plugged wires; wires = list of (pin number, colour).

    loose = (pin number, colour) of a wire that must stay out of the plug.
    """
    port = art.frame_for("J5", x + 10, y + 62, 21)
    art.draw_jst(axes, port, art.FOOTPRINTS["J5"])
    used = {number for number, _ in wires}
    fan_x, fan_y = x + 140, y + 318
    for number in (1, 2, 3, 4):
        pad_x, pad_y = port.p(*art.pad_position("J5", number))
        colour = INK if number in used else "#b0b0b0"
        art.label(axes, pad_x, y + 16, str(number), size=16, ha="center", colour=colour)
        art.label(axes, pad_x, y + 40, FAN_PIN_NAMES[number], size=13, ha="center", colour=colour)
    for number, colour in wires:
        pad_x, pad_y = port.p(*art.pad_position("J5", number))
        end_x = fan_x - 27 + 18 * (4 - number)
        art.curve(
            axes, [(pad_x, pad_y), (pad_x, pad_y + 70), (end_x, fan_y - 120), (end_x, fan_y - 40)],
            colour, width=5.5, z=5,
        )
    if loose:
        number, colour = loose
        end_x = fan_x - 27 + 18 * (4 - number)
        free_x, free_y = x + 8, fan_y - 62
        art.curve(
            axes, [(free_x, free_y), (free_x + 60, free_y - 6), (end_x, fan_y - 100), (end_x, fan_y - 40)],
            colour, width=5.5, z=5,
        )
        art.line(axes, [(free_x - 16, free_y - 16), (free_x + 16, free_y + 16)], width=3.4, colour=RED, z=9)
        art.line(axes, [(free_x - 16, free_y + 16), (free_x + 16, free_y - 16)], width=3.4, colour=RED, z=9)
        art.label(axes, free_x - 4, free_y + 38, "tach", size=14, colour=NOTE)
    fan_icon(axes, fan_x, fan_y, 48)
    art.label(axes, x + 10, y + 412, heading, size=23)
    for index, content in enumerate(lines):
        art.label(axes, x + 10, y + 450 + index * 28, content, size=16, colour=RED if content.startswith("!") else INK)


def make_wiring():
    width, height = 2000, 1500
    figure, axes = art.new_sheet(width, height)
    title(axes, width, "TinyFan2350 v1.4 Wiring")

    # --- power ---------------------------------------------------------------------------
    art.label(axes, 40, 150, "Power inputs", size=28)
    region = (0.0, -0.2, 80.0, 25.6)
    power = art.Frame(40, 330 - 10.4 * region[1], 10.4)
    art.draw_board_piece(
        axes, power, region,
        [art.POWER_5V, art.POWER_VIN, art.MODULE_REFERENCE, "F1", "F2", "H1", "H3", "C1", "C2", "C3", "C4"],
        skip=("P", "T", "G", "V", "FAN1", "TH1", "2P    4P", "VIN", "+5V", "GND"),
    )
    supply = [
        (art.POWER_5V, 2, RED, "+5V", -1), (art.POWER_5V, 1, BLUE, "GND", 1),
        (art.POWER_VIN, 2, BLUE, "GND", -1), (art.POWER_VIN, 1, RED, "+12V or +24V", 1),
    ]
    for reference, number, colour, name, side in supply:
        pad_x, pad_y = power.p(*art.pad_position(reference, number))
        top_y = power.p(0, art.FOOTPRINTS[reference]["fab"][1])[1]
        art.curve(
            axes, [(pad_x + side * 30, 196), (pad_x + side * 30, 250), (pad_x, 250), (pad_x, top_y - 50)],
            colour, width=8.0, z=5,
        )
        art.rect(axes, pad_x - 10, top_y - 54, 20, 36, colour, radius=4, line=1.5, z=6)
        art.rect(axes, pad_x - 5, top_y - 18, 10, 24, art.SILVER, line=1.3, z=6)
        art.label(axes, pad_x + side * 46, 208, name, size=19, ha="left" if side > 0 else "right")
    module = art.FOOTPRINTS[art.MODULE_REFERENCE]
    module_left, module_top, module_right, _ = art.module_box(module)
    usb_x, usb_y = power.p((module_left + module_right) / 2, module_top - 1.0)
    art.curve(axes, [(usb_x, 196), (usb_x, 240), (usb_x, 270), (usb_x, usb_y + 4)], "#4a4a4c", width=16, z=3)
    art.label(axes, usb_x, 172, "USB to the Pi", size=17, ha="center")
    notes = [
        "VIN takes 12V or 24V. The board does not convert voltages:",
        "VIN ports get what you feed into VIN, 5V ports need the 5V input.",
        "The 5V input is needed in every case: it feeds the drivers of all fan",
        "and LED outputs. Without it nothing can be switched.",
        "+ is the outer screw of each terminal, GND the one next to the module.",
        "F1 (VIN) and F2 (5V) are soldered 1206 fuses, 5A in the parts list.",
        "Neither input is protected against reversed polarity: check it first.",
        "The RP2350-Zero is powered by its USB-C cable, not by these inputs.",
    ]
    for index, content in enumerate(notes):
        art.label(axes, 40, 650 + index * 32, content, size=17)

    art.rect(axes, 40, 930, 850, 262, "#fff9e6", radius=14, line=1.6, edge="#c9a227", z=1)
    art.label(axes, 66, 970, "Before the first power-up", size=24)
    checklist = [
        "1.  Every used port has its jumpers set (see the jumper picture).",
        "2.  Polarity checked on both terminals with a multimeter.",
        "3.  No fan on 2P has its tach wire in the plug.",
        "4.  Each input loaded to 3.75A at most with its 5A fuse (5 fans x 0.6A = 3A).",
        "5.  RP2350-Zero in its socket, USB-C pointing off the board edge.",
        "6.  Non-conductive washers (nylon or rubber) at all four mounting holes.",
    ]
    for index, content in enumerate(checklist):
        art.label(axes, 66, 1014 + index * 30, content, size=16)

    art.rect(axes, 40, 1220, 850, 240, "#fff4f2", radius=14, line=1.8, edge=RED, z=1)
    art.label(axes, 66, 1260, "Fan plugs are wired differently from v1.3", size=24, colour=RED)
    changed = [
        "Pin 1 is V+ and pin 2 is GND now, the other way round than on v1.3",
        "and on a PC fan plug. A plug wired for v1.3 puts reversed voltage",
        "on the fan. The LED ports changed too: 1 V+, 2 DATA, 3 GND.",
        "The board prints the order next to FAN1, ARGB1, ARGB2 and RGB.",
    ]
    for index, content in enumerate(changed):
        art.label(axes, 66, 1308 + index * 34, content, size=16)

    # --- fans -----------------------------------------------------------------------------
    art.label(axes, 960, 150, "Fan ports  (FAN1 - FAN5)", size=28)
    fan_case(
        axes, 950, 190, [(1, RED), (2, WIRE_BLACK), (3, YELLOW), (4, BLUE)],
        "4-pin PWM fan", ["MODE jumper: 4P", "speed control and RPM", "at every speed"],
    )
    fan_case(
        axes, 1300, 190, [(1, RED), (2, WIRE_BLACK)],
        "3-pin fan", ["MODE jumper: 2P", "! tach wire NOT in the plug", "no RPM reading"],
        loose=(3, YELLOW),
    )
    fan_case(
        axes, 1650, 190, [(1, RED), (2, WIRE_BLACK)],
        "2-pin fan", ["MODE jumper: 2P", "wires in positions 1-2"],
    )
    fan_notes = [
        "Seen as on the board: pin 1 (V+) is on the right, next to the VOLT jumper. The print reads  P T G V.",
        "max 1A per fan on VIN, 0.5A on 5V.  VOLT jumper: VIN for 12V / 24V fans, 5V for 5V fans.",
        "Every fan plugs in with a 4-position JST-XH housing; unused positions stay empty.",
        "A 3-pin fan can also sit on 4P with all three wires: full speed all the time, with RPM reading.",
    ]
    for index, content in enumerate(fan_notes):
        art.label(axes, 960, 760 + index * 28, content, size=15.5, colour=NOTE)

    # --- LED strips -----------------------------------------------------------------------
    art.label(axes, 960, 912, "LED ports  (ARGB1, ARGB2, RGB)", size=28)
    led = art.frame_for("J23", 990, 986, 19)
    art.draw_jst(axes, led, art.FOOTPRINTS["J23"])
    strip_x, strip_y = 1330, 968
    art.rect(axes, strip_x, strip_y, 300, 56, "#f1f1f1", radius=6, line=1.6, z=4)
    for pixel in range(5):
        art.rect(axes, strip_x + 22 + pixel * 56, strip_y + 12, 32, 32, "#ffffff", radius=4, line=1.3, z=4.1)
        art.circle(axes, strip_x + 38 + pixel * 56, strip_y + 28, 9, [RED, GREEN, BLUE, YELLOW, RED][pixel], line=1.0, z=4.2)
    for number, colour, name in [(1, RED, "V+"), (2, GREEN, "DATA"), (3, WIRE_BLACK, "GND")]:
        pad_x, pad_y = led.p(*art.pad_position("J23", number))
        end_y = strip_y + 10 + 18 * (number - 1)
        art.curve(axes, [(pad_x, pad_y), (pad_x, pad_y - 90 + 12 * number), (strip_x - 150, end_y), (strip_x, end_y)], colour, width=5.5, z=5)
        art.label(axes, pad_x, 1116, str(number), size=16, ha="center")
        art.label(axes, pad_x, 1140, name, size=13, ha="center")
    art.label(axes, 1660, 984, "ARGB1, ARGB2:", size=17)
    art.label(axes, 1660, 1012, "addressable strips", size=15, colour=NOTE)

    rgb = art.frame_for(art.RGB_PORT, 990, 1206, 19)
    art.draw_jst(axes, rgb, art.FOOTPRINTS[art.RGB_PORT])
    strip_y = 1190
    art.rect(axes, strip_x, strip_y, 300, 56, "#f1f1f1", radius=6, line=1.6, z=4)
    for pixel in range(5):
        art.rect(axes, strip_x + 22 + pixel * 56, strip_y + 12, 32, 32, "#ffffff", radius=4, line=1.3, z=4.1)
        art.circle(axes, strip_x + 38 + pixel * 56, strip_y + 28, 9, "#c77dff", line=1.0, z=4.2)
    for number, colour, name in [(1, "#f1f1f1", "V+"), (2, BLUE, "B"), (3, GREEN, "G"), (4, RED, "R")]:
        pad_x, pad_y = rgb.p(*art.pad_position(art.RGB_PORT, number))
        end_y = strip_y + 6 + 14.6 * (number - 1)
        art.curve(axes, [(pad_x, pad_y), (pad_x, pad_y - 96 + 12 * number), (strip_x - 150, end_y), (strip_x, end_y)], colour, width=5.0, z=5)
        art.label(axes, pad_x, 1336, str(number), size=16, ha="center")
        art.label(axes, pad_x, 1360, name, size=13, ha="center")
    art.label(axes, 1660, 1206, "RGB:", size=17)
    art.label(axes, 1660, 1234, "plain 4-wire RGB strip", size=15, colour=NOTE)
    art.label(axes, 1660, 1258, "(common +)", size=15, colour=NOTE)
    led_notes = [
        "ARGB: WS2812B, SK6812 (5V), WS2811 (12V).  RGB: one colour for the whole strip, set like one pixel.",
        "VOLT jumper: 5V for 5V strips, VIN for 12V / 24V strips.  max 3A per port.",
        "Data is driven with 5V. Keep the wire to the first LED short: about 1.5 m at most (simulated).",
    ]
    for index, content in enumerate(led_notes):
        art.label(axes, 960, 1404 + index * 27, content, size=15.5, colour=NOTE)

    art.save_sheet(figure, IMAGES / "TinyFan2350_Wiring.png")


# ---------------------------------------------------------------------------------------------
# Flashing
# ---------------------------------------------------------------------------------------------
def step_card(axes, x, y, width, number, heading, lines, commands, result):
    art.rect(axes, x, y, width, 292, "#fafafa", radius=14, line=1.4, edge="#9a9a9a", z=1)
    art.circle(axes, x + 46, y + 48, 27, INK, line=0, z=3)
    art.label(axes, x + 46, y + 47, str(number), size=27, ha="center", colour="#ffffff")
    art.label(axes, x + 92, y + 48, heading, size=27)
    for index, content in enumerate(lines):
        art.label(axes, x + 30, y + 102 + index * 30, content, size=17)
    strip_y = y + 92 + len(lines) * 30
    strip_height = art.terminal_strip(axes, x + 26, strip_y, width - 52, commands, size=16)
    art.label(axes, x + 30, strip_y + strip_height + 30, result, size=17, colour=GREEN)


def make_flashing():
    width, height = 2000, 1240
    figure, axes = art.new_sheet(width, height)
    title(axes, width, "Flashing: Katapult + Klipper")

    # The module with its two buttons, USB-C up as on the board
    footprint = art.FOOTPRINTS[art.MODULE_REFERENCE]
    module_left, module_top, module_right, module_bottom = art.module_box(footprint)
    scale = 20
    module = art.Frame(190 - scale * module_left, 300 - scale * module_top, scale)
    art.draw_module(axes, module, footprint, highlight="BOOT")
    buttons = art.module_buttons(footprint)
    usb_x = module.p((module_left + module_right) / 2, 0)[0]
    art.label(axes, usb_x, 826, "Waveshare RP2350-Zero", size=22, ha="center")
    art.curve(axes, [(usb_x, 136), (usb_x, 190), (usb_x, 230), (usb_x, 282)], "#4a4a4c", width=16, z=3)
    art.label(axes, usb_x + 26, 156, "USB to the Pi", size=16)
    boot_x, boot_y = module.p(*buttons["BOOT"])
    run_x, run_y = module.p(*buttons["RUN"])
    art.leader(axes, [(boot_x - 34, boot_y), (120, boot_y), (120, 806)], dot=False)
    art.label(axes, 120, 834, "BOOT", size=27, ha="center")
    art.label(axes, 120, 868, "hold it while", size=15, ha="center", colour=NOTE)
    art.label(axes, 120, 892, "plugging in", size=15, ha="center", colour=NOTE)
    art.leader(axes, [(run_x + 34, run_y), (620, run_y), (620, 806)], dot=False)
    art.label(axes, 620, 834, "RUN", size=27, ha="center")
    art.label(axes, 620, 868, "= reset", size=15, ha="center", colour=NOTE)

    art.rect(axes, 40, 940, 660, 250, "#fff9e6", radius=14, line=1.6, edge="#c9a227", z=1)
    art.label(axes, 66, 980, "Good to know", size=24)
    hints = [
        "Double-click RUN (twice within half a second):",
        "the board waits in Katapult for a firmware.",
        "It then shows up as  usb-katapult_rp2350_...",
        "The RGB LED on the module cannot be used",
        "as Katapult status LED - leave that option off.",
    ]
    for index, content in enumerate(hints):
        art.label(axes, 66, 1026 + index * 32, content, size=16)

    # The three steps
    card_x, card_width = 760, 1200
    step_card(
        axes, card_x, 150, card_width, 1, "Flash Katapult  (once)",
        ["Hold BOOT and plug the board into the Pi.  lsusb shows  2e8a:000f RP2350 Boot."],
        ["cd ~/katapult && make menuconfig && make", "make flash"],
        "->  /dev/serial/by-id/usb-katapult_rp2350_XXXX-if00",
    )
    step_card(
        axes, card_x, 482, card_width, 2, "Flash Klipper through Katapult",
        ["Build Klipper with  Bootloader offset = 16KiB bootloader."],
        ["cd ~/klipper && make menuconfig && make",
         "python3 ~/katapult/scripts/flashtool.py -d /dev/serial/by-id/usb-katapult_rp2350_XXXX-if00"],
        "->  /dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00      (goes into TinyFan2350.cfg)",
    )
    step_card(
        axes, card_x, 814, card_width, 3, "Later updates  -  no buttons",
        ["The flash tool restarts Klipper into Katapult, uploads and starts it again."],
        ["cd ~/klipper && make clean && make",
         "python3 ~/katapult/scripts/flashtool.py -d /dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00"],
        "->  /dev/serial/by-id/usb-Klipper_rp2350_XXXX-if00      (unchanged)",
    )
    for arrow_y in (442, 774):
        art.arrow(axes, (card_x + card_width / 2, arrow_y + 2), (card_x + card_width / 2, arrow_y + 38), width=4.0, head=22)
    art.label(axes, card_x + 26, 1150, "Stop Klipper first:  sudo systemctl stop klipper      and start it afterwards:  sudo systemctl start klipper", size=16, colour=NOTE)

    art.save_sheet(figure, IMAGES / "TinyFan2350_Flashing.png")


# ---------------------------------------------------------------------------------------------
# menuconfig screens
# ---------------------------------------------------------------------------------------------
def make_menuconfig(file_name, window_title, rows, marked_row, note):
    """Drawing of a `make menuconfig` screen; marked_row gets a red frame and the note."""
    width, row_height, top = 1500, 36, 84
    height = top + row_height * len(rows) + 150
    figure, axes = art.new_sheet(width, height)
    grey, yellow = "#c4c4c4", "#c9c530"
    art.rect(axes, 0, 0, width, height, grey, line=0, z=1)
    art.code_text(axes, 8, 17, "(Top)", size=22, colour=INK)
    art.rect(axes, 0, 34, width, 36, yellow, line=0, z=2)
    art.code_text(axes, width / 2, 52, window_title, size=22, colour="#555555", ha="center")
    for index, content in enumerate(rows):
        centre_y = top + row_height * (index + 0.5)
        if index == 0:
            art.rect(axes, 4, centre_y - 16, 13.3 * len(content) + 10, 32, "#1433c9", line=0, z=2)
            axes.text(
                10, centre_y, content, family="DejaVu Sans Mono", weight="bold",
                fontsize=art.px_to_pt(22), va="center", color="#ffffff", zorder=9,
            )
        else:
            art.code_text(axes, 10, centre_y, content, size=22, colour=INK)
        if index == marked_row:
            text_width = 13.3 * len(content.rstrip())
            art.rect(axes, 56, centre_y - 17, text_width - 44, 34, "none", radius=7, line=3.0, edge=RED, z=10)
            art.arrow(axes, (text_width + 150, centre_y), (text_width + 26, centre_y), width=3.0, colour=RED, head=20)
            art.label(axes, text_width + 162, centre_y, note, size=19, colour=RED)
    bottom = top + row_height * len(rows) + 30
    art.rect(axes, 0, bottom, width, 34, yellow, line=0, z=2)
    art.code_text(axes, 8, bottom + 58, "[Space/Enter] Toggle/enter      [?] Help            [/] Search", size=22, colour="#555555")
    art.code_text(axes, 8, bottom + 92, "[Q] Quit (prompts for save)     [ESC] Leave menu", size=22, colour="#555555")
    art.save_sheet(figure, IMAGES / file_name)


def make_menuconfigs():
    make_menuconfig(
        "Menuconfig_Katapult.png", "Katapult Configuration",
        [
            "    Micro-controller Architecture (Raspberry Pi RP2040/RP235x)  --->",
            "    Processor model (rp2350)  --->",
            "    Build Katapult deployment application (Do not build)  --->",
            "    Communication Interface (USBSERIAL)  --->",
            "    USB ids  --->",
            "    Build Optimization Override (Size (-Os))  --->",
            "()  GPIO pins to set on bootloader entry",
            "[*] Support bootloader entry on rapid double click of reset button",
            "[ ] Enable bootloader entry on button (or gpio) state",
            "[ ] Enable Status LED",
        ],
        1, "rp2350",
    )
    klipper_rows = [
        "[*] Enable extra low-level configuration options",
        "    Micro-controller Architecture (Raspberry Pi RP2040/RP235x)  --->",
        "    Processor model (rp2350)  --->",
        "    Bootloader offset (%s)  --->",
        "    Communication Interface (USBSERIAL)  --->",
        "    USB ids  --->",
        "[*] Optimize stepper code for 'step on both edges'",
        "()  GPIO pins to set at micro-controller startup",
    ]
    make_menuconfig(
        "Menuconfig_Klipper_Katapult.png", "Klipper Firmware Configuration",
        [row % "16KiB bootloader" if "%s" in row else row for row in klipper_rows],
        3, "needed for Katapult",
    )
    make_menuconfig(
        "Menuconfig_Klipper.png", "Klipper Firmware Configuration",
        [row % "No bootloader" if "%s" in row else row for row in klipper_rows],
        3, "without Katapult",
    )


if __name__ == "__main__":
    make_pinout()
    make_jumpers()
    make_wiring()
    make_flashing()
    make_menuconfigs()
