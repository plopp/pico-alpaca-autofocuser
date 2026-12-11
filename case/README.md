# Focuser case

One printed unit for the NEMA 17 motor and the carrier PCB (v1.0): a compact servo-style housing.
The motor sits on top of the board and drives the focuser directly. About 90 x 61 x 93 mm (plus
16 mm of shaft in front).

Build (once: `.venv/bin/pip install build123d==0.13.0 matplotlib pytest`):
`.venv/bin/python -m case.build_v3` writes STLs in print orientation, a STEP assembly and previews
to `case/out-v3/`. Dimensions are in `case/v3_params.py` (built on the board-frame base in
`case/params.py`), the parts in `case/v3_parts.py`, and `.venv/bin/python -m pytest tests/case -q`
checks the fit. Renders: `case/render/build.sh`.


**Focuser interface (front face):** two M4, 18 mm apart, 33.5 mm below the motor shaft,
27.9 mm above the bottom face.

| Hardware | |
|---|---|
| 2 x M4x6x6 heat-set inserts | front face, focuser bracket |
| 8 x M3 heat-set inserts (5 mm long) | 4 in the lid's end faces, 4 for the front plate |
| 4 x M3x10 black insex cylinder head (DIN 912) | lid: 2 through the front plate, 2 through the rear cap |
| 4 x M3x10 black insex cylinder head (DIN 912) | front plate to body |
| 4 x M3x8 black insex cylinder head (DIN 912) | motor |

The heads sit flush in counterbores. The motor screws reach about 3 mm into the motor.

**The lid is screwed in along x, from the front and the back.** The first print had four
vertical lid screws in the body. Their tips most likely met the bottom of the insert holes (0.45 mm of room,
which the plastic displaced by the insert had filled), and tightening them jacked the inserts
upwards and split the body's layers just below them. Now the top of the rear wall is a cap as
thick as the front plate, the 10 mm lid sits between cap and plate, and two screws through each
end hold it, so every screw in the body and lid pulls along the printed layers.

**Every insert hole is 2.5 mm deeper than its insert** (M3: 7.5, M4: 8.5, M5: 10.5 mm), so the plastic
an insert pushes ahead of it has somewhere to go, and every screw, the accessory plates' and the
focuser bracket's included, ends inside its insert with at least 2 mm to spare (checked in the
tests). The front plate, lid and side walls are thinner than that, so those holes run through
to the inside. The bottom M5 holes are the exception: they stop 1 mm under the floor's top, so a
too-long screw bottoms out in the floor instead of touching the board's pins 0.4 mm above it
(the floor is 9.3 mm thick for this). Press the inserts flush, not deeper.

**Tongue and groove:** a 2 x 1.8 mm rib under each long edge of the lid drops into a 2.5 x 2 mm
groove in the top of the side wall. It locates the lid, so it closes with a positive feel and no
see-through gap along the seam. 0.25 mm play a side (FDM walls print 0.1-0.2 mm fat), 0.2 mm
under the tongue so the lid sits on the walls, and the tongue's tip is chamfered. If your printer
runs tight and the lid won't drop in, sand the tongue or raise `GROOVE_W` in `v3_params.py`.

**Ribs between the screws:** the wall screws fill the walls' width, so a groove can't run all round
the end seams. Between the screw columns each end seam has a trapezoid rib (1.4 wide at the tip,
1.4 high, 45 degree flanks) in a groove with 0.2 mm play: the front plate has two, one into the
front face of the lid and one into the floor; the lid's rear end has one into the rear cap. They
locate the parts in height and keep the seam closed along most of its length. The front plate
also has a vertical rib on each long side, between the two plate screws: a 1.2 x 1.3 mm rectangle
with a chamfered tip in a 1.6 x 1.5 mm groove in the wall's front face, 1 mm clear of the shadow gap
outside and of the board slot inside (the wall is too crowded for a bigger one). Every rib ends
INSERT_WALL clear of the inserts (`END_RIB_*`, `END_GROOVE_*`, `SIDE_*` in `v3_params.py`). The
end ribs stop the lid dropping straight in: see the assembly.

**Printing** (PETG or ASA, no supports intended; not yet test-printed): body floor down,
front plate front face down, lid top down. Nothing overhangs past 45 degrees: the groove prints
open-topped, the tongue prints last on the lid, the rear cap's underside is a 45 degree slope, and
the ribs and grooves have 45 degree flanks, and the 1 mm skins over the bottom M5 holes are 6.5 mm bridges.

**Assembly:** press in the inserts; slide the board into its slots from the front; lower the lid on
the walls about 2 mm too far forward, slide it back so its rear rib enters the cap's groove, and
screw it to the cap (snug, not tight: the screws only clamp it). Screw the motor to the front plate
with its cable connector facing **down**; plug the motor cable into J2 (it can't be reached once
the motor is in); slide plate and motor in from the front, laying the slack beside J2, so the
plate's ribs enter the lid and the floor; screw on the plate and the lid's front screws. The
driver's current pot is under the motor, so set it before fitting the motor.

### Accessory interface

Top, bottom, left and right each have two M5 inserts (M5x8x7, hole 6.5), 40 mm apart on the
centre line, so any plate fits any face. 8 inserts in all; screws are black DIN 912 M5, heads flush.

| Plate (`out-v3/mount_*.stl`) | | M5 screws (x2) |
|---|---|---|
| `shoe_foot` | male 60 degree finder foot, 30 wide x 11 high, 70 long | M5x12 |
| `finder_shoe` | female shoe, 11 deep, with side thumbscrew (one more M5x8x7 insert, M5x16 thumbscrew) | M5x8 |
| `vixen` | Vixen-style, 44 mm wide, 12 high, 60 degree included | M5x12 |
| `arca` | Arca style, 38 mm, 45 degree flanks | M5x10 |
| `quarter_inch` | captive 1/4"-20 hex nut (7/16" across flats), pushed in from the case side | M5x10 |

Print them case side down. **The Vixen and Arca cross-sections are not checked against a
standard drawing**, and the finder widths vary between makers: measure the saddle or shoe,
adjust `case/v3_mounts.py`, and print a short test piece first.

### Focuser L-bracket (`out-v3/bracket.stl`)

After the ZWO EAF mini style drawing: 92 long, 31 wide, 32 drop, 4 mm leg, 5 mm arm with the
drawing's slot pattern. Two black M4x10 (DIN 912) bolt it to the case's front face.

- The drawing does not locate the leg's M4 holes, so they are vertical slots. The motor shaft
  then sits **6.5 to 22 mm** beyond the arm's focuser-side face. Measure your focuser.
- Width, slot lengths and the root block are scaled off the drawing; the pocket depth is guessed.
- Print it on its side (as exported) in PETG or ASA with plenty of walls. It is drawn for metal,
  so a printed one may flex; check for backlash.

**Seams:** every joint between body, lid and front plate sits at the back of a 1.2 x 0.9 mm
shadow gap that is cut entirely into the body and lid (the rings in front of the rear cap and
behind the plate); the rear cap, the front plate and the lid's long edges have no gap on the
seam, so a small mismatch between printed parts doesn't show. A matching gap near the bottom
keeps the sides symmetric.

**Inserts:** every heat-set insert keeps at least 2 mm of plastic to any edge: outer faces,
grooves, fins, vents, board slots, inner walls and neighbouring insert holes, so pressing it in
doesn't deform them (checked in the tests).

**Ventilation:** only one grille, nine upright 2 x 10 mm slots just below the rear cap (the
USB end). The grooves on the lid and sides are decoration and closed. The driver sits at the front
end, far from the grille, so check its temperature at your motor current.