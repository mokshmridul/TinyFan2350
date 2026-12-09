"""Simplified 3D model of the Waveshare RP2350-Zero for the KiCad 3D view, the board pictures and the STEP export.

The board's footprint (3RD_PARTY_LIBRARY:MODULE_RP2040-ZERO) asks for the model file
KiCad/3RD_PARTY_LIBRARY.3dshapes/RP2040-ZERO.step.gz, which was not part of the delivered project. This script
writes a light stand-in under that name: outline, pads, USB-C, buttons, LED, the larger chips and the two pin
header strips the module is soldered to. The footprint itself is not changed.

The footprint turns the model by -90 degrees about X and lifts it by 8.5 mm, the height of the female headers
on the board. So the file is written in this frame: X across the module (5V / BOOT side at -9 mm), Y up
(0 = top of the female headers), Z along the module (USB-C at -11.75 mm).

Run with CadQuery 2.x:  python make_rp2350_zero_model.py
"""
import gzip
import tempfile
from pathlib import Path

import cadquery as cq

WIDTH = 18.0
LENGTH = 23.5
PCB_THICKNESS = 0.8
PAD_INSET = 1.389           # pad row to the long edges
FIRST_PAD_Y = 21.91         # pad next to the USB-C connector (5V on one side, GP0 on the other)
PAD_PITCH = 2.54
HEADER_HEIGHT = 2.54        # plastic body of the male pin headers under the module
PIN_SIZE = 0.64
PIN_BELOW_HEADER = 3.0      # the rest of the pin is inside the female header

BLUE = cq.Color(0.09, 0.25, 0.55)
GOLD = cq.Color(0.86, 0.69, 0.25)
METAL = cq.Color(0.80, 0.81, 0.83)
BUTTON = cq.Color(0.90, 0.90, 0.88)
DARK = cq.Color(0.08, 0.08, 0.09)
WHITE = cq.Color(0.96, 0.96, 0.94)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def pad_positions():
    """Module frame: X across (5V side at 0), Y along (USB-C at the +Y end), Z = 0 is the top of the module's PCB."""
    positions = []
    for index in range(9):                                  # 5V, GND, 3V3, GP29 ... GP14
        positions.append((PAD_INSET, FIRST_PAD_Y - PAD_PITCH * index))
    last_row_y = FIRST_PAD_Y - PAD_PITCH * 8
    for index in range(1, 6):                               # GP13 ... GP9
        positions.append((PAD_INSET + PAD_PITCH * index, last_row_y))
    for index in range(9):                                  # GP8 ... GP0
        positions.append((WIDTH - PAD_INSET, last_row_y + PAD_PITCH * index))
    return positions


def to_footprint_frame(shape):
    """Module frame -> the frame the footprint's model entry expects (see the top of this file)."""
    return shape.rotate((0, 0, 0), (1, 0, 0), -90).translate((-WIDTH / 2, PCB_THICKNESS + HEADER_HEIGHT, LENGTH / 2))


def build():
    pads = pad_positions()
    last_row_y = FIRST_PAD_Y - PAD_PITCH * 8

    board = box(0, WIDTH, 0, LENGTH, -PCB_THICKNESS, 0).edges("|Z").fillet(0.5)
    board = board.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(pads).hole(1.0)

    rings = cq.Workplane("XY")
    for x, y in pads:
        ring = cq.Workplane("XY").circle(0.85).circle(0.5).extrude(PCB_THICKNESS + 0.04).translate((x, y, -PCB_THICKNESS - 0.02))
        rings = rings.union(ring)

    # USB-C receptacle: shell with the opening at the +Y end
    shell = box(4.51, 13.45, 16.61, 24.57, 0.0, 2.86).edges("|Y").fillet(1.1)
    cavity = box(5.0, 12.96, 18.6, 24.6, 0.45, 2.41).edges("|Y").fillet(0.75)
    tongue = box(5.63, 12.33, 18.6, 23.9, 1.08, 1.78)
    usb = shell.cut(cavity)

    button_bodies = box(3.0, 6.0, 5.22, 9.87, 0.0, 1.6).union(box(12.0, 15.0, 5.22, 9.87, 0.0, 1.6))
    button_caps = cq.Workplane("XY").pushPoints([(4.5, 7.545), (13.5, 7.545)]).circle(0.95).extrude(2.5)

    led = box(8.25, 9.75, 7.14, 8.94, 0.0, 1.0)
    chips = (
        box(8.2, 9.8, 11.2, 14.2, 0.0, 1.15)                                   # regulator
        .union(box(5.53, 12.58, 7.02, 14.07, -PCB_THICKNESS - 0.85, -PCB_THICKNESS))   # RP2350A (underside)
        .union(box(8.54, 11.04, 3.51, 5.51, -PCB_THICKNESS - 0.8, -PCB_THICKNESS))     # flash (underside)
        .union(box(6.15, 8.25, 15.22, 16.83, -PCB_THICKNESS - 1.0, -PCB_THICKNESS))    # crystal (underside)
    )

    # male pin headers under the module: two strips of 9 and one of 5 between them
    half = PAD_PITCH / 2
    under = -PCB_THICKNESS - HEADER_HEIGHT
    headers = (
        box(PAD_INSET - half, PAD_INSET + half, last_row_y - half, FIRST_PAD_Y + half, under, -PCB_THICKNESS)
        .union(box(WIDTH - PAD_INSET - half, WIDTH - PAD_INSET + half, last_row_y - half, FIRST_PAD_Y + half, under, -PCB_THICKNESS))
        .union(box(PAD_INSET + half, WIDTH - PAD_INSET - half, last_row_y - half, last_row_y + half, under, -PCB_THICKNESS))
    )
    pins = cq.Workplane("XY")
    for x, y in pads:
        pin = box(x - PIN_SIZE / 2, x + PIN_SIZE / 2, y - PIN_SIZE / 2, y + PIN_SIZE / 2, under - PIN_BELOW_HEADER, 0.6)
        pins = pins.union(pin)

    assembly = cq.Assembly(name="RP2350-Zero")
    for name, shape, colour in (
        ("pcb", board, BLUE), ("pads", rings, GOLD), ("usb_c_shell", usb, METAL), ("usb_c_tongue", tongue, DARK),
        ("button_bodies", button_bodies, METAL), ("button_caps", button_caps, BUTTON), ("rgb_led", led, WHITE),
        ("chips", chips, DARK), ("pin_header_bodies", headers, DARK), ("pins", pins, GOLD),
    ):
        assembly.add(to_footprint_frame(shape), name=name, color=colour)
    return assembly


if __name__ == "__main__":
    output = Path(__file__).resolve().parent.parent / "KiCad" / "3RD_PARTY_LIBRARY.3dshapes" / "RP2040-ZERO.step.gz"
    with tempfile.TemporaryDirectory() as folder:
        plain = Path(folder) / "RP2350-Zero.step"
        build().save(str(plain))
        with gzip.GzipFile(filename="RP2040-ZERO.step", mode="wb", fileobj=open(output, "wb"), mtime=0) as packed:
            packed.write(plain.read_bytes())
        size = plain.stat().st_size
    print("wrote %s (%d kB, %d kB unpacked)" % (output, output.stat().st_size // 1024, size // 1024))
