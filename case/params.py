"""Every case dimension, in mm, in the BOARD FRAME.

x: from the board's rear edge (0) towards the motor; y: from the board's top long edge
(0..50, as in KiCad); z: up from the board's top surface. This frame is the PCB's own, so
it is mirror-imaged (KiCad's y points down the screen); parts.to_world() flips y for the
printed parts. Values marked PCB are checked against the committed board in the tests.
"""
import math

CLEAR = 0.3                 # print clearance

# Board v1.0 (ordered, fixed)
BOARD_L, BOARD_W, BOARD_T = 80.0, 50.0, 1.6

# Walls and slots
REAR_WALL = 2.0             # J1 front and J3 nose end flush with its outside (x = -2)
SLOT_DEPTH, SLOT_GAP = 2.0, 0.4
SLOT_Z = (-BOARD_T - SLOT_GAP / 2, SLOT_GAP / 2)        # -1.8 .. 0.2
SLOT_Y = (-SLOT_GAP / 2, BOARD_W + SLOT_GAP / 2)        # slot bottoms: -0.2, 50.2
INNER_Y = (SLOT_Y[0] + SLOT_DEPTH, SLOT_Y[1] - SLOT_DEPTH)   # wall faces 1.8, 48.2
SIDE_WALL = 2.5             # outside the slot bottom
OUTER_Y = (SLOT_Y[0] - SIDE_WALL, SLOT_Y[1] + SIDE_WALL)     # -2.7, 52.7

# Floor: the board slides in from the front over all of it, so its top stays below the
# board's through-hole pins (about 3.5 mm) everywhere; it is thick enough for the nut.
FLOOR_Z = -5.4
# Heat-set insert notation: thread x length x outside diameter, so 1/4"-20 x 12.7 x 8 is
# 12.7 mm long and 8 mm across. Each hole is ~0.5 mm under the insert's OD so it melts in and grips.
# 1/4"-20 heat-set insert in the floor, pressed in from the underside on the centre line
CAM_X, CAM_Y = 100.0, 25.0      # under the motor, near the centre of mass
CAM_INSERT_D = 7.5              # hole for the 1/4"-20 x 12.7 x 8 insert (8 mm OD)
CAM_INSERT_LEN = 12.7
FLOOR_SKIN = 1.4                # solid floor left above the insert
BOTTOM_Z = FLOOR_Z - CAM_INSERT_LEN - FLOOR_SKIN   # -19.5: the floor is deep enough for it

# Motor: NEMA 17 up to 48 mm, centred in y, hanging from the front plate
MOTOR_SQUARE = 42.3
MOTOR_HOLE_PITCH = 31.0
MOTOR_BOSS_D, MOTOR_BOSS_H = 22.0, 2.0
MOTOR_MAX_L = 48.0
MOTOR_FACE_X = 134.0
MOTOR_REAR_X = MOTOR_FACE_X - MOTOR_MAX_L       # 86: 6 mm cable gap after the board
MOTOR_Y = BOARD_W / 2
# The motor slides up and down in the front plate's slots (belt tension) over the full travel,
# with MOTOR_CLEAR to the floor at the bottom and to the lid at the top. MOTOR_BOTTOM_Z and
# SHAFT_Z are the middle of the travel, where the slots are centred.
MOTOR_SLOT_TRAVEL = 20.0
MOTOR_CLEAR = 0.5
MOTOR_BOTTOM_Z = FLOOR_Z + MOTOR_CLEAR + MOTOR_SLOT_TRAVEL / 2     # 5.1
SHAFT_Z = MOTOR_BOTTOM_Z + MOTOR_SQUARE / 2     # 26.25
# The motor's JST PH connector, at its rear end, sticks out CONNECTOR_OUT with the plug in.
# It faces up or down: mount the motor with it facing away from the end of the travel you
# need, since it takes the last CONNECTOR_OUT of the travel at the end it faces.
CONNECTOR_OUT = 10.0
CONNECTOR_W, CONNECTOR_L = 16.0, 10.0           # across y, along x from the motor's rear

# Bottom long edges of the body and the front plate: one outline, so they run on into each
# other. Each is a 4 mm round down to 45 degrees, then a 45 degree chamfer to the bottom face,
# so the body (printed floor down) has no overhang steeper than 45 degrees at the bed.
EDGE_R = 4.0
EDGE_FOOT = EDGE_R * (2 - math.sqrt(2))     # 2.34: how far in from the side the bottom face starts

# Front plate and lid
PLATE_T = 5.0
PLATE_X1 = MOTOR_FACE_X + PLATE_T               # 139
LID_UNDER_Z = MOTOR_BOTTOM_Z + MOTOR_SQUARE + MOTOR_SLOT_TRAVEL / 2 + MOTOR_CLEAR    # 57.9
LID_T = 2.5
LID_TOP_Z = LID_UNDER_Z + LID_T                 # 54.2

OUTER = (-REAR_WALL, OUTER_Y[0], BOTTOM_Z, PLATE_X1, OUTER_Y[1], LID_TOP_Z)

# M3 heat-set inserts and screws
INSERT_D, INSERT_DEPTH = 4.0, 5.0
SCREW_D = 3.4
BOSS_OUT = 2.3              # corner bosses bulge this far outside the side walls
BOSS_Y = (OUTER_Y[0] + 1.1, OUTER_Y[1] - 1.1)   # insert centre lines, -1.6 and 51.6
BOSS_BOTTOM_Z = LID_UNDER_Z - 11.7
LID_SCREWS = [(3.0, BOSS_Y[0]), (3.0, BOSS_Y[1]),          # (x, y), vertical
              (125.0, BOSS_Y[0]), (125.0, BOSS_Y[1])]
PLATE_SCREWS = [(BOSS_Y[0], LID_UNDER_Z - 7.7), (BOSS_Y[1], LID_UNDER_Z - 7.7),   # (y, z), along x
                (OUTER_Y[0] + 6.7, -9.4), (OUTER_Y[1] - 6.7, -9.4)]
BOSS_X = [(-REAR_WALL, 8.0), (120.0, MOTOR_FACE_X)]         # rear and front boss lengths

# Rear wall holes (PCB positions; heights from datasheets)
USB_Y, USB_Z = 13.39, 13.3          # PCB: Pico mid-line; 8.5 socket + 2.5 header + 1.0 PCB + 1.3
USB_HOLE = (10.0, 6.0, 1.5)         # width (y), height (z), corner radius
USB_RECESS = (13.0, 9.0, 1.0)       # outside, for a long plug grip
J1_Y = 29.2                         # PCB: DC-005 pin 1
J1_BODY = (9.0, 10.9)               # width, height
J1_CUT_Y = (J1_Y - J1_BODY[0] / 2 - CLEAR, J1_Y + J1_BODY[0] / 2 + CLEAR)   # 24.4..34.0
J1_CUT_Z = (-SLOT_GAP / 2 - CLEAR, J1_BODY[1] + CLEAR)    # -0.5..11.2: board may sit low in the slot
J3_Y, J3_Z = 40.5, 2.5              # PCB: PJ-320D nose, Ø5, sitting on the board
J3_HOLE_D = 5.8

# Lid openings
BOARD_STOP_X = (BOARD_L + CLEAR, BOARD_L + CLEAR + 5.0)    # 80.3..85.3: stiff, clear of a 48 mm motor
BOARD_STOP_YS = [(5.0, 20.0), (36.0, 45.0)]                # clear of J2 (y 24.6..31.4)
STOP_SOCKET_D = 2.0         # fin tips sit in notches in the floor, which they rest against
BOARD_STOP_Z = FLOOR_Z - STOP_SOCKET_D + CLEAR

# De-warping. Warping starts where a large, thin bed face shrinks: the body's floor and the
# 2.5 mm lid. Corners peel first, so the plan corners are rounded; the floor's underside is
# opened into a few large pockets with ribs on the bed, so less of it shrinks against the bed
# and less PETG is used. Solid rims and discs keep the inserts intact. The body's pockets are
# long lanes, each about 13 mm across, so their ceilings bridge across the short way.
LID_CORNER_R = 6.0          # plan corners of the lid's outside face
WARP_PITCH = 12.0           # lid pocket pitch
CENTRE_LANE_W = 12.5        # body underside: the pocket lane on the inserts' centre line
MAX_LANE_W = 15.0           # the lanes either side are split to bridge no further than this
WARP_RIB = 2.4              # rib width between pockets (bed contact)
WARP_SKIN = 3.0             # solid floor kept above the pockets
WARP_EDGE = 3.0             # solid rim around the underside
INSERT_WALL = 3.5              # solid plastic round each underside insert hole
CAM_KEEP = CAM_INSERT_D / 2 + INSERT_WALL   # 7.25: solid disc round the 1/4"-20 insert
MIN_POCKET = 8.0               # a lane piece shorter than this between inserts stays solid
CAVITY_X = (WARP_EDGE, MOTOR_FACE_X - 8.0)                   # 8 mm front rim keeps the insert bosses solid
CAVITY_Y = (OUTER_Y[0] + EDGE_FOOT + WARP_EDGE, OUTER_Y[1] - EDGE_FOOT - WARP_EDGE)
LID_CAVITY_Y = (OUTER_Y[0] + WARP_EDGE, OUTER_Y[1] - WARP_EDGE)   # the lid's edges are square
CAVITY_TOP_Z = FLOOR_Z - WARP_SKIN
LID_POCKET_D = 1.0          # shallow pockets in the lid's outside (bed) face; 1.5 mm skin stays
LID_POCKET_CLEAR = 3.0      # solid margin round the screw holes

# Front plate vents: five slots through the plate above the motor, (y, z). The driver is at the
# far rear of the board, so these air the motor cavity rather than the driver's heatsink.
FRONT_VENT_YS = [MOTOR_Y + (i - 2) * 3.5 for i in range(5)]   # slot centres y 18..32
FRONT_VENT_W = 2.0                                             # slot width (along y)
FRONT_VENT_Z = (LID_UNDER_Z - 5.7, LID_UNDER_Z + 0.3)            # slot height, top of the cavity

# Cross bars: tie the side walls together under the lid, over the board only (the motor
# travels up to the lid), clear of the driver's current pot (x 63..80). Each bar's underside
# rises at 45 degrees from both walls to BAR_T under the lid, so the body prints without support.
BAR_XS = (25.0, 58.0)       # bar centres along x
BAR_W = 4.0                 # along x
BAR_T = 3.0                 # depth at mid-span

# Housing inserts and the two mounts that bolt to them: a finder shoe OR a 1/4"-20 plate.
# M5 x 10 x 7 inserts: 10 mm long, 7 mm OD (notation above).
INSERT5_X = (40.0, 120.0)           # along x, on the centre line y = MOTOR_Y
INSERT5_D = 6.5                     # hole for the 7 mm OD insert
INSERT5_DEPTH = 10.0                # from the underside; leaves 4.1 mm of floor above
INSERT5_KEEP = INSERT5_D / 2 + INSERT_WALL  # 6.75: solid disc round each insert
MOUNT_HOLE_D = 5.5                  # M5 clearance in the mounts
MOUNT_CB_D, MOUNT_CB_DEPTH = 9.0, 4.0   # straight counterbore on the outside face for the M5 hex head

# Finder shoe: 30 mm on the outside, 8 mm high, 60 degree dovetail sides (housing side ~20.8 mm). The screws go in
# from the wide outside face. The finder base presses on the sloped sides and down on the top.
SHOE_W, SHOE_H = 30.0, 8.0                       # outside width (Vixen male: 30), height
SHOE_ANGLE = 60.0                                # included angle of the dovetail sides (Vixen finder base)
# housing-side width follows from the angle: each side steps in by H * tan(angle / 2)
SHOE_TOP_W = SHOE_W - 2 * SHOE_H * math.tan(math.radians(SHOE_ANGLE / 2))
SHOE_X = (28.0, 132.0)              # along the focuser's length

