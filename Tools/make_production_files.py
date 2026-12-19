"""
Regenerate the TinyFan2350 production files and board pictures from the KiCad project.

Run with KiCad's bundled Python (it provides the pcbnew module), from anywhere:

    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" Tools\\make_production_files.py

Outputs:
    Production/GERBER-TinyFan2350.zip          Gerbers + Excellon drill files
    Production/JLC-Economic-BOM-top.csv        JLCPCB BOM, the SMD parts (all on the top side)
    Production/JLC-Economic-CPL-top.csv        JLCPCB CPL (pick & place) for the same parts
    Production/TinyFan2350_Schematic.pdf       schematic
    Images/TinyFan2350_top.png, _bottom.png, _iso.png   3D pictures of the board
    Images/TinyFan2350_top_no_module.png       top view with the RP2350-Zero unplugged (sockets only)

The pictures show the board with a black solder mask. The board file sets no colours, so they are rendered
from temporary copies that have a black stackup added (board_for_pictures.py). The board file is only read.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import OrderedDict

import pcbnew

import board_for_pictures

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
BOARD = os.path.join(PROJECT, "KiCad", "Tiny Fan RP2350.kicad_pcb")
SCHEMATIC = os.path.join(PROJECT, "KiCad", "Tiny Fan RP2350.kicad_sch")
OUT = os.path.join(PROJECT, "Production")
IMAGES = os.path.join(PROJECT, "Images")
# kicad-cli sits next to KiCad's python
KICAD_CLI = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe" if os.name == "nt" else "kicad-cli")

# The schematic names no part for most values. This table does: value -> (what is ordered, LCSC part, JLC library type).
# Basic parts were checked against a public copy of the JLCPCB parts library; the others are from the
# JLCPCB / LCSC part pages and still have to be confirmed there (see Production/README.md).
PARTS = {
    "AO3400A": ("AO3400A", "C20917", "Basic"),
    "BAV99": ("BAV99", "C2500", "Basic"),
    "4.7k": ("4.7k 1%", "C23162", "Basic"),
    "150R": ("150R 1%", "C22808", "Basic"),
    "330R": ("330R 1%", "C23138", "Basic"),
    "0.1uF": ("100nF 50V X7R", "C14663", "Basic"),
    # 500 ohm is not a standard value: the nearest one that JLCPCB keeps as a Basic part is 510 ohm
    "500R": ("510R 1% (500R in the schematic)", "C23193", "Basic"),
    "2.37k": ("2.37k 1%", "C25964", "Extended"),
    "Green": ("XL-1608UGC-04 green", "C965804", "Extended"),
    "74AHCT125PW": ("74AHCT125PW", "C148198", "Extended"),
    "74HC14PW": ("74HC14PW", "C5606", "Extended"),
    "WS2811": ("WS2811 SOP-8", "C114581", "Extended"),
    # the schematic gives no rating: Production/README.md explains the 5 A that is fitted here
    "Fuse": ("5A 32V fast 1206 fuse (SF-1206F500-2)", "C48332", "Extended"),
}
# The SOIC-8 model of U2 comes from a plugin library that is only on the designer's PC. For the pictures the
# same package from KiCad's own library stands in; the variable is only set for these renders.
MISSING_MODEL_VARIABLE = "KICAD9_3RD_PARTY"
MISSING_MODEL_PATH = ("3dmodels", "org_fabcloud_gitlab_electronics_kicad", "fab.3dshapes", "SOIC-8_3.9x4.9mm_P1.27mm.step")
MODULE_MODEL = "RP2040-ZERO"


def is_assembled_smd(fp):
    attrs = fp.GetAttributes()
    if not attrs & pcbnew.FP_SMD:
        return False
    if attrs & pcbnew.FP_EXCLUDE_FROM_POS_FILES or attrs & pcbnew.FP_EXCLUDE_FROM_BOM:
        return False
    if hasattr(fp, "IsDNP") and fp.IsDNP():
        return False
    return True


def reference_order(fp):
    reference = fp.GetReference()
    return (reference.rstrip("0123456789"), int("".join(c for c in reference if c.isdigit()) or 0))


def main():
    os.makedirs(OUT, exist_ok=True)
    board = pcbnew.LoadBoard(BOARD)
    parts = []
    for fp in board.GetFootprints():
        if not is_assembled_smd(fp):
            continue
        if fp.IsFlipped():
            raise SystemExit(f"{fp.GetReference()} is an SMD part on the BOTTOM side - this board expects SMD on the top only")
        parts.append(fp)
    parts.sort(key=reference_order)

    # BOM grouped by value + footprint
    groups = OrderedDict()
    missing = set()
    for fp in parts:
        key = (fp.GetValue(), fp.GetFPID().GetLibItemName().wx_str())
        groups.setdefault(key, []).append(fp.GetReference())
        if fp.GetValue() not in PARTS:
            missing.add(fp.GetValue())
    if missing:
        raise SystemExit("No part chosen for: " + ", ".join(sorted(missing)))
    with open(os.path.join(OUT, "JLC-Economic-BOM-top.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "JLC Library"])
        for (value, footprint), refs in groups.items():
            comment, lcsc, lib = PARTS[value]
            w.writerow([comment, ",".join(refs), footprint, lcsc, len(refs), lib])

    # CPL, coordinates in the Gerber coordinate system (Y up); a top-side part keeps KiCad's angle
    with open(os.path.join(OUT, "JLC-Economic-CPL-top.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for fp in parts:
            pos = fp.GetPosition()
            w.writerow([fp.GetReference(), f"{pcbnew.ToMM(pos.x):.3f}mm", f"{-pcbnew.ToMM(pos.y):.3f}mm",
                        "Top", f"{fp.GetOrientationDegrees() % 360.0:.0f}"])

    # Gerbers + drill
    tmp = tempfile.mkdtemp()
    try:
        # the layers and options of the designer's own plot, so that these files hold the same shapes
        subprocess.run([KICAD_CLI, "pcb", "export", "gerbers", "--output", tmp + os.sep, "--layers",
                        "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
                        BOARD], check=True, capture_output=True)
        subprocess.run([KICAD_CLI, "pcb", "export", "drill", "--output", tmp + os.sep, "--format", "excellon",
                        "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", BOARD],
                       check=True, capture_output=True)
        with zipfile.ZipFile(os.path.join(OUT, "GERBER-TinyFan2350.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for name in sorted(os.listdir(tmp)):
                # KiCad names the files after the project ("Tiny Fan RP2350-..."): no spaces in the zip
                z.write(os.path.join(tmp, name), name.replace("Tiny Fan RP2350", "TinyFan2350"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # Schematic PDF
    subprocess.run([KICAD_CLI, "sch", "export", "pdf", "-o", os.path.join(OUT, "TinyFan2350_Schematic.pdf"), SCHEMATIC],
                   check=True, capture_output=True)

    # Board pictures, from two temporary copies of the board with a black solder mask: one as it is, one with
    # the RP2350-Zero unplugged (the module's 3D model taken out, the sockets stay). The copies sit next to the
    # board so that its ${KIPRJMOD} models are still found.
    models = tempfile.mkdtemp()
    black = bare = None
    try:
        stand_in = os.path.join(models, *MISSING_MODEL_PATH)
        os.makedirs(os.path.dirname(stand_in), exist_ok=True)
        kicad_models = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad", "3dmodels")
        shutil.copyfile(os.path.join(kicad_models, "Package_SO.3dshapes", MISSING_MODEL_PATH[-1]), stand_in)
        black = board_for_pictures.picture_copy(BOARD)
        bare = board_for_pictures.picture_copy(BOARD, "_pictures_no_module.kicad_pcb", without_model=MODULE_MODEL)
        common = ["-w", "1500", "-h", "1420", "--quality", "basic", "--background", "opaque",
                  "--use-board-stackup-colors", "-D", f"{MISSING_MODEL_VARIABLE}={models}"]
        views = [
            ("TinyFan2350_top.png", ["--side", "top", "--zoom", "0.95"], black),
            ("TinyFan2350_bottom.png", ["--side", "bottom", "--zoom", "0.95"], black),
            ("TinyFan2350_iso.png", ["--side", "top", "--perspective", "--rotate", "-45,0,25"], black),
            ("TinyFan2350_top_no_module.png", ["--side", "top", "--zoom", "0.95"], bare),
        ]
        for name, view, source in views:
            subprocess.run([KICAD_CLI, "pcb", "render", *view, *common, "-o", os.path.join(IMAGES, name), str(source)],
                           check=True, capture_output=True)
    finally:
        shutil.rmtree(models, ignore_errors=True)
        for copy in (black, bare):
            if copy is not None:
                board_for_pictures.remove_copy(copy)

    extended = sorted({PARTS[v][1] for (v, _), _r in groups.items() if PARTS[v][2] == "Extended"})
    print(f"{len(parts)} top SMD parts in {len(groups)} BOM lines; extended parts: {len(extended)} ({', '.join(extended)})")


if __name__ == "__main__":
    main()
