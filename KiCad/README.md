# KiCad project

TinyFan2350 **v1.4**, designed by Biskut in KiCad 10. Open `Tiny Fan RP2350.kicad_pro`.

The design files are here exactly as they were delivered: nothing in the schematic, the board, the project file
or the project's library was changed. One file was added:

- `3RD_PARTY_LIBRARY.3dshapes/RP2040-ZERO.step.gz`. The module's footprint asks for a 3D model under this name,
  but the model was not part of the delivery. This one is a simplified stand-in, written by
  [make_rp2350_zero_model.py](../Tools/make_rp2350_zero_model.py).

Good to know when you open it:

- Every symbol and footprint is stored in the schematic and the board, so the project opens, checks and plots
  without any other library. KiCad still warns about libraries it cannot find: the two library tables name four
  libraries under `${KICAD_3RD_PARTY}` and a `Custom Footprints` folder that are not here, and many parts come
  from the SparkFun, AKL and fab libraries of KiCad's plugin manager. You only need those to update a part from
  its library.
- The 3D model of U2 points into the fab library of a KiCad 9 installation (`${KICAD9_3RD_PARTY}`). Without it U2
  is missing in the 3D viewer. For the pictures, [make_production_files.py](../Tools/make_production_files.py)
  lets the same package from KiCad's own library stand in.
- ERC reports two errors: GP11 and GP14 of U1 are unused and carry no no-connect flag. DRC reports no errors.
- The board has no stackup and no solder mask colour set, so KiCad's 3D viewer shows it green. The pictures in
  this repository show the black board it is meant to be: they are rendered from a temporary copy with a black
  solder mask, made by [board_for_pictures.py](../Tools/board_for_pictures.py). The board file stays as it is.

What the design review found is in [Known issues in v1.4](../Production#known-issues-in-v14).
The v1.3 project is in [release v1.31](https://github.com/mokshmridul/TinyFan2350/tree/v1.31/KiCad).
