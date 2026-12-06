"""Dimensions for Case V2 (ZWO EAF-style direct-coupled housing), in mm, board frame.

Reuses the exact PCB envelope and rear jack positions from case/params.py so both
cases fit the same 80 x 50 mm carrier board and NEMA 17 stepper motor.
"""
from case import params as base

CLEAR = base.CLEAR

# Board & rear cutouts (identical to V1)
BOARD_L, BOARD_W, BOARD_T = base.BOARD_L, base.BOARD_W, base.BOARD_T
REAR_WALL = base.REAR_WALL
SLOT_DEPTH, SLOT_GAP = base.SLOT_DEPTH, base.SLOT_GAP
SLOT_Z = base.SLOT_Z
SLOT_Y = base.SLOT_Y
INNER_Y = base.INNER_Y
SIDE_WALL = base.SIDE_WALL
OUTER_Y = base.OUTER_Y                     # -2.7 .. 52.7 (55.4 mm wide)

USB_Y, USB_Z = base.USB_Y, base.USB_Z
USB_HOLE, USB_RECESS = base.USB_HOLE, base.USB_RECESS
J1_Y, J1_BODY = base.J1_Y, base.J1_BODY
J1_CUT_Y, J1_CUT_Z = base.J1_CUT_Y, base.J1_CUT_Z
J3_Y, J3_Z, J3_HOLE_D = base.J3_Y, base.J3_Z, base.J3_HOLE_D

BOARD_STOP_X = base.BOARD_STOP_X
BOARD_STOP_YS = base.BOARD_STOP_YS
STOP_SOCKET_D = base.STOP_SOCKET_D

# Compact floor: deep enough for M4 x 6 x 6 heat-set inserts + 1.4 mm skin
FLOOR_Z = base.FLOOR_Z                     # -5.4
M4_INSERT_D = 5.6                          # hole for M4 x 6 x 6 brass heat-set insert
M4_INSERT_DEPTH = 6.2
FLOOR_SKIN = 1.4
BOTTOM_Z = FLOOR_Z - M4_INSERT_DEPTH - FLOOR_SKIN   # -13.0

# Fixed direct-coupled NEMA 17 (no 20 mm belt-tension slot travel -> sleek EAF profile)
MOTOR_SQUARE = base.MOTOR_SQUARE
MOTOR_HOLE_PITCH = base.MOTOR_HOLE_PITCH
MOTOR_BOSS_D, MOTOR_BOSS_H = base.MOTOR_BOSS_D, base.MOTOR_BOSS_H
MOTOR_MAX_L = base.MOTOR_MAX_L
MOTOR_FACE_X = base.MOTOR_FACE_X           # 134.0
MOTOR_REAR_X = base.MOTOR_REAR_X           # 86.0
MOTOR_Y = base.MOTOR_Y                     # 25.0
MOTOR_CLEAR = 0.5
MOTOR_BOTTOM_Z = FLOOR_Z + MOTOR_CLEAR     # -4.9
SHAFT_Z = MOTOR_BOTTOM_Z + MOTOR_SQUARE / 2         # 16.25
CONNECTOR_OUT = base.CONNECTOR_OUT
CONNECTOR_W, CONNECTOR_L = base.CONNECTOR_W, base.CONNECTOR_L

# Lid & front plate
PLATE_T = 5.0
PLATE_X1 = MOTOR_FACE_X + PLATE_T          # 139.0
LID_UNDER_Z = MOTOR_BOTTOM_Z + MOTOR_SQUARE + CONNECTOR_OUT + MOTOR_CLEAR   # 47.9
LID_T = 2.5
LID_TOP_Z = LID_UNDER_Z + LID_T            # 50.4
BOARD_STOP_Z = FLOOR_Z - STOP_SOCKET_D + CLEAR

# Signature ZWO EAF 45-degree octagonal chamfers & side cooling ribs
CHAMFER = 4.5                              # 45° chamfer on all 4 longitudinal edges
RIB_X = (14.0, 124.0)
RIB_ZS = (4.0, 14.0, 24.0, 34.0)           # 4 horizontal decorative ribs per side
RIB_W = 1.8
RIB_DEPTH = 0.7

# M3 corner screws (lid & front plate)
INSERT_D, INSERT_DEPTH = base.INSERT_D, base.INSERT_DEPTH
SCREW_D = base.SCREW_D
LID_SCREW_Y = (OUTER_Y[0] + 6.5, OUTER_Y[1] - 6.5)  # inside top chamfer
LID_SCREWS = [(4.0, LID_SCREW_Y[0]), (4.0, LID_SCREW_Y[1]),
              (128.0, LID_SCREW_Y[0]), (128.0, LID_SCREW_Y[1])]
PLATE_SCREWS = [(OUTER_Y[0] + 6.5, LID_UNDER_Z - 6.5),
                (OUTER_Y[1] - 6.5, LID_UNDER_Z - 6.5),
                (OUTER_Y[0] + 6.5, BOTTOM_Z + 6.5),
                (OUTER_Y[1] - 6.5, BOTTOM_Z + 6.5)]

# ZWO EAF-compatible bottom M4 mounting hole pattern (parametric: easy to tweak)
EAF_M4_Y_PITCH = 30.0                      # across case width (centred on MOTOR_Y)
EAF_M4_XS = (45.0, 75.0, 105.0)            # 30 mm pitch along length (choose front or rear pair)
EAF_M4_YS = (MOTOR_Y - EAF_M4_Y_PITCH / 2, MOTOR_Y + EAF_M4_Y_PITCH / 2)

# Printable ZWO-style L-bracket
BRACKET_T = 5.0
BRACKET_W = 44.0                           # centred on MOTOR_Y
BRACKET_BASE_X = (70.0, 112.0)             # bolts to the front two M4 pairs (75 & 105)
BRACKET_DROP_Z = 38.0                      # vertical leg extending below BOTTOM_Z
BRACKET_SLOT_PITCH = (22.0, 36.0)          # slotted M4 holes for telescope focuser bodies
M4_CLEAR_D = 4.4
