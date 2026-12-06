# Focuser case

One printed unit for the NEMA 17 motor and the carrier PCB (v1.0). It screws to the
OpenAstroExplorer Arca plate on the Askar FMA180 Pro with the plate's 1/4"-20 camera screw.
The motor's GT2 pulley drives the lens's synchronizer ring with a 280 mm closed belt. Cables
(USB, 12 V, temperature) leave at the rear.

Outside about 141 × 60 × 69 mm. It fits NEMA 17
motors from 34 to 48 mm long.

The files are generated. Run `.venv/bin/python -m case.build` (once:
`.venv/bin/pip install build123d==0.13.0 matplotlib pytest`). It writes the STLs, `case.step`
(the assembly) and two previews, `preview-iso.png` and `preview-rear.png`, to `case/out/`.

## Parts

| Printed (`case/out/`) | |
|---|---|
| `body.stl` | Floor, side walls with the board slots, rear wall; a 1/4"-20 insert hole in the underside and M5 insert holes beside it. Four large pockets in the underside (two full-length side lanes, two between the inserts), each about 13 mm across. The bottom long edges are rounded like the front plate's. Two cross bars under the lid tie the side walls together over the board (at x = 25 and 58 mm, clear of the driver's pot); their undersides rise at 45° from the walls, so they print without support. |
| `front_plate.stl` | Carries the motor, through four vertical slots (20 mm of belt travel); five vent slots above the motor. |
| `lid.stl` | Closed over the driver (no openings); two fins hang from the lid, their tips sitting in notches in the floor that stop the board when it is pushed towards the motor. |
| `shoe.stl` | Vixen-style finder shoe (30 mm outside, about 20.8 mm where it meets the case, 8 mm high, 60° dovetail sides). The screws go in from the wide outside face. The finder base presses its sloped sides. Two M5 holes with a straight counterbore for the hex head. |

| Hardware | |
|---|---|
| 1 × 1/4"-20×12.7×8 heat-set insert (12.7 long, 8 OD; hole Ø7.5 × 12.7 deep) | underside of the body, for the camera screw |
| 8 × M3 heat-set inserts (Ø4.0 hole, ≤ 5 mm long) | 4 for the lid, 4 for the front plate |
| 4 × M3×6 | lid |
| 4 × M3×8 | front plate to body |
| 4 × M3×8 | motor to front plate |
| 2 × M5×10×7 heat-set inserts (10 long, 7 OD; hole Ø6.5 × 10 deep) | underside of the case, for the shoe |
| 2 × M5×12 hex-head machine screws (head in a 4 mm counterbore; shank through the shoe, 8 mm into the 10 mm insert) | shoe |

## Printing

PETG or ASA (cold nights, sun during the day), 0.2 mm layers, 4 walls, 30 % infill. No
supports needed. The STLs are already in print orientation:
- **Body**, floor down. No pause: the inserts are pressed in once it is printed. The four
  underside pockets are about 13 mm across, so their ceilings bridge without support; if your
  printer can't bridge that far, one support block per pocket is enough.
- **Lid**, top down: the two fins stand upright.
- **Front plate**, outer face down.

## Assembly

1. Press the 8 M3 heat-set inserts into the body and lid: 4 vertical at the top corners, 4 in the front face.
   Press the 1/4"-20 insert into the underside, and the two M5 inserts beside it.
3. Slide the board in from the front, along the slots, until the jacks sit in the rear
   wall and the Pico's USB socket is behind its hole.
4. Screw the motor to the front plate (M3×8), with its cable connector facing up or down (see
   **Motor slots** below).
   Fit the pulley.
5. Plug the motor cable into J2.
6. Screw the plate to the body (M3×8). The motor hangs inside the case.
7. Screw on the lid (M3×6). Its two fins stop the board sliding forwards.

The driver's current pot and the microstep jumpers are both reached with the lid off. The
case is closed while it runs, so the current can't be changed in use.

## On the rig

The 1/4"-20 screw comes up into the insert from below. Slide the unit along the plate's slot to
tension the belt, then tighten the screw.

## Changing it

All dimensions are in `case/params.py`, in the board's coordinates. `case/parts.py` builds
the parts. `.venv/bin/python -m pytest tests/case -q` checks the fit: the board slides in,
34–48 mm motors fit, the rear holes line up with the committed PCB, and the inserts line up with
the screw holes.

- **USB height:** the hole assumes the Pico sits on 8.5 mm sockets, with the USB centre
  13.3 mm above the board. It is 6 mm tall, so it still fits if the real height is 1 mm
  off. Measure a real board and change `USB_Z` if it is further off.

## Finder shoe

The shoe bolts to the two M5 inserts under the case, at the centre line, at x = 40 and 120 mm
from the board's rear edge. Press it against the case's underside and screw it on with the two M5
hex-head screws.

**Motor slots:** the motor's four screws run in vertical slots (20 mm of travel) through the
front plate, and the centre pilot hole is a 23 mm-wide slot with the same travel. Loosen them, slide the motor to tension the belt, then tighten.
At the ends of the slots the motor body comes within 0.5 mm of the floor and of the lid. Its
connector, with the plug in, sticks out about 10 mm and so takes the last 10 mm of travel at
the end it faces: connector up uses the lower 10 mm, connector down the upper 10 mm. Mount the
motor with the connector facing away from the end you need. The slot direction
assumes the belt tensions by moving the motor up and down; confirm that on the rig.

## V3: compact servo housing

The motor sits on top of the v1.0 board and drives the focuser directly. About
90 x 61 x 90 mm (plus 16 mm of shaft in front).
Build: `.venv/bin/python -m case.build_v3` writes to `case/out-v3/`. Dimensions are in
`case/v3_params.py`, checks in `tests/case/test_v3.py`.

**Focuser interface (front face):** two M4, 18 mm apart, 33.5 mm below the motor shaft,
26.9 mm above the bottom face.

| Hardware | |
|---|---|
| 2 x M4x6x6 heat-set inserts | front face, focuser bracket |
| 8 x M3 heat-set inserts (<= 5 mm long) | 4 for the lid, 4 for the front plate |
| 4 x M3x10 black insex cylinder head (DIN 912) | lid |
| 4 x M3x10 black insex cylinder head (DIN 912) | front plate to body |
| 4 x M3x8 black insex cylinder head (DIN 912) | motor |

The heads sit flush in counterbores. The motor screws reach about 3 mm into the motor.

**Printing** (PETG or ASA, no supports intended; not yet test-printed): body floor down,
front plate front face down, lid top down.

**Assembly:** press in the inserts; slide the board into its slots from the front; screw the
motor to the front plate with its cable connector facing **down**; plug the motor cable into J2
(it can't be reached once the motor is in); lower plate and motor into the open body from above,
laying the slack beside J2; screw on the plate, then the lid. The
driver's current pot is under the motor, so set it before fitting the motor.

### Accessory interface

Top, bottom, left and right each have two M4 inserts (M4x6x6), 40 mm apart on the centre line,
so any plate fits any face. 8 inserts in all; screws are black DIN 912 M4, heads flush.

| Plate (`out-v3/mount_*.stl`) | | M4 screws (x2) |
|---|---|---|
| `shoe_foot` | male 60 degree finder foot, 30 wide x 11 high (V1 was 8: too little), 70 long | M4x12 |
| `finder_shoe` | female shoe, 11 deep, with side thumbscrew (one more M4 insert, M4x16 thumbscrew) | M4x6 |
| `vixen` | Vixen-style, 44 mm wide, 12 high, 60 degree included | M4x12 |
| `arca` | Arca style, 38 mm, 45 degree flanks | M4x10 |
| `quarter_inch` | captive 1/4"-20 hex nut (7/16" across flats), pushed in from the case side | M4x10 |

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
shadow gap that is cut entirely into the body (and the lid, for the ring in front of the plate);
the lid and front plate have no gap on the seam, so a small mismatch between printed parts
doesn't show. Matching gaps near the rear and the bottom keep the faces symmetric.

**Inserts:** every heat-set insert keeps at least 2 mm of plastic to any edge: outer faces,
grooves, fins, vents, board slots, inner walls and neighbouring insert holes, so pressing it in
doesn't deform them (checked in the tests).

**Ventilation:** only one grille, nine upright 2 x 10 mm slots along the top of the rear face (the
USB end). The grooves on the lid and sides are decoration and closed. The driver sits at the front
end, far from the grille, so check its temperature at your motor current.