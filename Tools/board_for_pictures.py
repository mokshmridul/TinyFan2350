"""The board as the pictures show it: black solder mask, white print.

The delivered board file sets no stackup, so KiCad draws it in its default green. The pictures are made from a
temporary copy that has a stackup with a black solder mask added. The board file itself is never written to.

The copy sits next to the board, because the board finds some of its 3D models relative to its own folder.
KiCad writes project files next to a board it opens; remove_copy() deletes those together with the copy.

No dependencies: make_production_files.py (KiCad's Python) and make_mount_pictures.py (CadQuery's Python) both
use this module.
"""
from pathlib import Path

# The stackup KiCad itself writes for a two-layer board with a black solder mask and white print.
# Only the colours matter here; they are what the 3D viewer and the 3D export take from the board.
STACKUP = """\t\t(stackup
\t\t\t(layer "F.SilkS"
\t\t\t\t(type "Top Silk Screen")
\t\t\t\t(color "White")
\t\t\t)
\t\t\t(layer "F.Paste"
\t\t\t\t(type "Top Solder Paste")
\t\t\t)
\t\t\t(layer "F.Mask"
\t\t\t\t(type "Top Solder Mask")
\t\t\t\t(color "Black")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "F.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "dielectric 1"
\t\t\t\t(type "core")
\t\t\t\t(thickness 1.51)
\t\t\t\t(material "FR4")
\t\t\t\t(epsilon_r 4.5)
\t\t\t\t(loss_tangent 0.02)
\t\t\t)
\t\t\t(layer "B.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "B.Mask"
\t\t\t\t(type "Bottom Solder Mask")
\t\t\t\t(color "Black")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "B.Paste"
\t\t\t\t(type "Bottom Solder Paste")
\t\t\t)
\t\t\t(layer "B.SilkS"
\t\t\t\t(type "Bottom Silk Screen")
\t\t\t\t(color "White")
\t\t\t)
\t\t\t(copper_finish "HAL lead-free")
\t\t\t(dielectric_constraints no)
\t\t)
"""


def with_black_stackup(board_text):
    """The board file's text with the stackup added. A board that brings its own stackup is left as it is."""
    if "(stackup" in board_text:
        return board_text
    newline = "\r\n" if "\r\n" in board_text else "\n"
    marker = newline + "\t(setup" + newline
    position = board_text.find(marker)
    if position == -1:
        raise SystemExit("No (setup section found in the board file")
    position += len(marker)
    return board_text[:position] + STACKUP.replace("\n", newline) + board_text[position:]


def without_3d_model(board_text, model_name):
    """The board file's text with the one 3D model whose path contains model_name taken out."""
    start = board_text.find('(model "')
    while start != -1:
        depth = 0
        for end in range(start, len(board_text)):
            if board_text[end] == "(":
                depth += 1
            elif board_text[end] == ")":
                depth -= 1
                if depth == 0:
                    break
        path = board_text[start + 8:board_text.index('"', start + 8)]
        if model_name in path:
            return board_text[:start] + board_text[end + 1:]
        start = board_text.find('(model "', end)
    raise SystemExit("No 3D model named %s on the board" % model_name)


def picture_copy(board, name="_pictures.kicad_pcb", without_model=None):
    """Write the copy for the pictures next to `board` and return its path.

    without_model: leave out the 3D model whose path contains this text (the RP2350-Zero, for the picture of
    the bare sockets).
    """
    board = Path(board)
    with open(board, encoding="utf-8", newline="") as handle:
        text = handle.read()
    text = with_black_stackup(text)
    if without_model:
        text = without_3d_model(text, without_model)
    copy = board.with_name(name)
    with open(copy, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    return copy


def remove_copy(copy):
    """Delete a copy made by picture_copy() and the project files KiCad wrote next to it."""
    copy = Path(copy)
    for leftover in (copy, copy.with_suffix(".kicad_pro"), copy.with_suffix(".kicad_prl")):
        if leftover.exists():
            leftover.unlink()
