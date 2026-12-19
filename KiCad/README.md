# KiCad project

TinyFan2350 **v1.4** in its final layout (release v1.41), designed by Biskut in KiCad 10. Open
`Tiny Fan RP2350.kicad_pro`.

The design files are here exactly as they were delivered: nothing in the schematic, the board, the project file
or the project's library was changed, and nothing was added. The first layout of this board is in
[release v1.4](https://github.com/mokshmridul/TinyFan2350/tree/v1.4/KiCad).

Good to know when you open it:

- Every symbol and footprint is stored in the schematic and the board, so the project opens, checks and plots
  without any other library. KiCad still warns about libraries it cannot find: the two library tables name four
  libraries under `${KICAD_3RD_PARTY}` and a `Custom Footprints` folder that are not here, and many parts come
  from the SparkFun, AKL and fab libraries of KiCad's plugin manager. You only need those to update a part from
  its library.
- `3RD_PARTY_LIBRARY.3dshapes/RP2040-ZERO.step.gz` is the 3D model of the module, as delivered. It shows an
  RP2040-Zero, which has the outline and the pins of the RP2350-Zero. Release v1.4 had a simplified stand-in under
  this name, because the model was missing from the first delivery.
- The 3D model of U2 points into the fab library of a KiCad 9 installation (`${KICAD9_3RD_PARTY}`). Without it U2
  is missing in the 3D viewer. For the pictures, [make_production_files.py](../Tools/make_production_files.py)
  lets the same package from KiCad's own library stand in.
- ERC and DRC report no errors. All their warnings are about the libraries named above.
- The board has no stackup and no solder mask colour set, so KiCad's 3D viewer shows it green. The pictures in
  this repository show the black board it is meant to be: they are rendered from a temporary copy with a black
  solder mask, made by [board_for_pictures.py](../Tools/board_for_pictures.py). The board file stays as it is.
- The delivery also held the designer's own Gerber plot. It is not repeated here: the
  [Gerber zip](../Production/GERBER-TinyFan2350.zip) is plotted again from this board and holds the same shapes
  and holes.

What the design review found is in [Known issues in v1.4](../Production#known-issues-in-v14).
The v1.3 project is in [release v1.31](https://github.com/mokshmridul/TinyFan2350/tree/v1.31/KiCad).
