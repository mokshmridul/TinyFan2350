# Tools

Scripts that regenerate the outputs after a change to the KiCad board. Nothing here is needed to build or use the board.

|Script|Run with|Writes|
|---|---|---|
|`make_production_files.py`|KiCad's Python|Gerber zip, JLCPCB BOM + CPL and schematic PDF in [Production](../Production); the four board pictures in [Images](../Images)|
|`dump_layout.py`|KiCad's Python|`layout.json`, the part positions used by the drawings|
|`make_illustrations.py`|Python with matplotlib|pinout, jumper, wiring, flashing and menuconfig pictures in [Images](../Images)|
|`dump_copper.py`|KiCad's Python|`copper.json` in [Simulation](../Simulation), the copper that `power_paths.py` there works on|
|`check_mount_fit.py`|Python with CadQuery|nothing: prints the clearances between the board's 3D model and the [DIN rail mount](../Mount)|
|`make_mount_pictures.py`|Python with CadQuery|the three pictures of the DIN rail mount in [Images](../Images)|
|`board_for_pictures.py`|-|nothing on its own: gives the two picture scripts a copy of the board with a black solder mask|

After a board change (Windows, KiCad 10):
```
"C:\Program Files\KiCad\10.0\bin\python.exe" Tools\make_production_files.py
"C:\Program Files\KiCad\10.0\bin\python.exe" Tools\dump_layout.py
"C:\Program Files\KiCad\10.0\bin\python.exe" Tools\dump_copper.py
python Tools\make_illustrations.py
python Simulation\power_paths.py
```

After a change to the board outline, its holes or the mount:
```
python Mount\TinyFan2350_DIN_Mount.py
"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb export step --subst-models --user-origin 317.3x292.5mm -o board.step "KiCad\Tiny Fan RP2350.kicad_pcb"
python Tools\check_mount_fit.py board.step
python Tools\make_mount_pictures.py --clip din_clip_heat_insert.stl
```

- `make_production_files.py` stops with an error if an SMD part sits on the bottom side or has a value its parts
  table does not know. That table is at the top of the script: the schematic names values, the table names the
  part that is ordered for each value, its LCSC number and whether it is a Basic part.
- Parts marked *do not populate* in KiCad are left out of the BOM and the placement file.
- The Gerber zip is plotted with the layers and options of the designer's own plot of the board, so both hold
  the same shapes.
- The board file sets no colours, so KiCad would draw it green. All pictures are made from temporary copies of
  the board that have a stackup with a black solder mask and white print added; for the picture of the top side
  without the RP2350-Zero the copy also has the module's 3D model taken out. The copies are written next to
  the board and deleted again. The delivered board file is never written to.
- `make_mount_pictures.py` needs the DIN rail clip, which is not part of this repository: download
  `din_clip_heat_insert.stl` from [Printables 537942](https://www.printables.com/model/537942-din-rail-clip-heat-insert-version/files).
  Without `--clip` a plain block stands in for it.
- `tinyfan_art.py` is the drawing library; the lettering is [osifont](https://github.com/hikikomori82/osifont) (LGPL v3 with font exception).
