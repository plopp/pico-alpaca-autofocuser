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
M4_INSERT_D, M4_INSERT_DEPTH = 5.6, 6.5    # blind: M4 x 6 x 6 heat-set insert, 1.5 skin behind

# Outline
OUTER_Y = (-5.5, 55.5)                     # 61 wide: INSERT_WALL round the corner inserts
BOTTOM_Z = -13.7                           # floor: room round the bottom corner inserts
LID_UNDER_Z = MOTOR_BOTTOM_Z + MOTOR_SQUARE + MOTOR_CLEAR     # 68.3
LID_T = 8.0                                # takes the M4 accessory inserts
LID_TOP_Z = LID_UNDER_Z + LID_T            # 71.3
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
SCREW_Y = (-0.5, 50.5)                     # in the side walls, clear of the motor
PLATE_SCREWS = [(y, z) for y in SCREW_Y for z in (-8.7, 62.0)]
LID_SCREW_Y = SCREW_Y
MID_X = (PLATE_X1 - REAR_WALL) / 2          # 43.15, middle of the case's length
LID_SCREW_XS = (2 * MID_X - 68.0, 68.0)     # mirrored about the middle
LID_SCREWS = [(x, y) for x in LID_SCREW_XS for y in LID_SCREW_Y]
LID_BOSS_OUT_Y = 3.5                       # inner face of the lid insert bosses (motor at 3.85)
BOSS_HALF = INSERT_D / 2 + INSERT_WALL      # 4: boss reach round a corner insert
PLATE_BOSS_L = 9.0                          # along x, behind the front plate inserts

# Front face: shallow ring round the pilot bore
RING_ID, RING_OD, RING_DEPTH = 26.0, 30.0, 0.8

# Styling: end-cap shadow grooves and cooling fins
SHADOW_W, SHADOW_D = 1.2, 0.9
# Shadow gaps: each lies wholly on the body (and the lid, for the front ring), the full
# SHADOW_W wide, and ends exactly at the seam, so the seam is the back wall of the recess and a
# slight mismatch between printed parts doesn't show. The lid and the front plate carry no gap
# on the seam. Each gap has a mirror twin, which keeps the faces symmetric.
SHADOW_XS = (2 * MID_X - MOTOR_FACE_X,                     # twin, near the rear (x of the gap's rear edge)
             MOTOR_FACE_X - SHADOW_W)                      # in front of it the front plate
SHADOW_ZS = (BOTTOM_Z + LID_TOP_Z - LID_UNDER_Z,           # twin, near the bottom (z of the lower edge)
             LID_UNDER_Z - SHADOW_W)                       # under the lid (sides and rear)
FIN_X = (2 * MID_X - 73.3, 73.3)
SIDE_Z = (BOTTOM_Z + LID_TOP_Z) / 2        # 31.55: accessory holes on the side faces
FIN_ZS = tuple(SIDE_Z + s * d for s in (-1, 1) for d in (7.5, 11.5, 15.5))    # flat band between
FIN_W, FIN_FLOOR_W, FIN_D = 2.6, 0.8, 0.9  # 45 degree flanks
LID_FIN_YS = tuple(MID_Y + s * d for s in (-1, 1) for d in (9.0, 14.0, 19.0))

# Accessory interface, the same on the top, bottom and both sides: two M4 inserts on the
# centre line of the face, 40 mm apart. The plates are in v3_mounts.py.
ACC_PITCH = 40.0
ACC_X = MID_X                              # the pair sits in the middle of every face
ACC_XS = (ACC_X - ACC_PITCH / 2, ACC_X + ACC_PITCH / 2)
ACC_BOSS_Y = 3.1                           # side inserts: inner face of their bosses
ACC_BOSS_L, ACC_BOSS_H = 10.0, 10.0

# Ventilation: one grille of upright slots along the top of the rear face (the USB end)
GRILL_YS = tuple(MID_Y + (i - 4) * 4.0 for i in range(9))    # slot centres, y 9..41
GRILL_W = 2.0                              # slot width, ends rounded
GRILL_Z = (LID_UNDER_Z - 13.0, LID_UNDER_Z - 3.0)            # below the lid's shadow gap
