# Mount it

<p align="center">
  <img src="../Images/TinyFan2350_DIN_Mount_Assembly.png" width="70%" alt="TinyFan2350 v1.4 on the DIN rail mount">
</p>

## DIN rail mount

A 3D-printed tray that holds the TinyFan2350 **v1.4** on a 35 mm **DIN rail**. It uses one
[DIN Rail Clip (Heat Insert Version)](https://www.printables.com/model/537942-din-rail-clip-heat-insert-version) by Maxstupo.
The tray takes 82 mm of rail length. On a horizontal rail the USB-C socket and both power terminals point up.

![Parts and assembly](../Images/TinyFan2350_DIN_Mount_BOM.png)

### Parts

|Qty|Part|Notes|
|---|---|---|
|1|[TinyFan2350_DIN_Mount.stl](./TinyFan2350_DIN_Mount.stl)|printed|
|1|DIN Rail Clip (Heat Insert Version)|print it from [Printables 537942](https://www.printables.com/model/537942-din-rail-clip-heat-insert-version/files) (CC BY-NC-SA, not included here)|
|6|M3 heat-set insert, M3 x D4.6 x L4.0|4 in the mount, 2 in the clip|
|2|M3x6 screw, socket or button head|mount -> clip (M3x8 also fits)|
|4|M3x6 screw|PCB -> mount (M3x8 also fits)|
|4|M3 non-conductive washer, nylon or rubber|under the heads of the four PCB screws. **Mandatory**|

**Non-conductive spacers are mandatory on this board.** Put a non-conductive washer, such as nylon or rubber,
under the head of each of the four PCB screws, never a metal one and never none. Live copper lies under the
screw heads, with only solder mask in between: the 5V plane at all four holes and the VIN track at the hole
next to FAN5. Under the board it is the same with 5V and ground. There the printed standoffs are the spacer,
which is why the inserts of the mount sit in a pocket, below the board. See
[Mounting](../Production#mounting).

### Print
- ABS / ASA (or PETG if the electronics bay stays cool), 0.2 mm layers, 4 walls, 5 top/bottom layers, 40 % infill.
- **Flat side down**, as exported. No supports. The only bridge is the 0.4 mm deep relief on the underside, under
  the latch of the clip.

### Assemble

1. Press the two inserts into the **flat face** of the clip with a soldering iron (about 220-250 C), flush with
   the surface. Press the four inserts into the standoffs of the mount until they are flush with the **floor of
   the pocket** in each standoff, 0.4 mm below its rim. No insert may stand above the rim: the board has to rest
   on plastic only.
2. Put the clip against the underside of the mount. The **fixed hook** goes to the side marked `< USB`,
   the **spring latch** to the side marked `LATCH >`. Screw it on from the top with 2 x M3x6.
3. Fit the PCB with 4 x M3x6 and a non-conductive washer (nylon or rubber) under each head, USB-C to the side
   marked `< USB`. No screw goes in without its washer.
4. Hook the fixed end over the upper edge of the rail and press the lower side on until the latch snaps in.
   To remove the board, push the latch back with a flat screwdriver.

### Details
- 82 x 77 mm, 10 mm high: 3 mm plate + 7 mm standoffs. The PCB underside sits 14.6 mm in front of the rail.
- Each standoff has a pocket of 5.6 mm diameter and 0.4 mm depth around its insert hole. The board rests on the
  1.45 mm wide rim around it, the insert stays 0.4 mm below the board. An M3x6 with a 0.8 mm washer still
  reaches 3.2 mm into the insert. With a washer thicker than 1.5 mm, as rubber ones often are, use M3x8.
- The tray is 1 mm larger than the PCB all round. The board's holes are only 3.5 mm from its edges, and that
  millimetre gives the inserts a wall of 2.15 mm instead of 1.4 mm.
- The board has no parts underneath. Its longest leads, the pins of the screw terminals, reach 3.5 mm below the
  PCB; checked against the board's 3D model, the smallest gap to the mount is 2.9 mm.
- To change anything (standoff height, insert size, edge margin, clip position, label), edit the values at the top
  of [TinyFan2350_DIN_Mount.py](./TinyFan2350_DIN_Mount.py) and run it with
  [CadQuery](https://github.com/CadQuery/cadquery) 2.x. It rewrites the [STEP](./TinyFan2350_DIN_Mount.step) and
  the STL. [check_mount_fit.py](../Tools/check_mount_fit.py) repeats the check against the board.
- The mount has **not been printed or test-fitted yet**.
- This mount fits both layouts of v1.4. A mount printed from release v1.4 has no pockets: press its inserts
  0.5 mm below the top of the standoffs. The mount and the fan bridge for the 100 x 65 mm board of v1.3 are in
  [release v1.31](https://github.com/mokshmridul/TinyFan2350/tree/v1.31/Mount); v1.4 has no fan bridge.

![Mount](../Images/TinyFan2350_DIN_Mount.png)
