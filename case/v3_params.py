"""Dimensions for Case V3 (compact "servo" housing), in mm, board frame (see params.py).

The motor sits on top of the carrier board v1.0 and drives the focuser directly. The focuser
mounts to the front face with two M4 screws, 18 mm apart, 33.5 mm below the motor shaft
(the ZWO EAF mini style interface).
"""
from case import params as base

CLEAR = base.CLEAR
BOARD_L, BOARD_W, BOARD_T = base.BOARD_L, base.BOARD_W, base.BOARD_T
REAR_WALL = base.REAR_WALL                 # the rear jacks are made for a 2 mm wall
SLOT_Z, SLOT_Y, INNER_Y = base.SLOT_Z, base.SLOT_Y, base.INNER_Y
FLOOR_Z = base.FLOOR_Z                     # -5.4, under the board's through-hole pins
MID_Y = BOARD_W / 2

# Motor: NEMA 17 up to 48 mm, shaft forward, cable connector facing DOWN over the Pico
MOTOR_SQUARE, MOTOR_HOLE_PITCH = base.MOTOR_SQUARE, base.MOTOR_HOLE_PITCH
MOTOR_BOSS_D, MOTOR_BOSS_H = base.MOTOR_BOSS_D, base.MOTOR_BOSS_H
MOTOR_MAX_L = base.MOTOR_MAX_L
CONNECTOR_OUT, CONNECTOR_W, CONNECTOR_L = base.CONNECTOR_OUT, base.CONNECTOR_W, base.CONNECTOR_L
SHAFT_D, SHAFT_L = 5.0, 24.0
PICO_TOP_Z = 15.0
MOTOR_CLEAR = 0.5
MOTOR_BOTTOM_Z = PICO_TOP_Z + CONNECTOR_OUT + MOTOR_CLEAR     # 25.5
SHAFT_Z = MOTOR_BOTTOM_Z + MOTOR_SQUARE / 2                   # 46.65

# The front plate's rear face is the motor's mounting face and the board's front stop
MOTOR_FACE_X = BOARD_L + CLEAR             # 80.3
PLATE_T = 8.0
PLATE_X1 = MOTOR_FACE_X + PLATE_T          # 88.3

# Focuser interface on the front face
MOUNT_DROP = 33.5                          # shaft axis to the M4 hole line
MOUNT_PITCH = 18.0
MOUNT_Z = SHAFT_Z - MOUNT_DROP             # 13.15
MOUNT_YS = (MID_Y - MOUNT_PITCH / 2, MID_Y + MOUNT_PITCH / 2)
M4_INSERT_D, M4_INSERT_L = 5.6, 6.0       # front only: M4 x 6 x 6 heat-set insert, hole diameter, length

# Outline
OUTER_Y = (-5.5, 55.5)                     # 61 wide: INSERT_WALL round the corner inserts
BOTTOM_Z = -14.7                           # floor 9.3 thick: the bottom M5 holes stay blind
BOTTOM_SKIN = 1.0                          # solid floor over the bottom M5 holes, under the board's
                                           # pins: a too-long screw bottoms out here, not on the PCB
LID_UNDER_Z = MOTOR_BOTTOM_Z + MOTOR_SQUARE + MOTOR_CLEAR     # 68.3
LID_T = 10.0                               # M3 inserts in its end faces, INSERT_WALL all round
LID_TOP_Z = LID_UNDER_Z + LID_T            # 78.3
CHAMFER = 2.0                              # long edges, 45 degrees
END_CHAMFER = 1.2                          # edges of the two end faces

INSERT_WALL = 2.0                          # least plastic from an insert hole to any edge or hole

# M3 screws: heat-set inserts (Ø4.0 x 5); black insex cylinder heads (DIN 912, straight sides)
# sitting flush in flat-bottomed counterbores
INSERT_D, INSERT_DEPTH = base.INSERT_D, base.INSERT_DEPTH
SCREW_D = base.SCREW_D
HEAD_D, HEAD_H = 5.5, 3.0                  # the DIN 912 M3 head
HEX_AF, HEX_DEPTH = 2.5, 1.5
CB_D, CB_DEPTH = 6.0, HEAD_H + 0.05        # head face a hair below the surface
BODY_SCREW_L, MOTOR_SCREW_L, LID_SCREW_L = 10.0, 8.0, 10.0    # under the head
# Every M3 insert hole is this much deeper than the insert, so a screw tip never meets the
# plastic the insert pushes ahead of it. A tip that bottoms out jacks the insert away from the
# hole floor and splits the layers there (V3's first print: vertical lid screws in the body).
M3_HOLE_DEPTH = INSERT_DEPTH + 2.5
M4_HOLE_DEPTH = M4_INSERT_L + 2.5          # deeper than the plate, so the hole runs through
SCREW_Y = (-0.5, 50.5)                     # in the side walls, clear of the motor
PLATE_SCREWS = [(y, z) for y in SCREW_Y for z in (-8.7, 62.0)]
MID_X = (PLATE_X1 - REAR_WALL) / 2          # 43.15, middle of the case's length
# The lid sits between the front plate and a rear cap (the top of the body's rear end, as thick
# as the plate) and is screwed to both along x: every screw then pulls along the printed layers
# of the part it holds, never across them. Two M3 inserts in each end face of the lid.
REAR_CAP_X1 = 2 * MID_X - MOTOR_FACE_X     # 6.0, the front plate's seam mirrored
# Tongue and groove along both long seams: a rib under each long edge of the lid drops into a
# groove in the top of the side wall, so the lid locates and closes with no see-through gap.
# Printing: the groove prints open-topped in the body (floor down), the tongue prints last on the
# lid (top down), so neither overhangs. 0.25 play a side covers FDM's usual +0.1..0.2 per wall;
# the tongue's tip is chamfered so it finds the groove.
GROOVE_W, GROOVE_D = 2.5, 2.0              # in the wall top, INSERT_WALL from the plate inserts
TONGUE_W, TONGUE_H = 2.0, 1.8              # 0.2 under: the lid sits on the walls, not the tongue
TONGUE_TIP = 0.4                           # 45 degree chamfer on both tip edges
GROOVE_YS = (-1.4, BOARD_W + 1.4)          # middle of the wall between the shadow gap and the inside
LID_FIT = 0.15                             # the lid's rear end clears the cap by this
LID_X0 = REAR_CAP_X1 + LID_FIT
# Trapezoid ribs and grooves between the screw columns of both end seams (the screws fill the
# walls' width, so the side walls get none): the front plate's two ribs sit in grooves in the front
# faces of the lid and the floor; the lid's rear rib sits in a groove in the rear cap. 45 degree
# flanks, so every one prints without a support whichever way up its part lies.
END_RIB_TIP, END_RIB_H = 1.4, 1.4          # rib: tip width and height; the base is TIP + 2 H wide
END_GROOVE_TIP, END_GROOVE_D = 1.8, 1.6    # groove: 0.2 play a side at the tip, 0.2 under it
END_RIB_Y = (4.0, BOARD_W - 4.0)           # INSERT_WALL clear of the screw columns' inserts
# Side ribs: one on each side wall's front face, between the two plate screws. They are narrow
# because the wall is crowded (shadow gap outside, board slot inside), and plain rectangles with a
# chamfered tip: the groove is a vertical channel in a body that prints floor down, the rib grows
# upward off the plate, so neither overhangs. 0.2 play a side, 0.2 under the tip.
SIDE_RIB_W, SIDE_RIB_H, SIDE_RIB_C = 1.2, 1.3, 0.3
SIDE_GROOVE_W, SIDE_GROOVE_D = 1.6, 1.5
SIDE_RIB_YS = (-2.3, BOARD_W + 2.3)        # between the shadow gap (-4.6) and the board slot (-0.2)
SIDE_RIB_ZS = (-4.5, 57.8)                 # INSERT_WALL clear of the two plate-screw inserts
LID_RIB_Z = LID_UNDER_Z + LID_T / 2        # the middle of the lid's end faces
FLOOR_RIB_Z = (BOTTOM_Z + FLOOR_Z) / 2     # the middle of the floor's front face
LID_SCREW_Z = LID_UNDER_Z + LID_T / 2      # 73.3, middle of the lid
LID_SCREWS = [(y, LID_SCREW_Z) for y in SCREW_Y]    # (y, z), the same at both ends
LID_BOSS_OUT_Y = 3.5                       # inner face of the plate-screw bosses (motor at 3.85)
BOSS_HALF = INSERT_D / 2 + INSERT_WALL      # 4: boss reach round a corner insert
PLATE_BOSS_L = 9.0                          # along x, behind the front plate inserts

# Front face: shallow ring round the pilot bore
RING_ID, RING_OD, RING_DEPTH = 26.0, 30.0, 0.8

# Styling: end-cap shadow grooves and cooling fins
SHADOW_W, SHADOW_D = 1.2, 0.9
# Shadow gaps: each lies wholly on the body and lid, the full SHADOW_W wide, and ends exactly at
# a seam, so the seam is the back wall of the recess and a slight mismatch between printed parts
# doesn't show. The front plate, the rear cap and the lid's long edges carry no gap on the seam.
# The two rings round the case mirror each other, as do the two level gaps.
SHADOW_XS = (REAR_CAP_X1,                                  # behind it the rear cap (x of the rear edge)
             MOTOR_FACE_X - SHADOW_W)                      # in front of it the front plate
SHADOW_ZS = (BOTTOM_Z + LID_TOP_Z - LID_UNDER_Z,           # twin, near the bottom (z of the lower edge)
             LID_UNDER_Z - SHADOW_W)                       # under the lid (sides and rear)
FIN_X = (2 * MID_X - 73.3, 73.3)
SIDE_Z = (BOTTOM_Z + LID_TOP_Z) / 2        # 32.3: accessory holes on the side faces
FIN_ZS = tuple(SIDE_Z + s * d for s in (-1, 1) for d in (7.5, 11.5, 15.5))    # flat band between
FIN_W, FIN_FLOOR_W, FIN_D = 2.6, 0.8, 0.9  # 45 degree flanks
LID_FIN_YS = tuple(MID_Y + s * d for s in (-1, 1) for d in (9.0, 14.0, 19.0))

# Accessory interface, the same on the top, bottom and both sides: two M5 inserts on the
# centre line of the face, 40 mm apart. The plates are in v3_mounts.py.
ACC_INSERT_D, ACC_INSERT_L = 6.5, 8.0      # M5 x 8 x 7 heat-set insert: hole diameter, insert length
ACC_HOLE_DEPTH = ACC_INSERT_L + 2.5        # 10.5: deeper than the side walls and the lid, so
                                           # those holes run through to the inside
ACC_BOTTOM_DEPTH = FLOOR_Z - BOTTOM_Z - BOTTOM_SKIN   # 8.3: blind, 0.3 past the insert
ACC_PITCH = 40.0
ACC_X = MID_X                              # the pair sits in the middle of every face
ACC_XS = (ACC_X - ACC_PITCH / 2, ACC_X + ACC_PITCH / 2)
ACC_BOSS_Y = 3.1                           # side inserts: inner face of their bosses
ACC_BOSS_L, ACC_BOSS_H = 11.0, 11.0         # INSERT_WALL round the 6.5 hole

# Ventilation: one grille of upright slots along the top of the rear face (the USB end)
GRILL_YS = tuple(MID_Y + (i - 4) * 4.0 for i in range(9))    # slot centres, y 9..41
GRILL_W = 2.0                              # slot width, ends rounded
GRILL_Z = (LID_UNDER_Z - 17.0, LID_UNDER_Z - 7.0)            # below the rear cap's 45 degree underside
