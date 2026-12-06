"""The L-shaped focuser bracket for Case V3, after the ZWO EAF mini style drawing.

The leg bolts to the case's front face (2 x M4, 18 apart); the arm runs forward, under the
focuser, and bolts to it through the slots.

Own frame: x forward from the case's front face, y across (0 = middle), z = 0 on the arm's outer
face (against the focuser), negative towards the leg's free end.

Labelled on the drawing: length 92, drop 32, leg 4, arm 5, slot positions 38 / 54.5 / 67 / 82,
slot spacings 14 / 20 / 22 / 20, R2.5 and R2.1. Scaled off the drawing: width 31, slot lengths,
the root block and its pocket (pocket depth guessed). Not on the drawing at all: where the leg's
M4 holes sit, so they are vertical slots, which also adjusts the shaft height.
"""
from build123d import Part, Plane, Pos, RectangleRounded, extrude

from case import v3_params as p
from case.parts import box

LENGTH, WIDTH, DROP = 92.0, 31.0, 32.0
LEG_T, ARM_T = 4.0, 5.0
END_R = 3.5                                       # corners at the arm's far end
BLOCK_X, BLOCK_T = 16.0, 6.3                      # thickened root of the arm
POCKET_X, POCKET_W, POCKET_D = (4.0, 14.3), 12.2, 3.0
CENTRE_SLOT = (18.0, 90.0, 4.2)                   # from x, to x, width
# (centre x, spacing across, overall length, width)
SLOT_PAIRS = [(38.0, 14.0, 18.0, 3.5), (54.5, 20.0, 13.4, 5.0),
              (67.0, 22.0, 10.0, 5.0), (82.0, 20.0, 16.0, 5.0)]
# Leg slots for the case: M4 axis this far below the arm's outer face, from .. to
LEG_SLOT = (11.5, 27.0)
LEG_SLOT_W = 4.5
SCREW_L = 10.0                                    # M4: 4 through the leg, 6 into the insert


def _slot_z(x, y, length, width) -> Part:
    """Slot through the arm and block, long axis along x."""
    shape = RectangleRounded(length, width, width / 2 - 0.01)
    return extrude(Plane.XY.offset(-BLOCK_T - 1) * Pos(x, y) * shape, dir=(0, 0, 1),
                   amount=BLOCK_T + 2)


def bracket() -> Part:
    half = WIDTH / 2
    leg = box(0, -half, -DROP, LEG_T, half, 0)
    plan = Pos(LENGTH / 2, 0) * RectangleRounded(LENGTH, WIDTH, END_R)
    arm = extrude(Plane.XY.offset(-ARM_T) * plan, dir=(0, 0, 1), amount=ARM_T)
    arm &= box(LEG_T - 0.1, -half, -ARM_T, LENGTH, half, 0)
    block = box(LEG_T - 0.1, -half, -BLOCK_T, BLOCK_X, half, 0)
    part = leg + arm + block

    cuts = [box(POCKET_X[0], -POCKET_W / 2, -BLOCK_T - 1,
                POCKET_X[1], POCKET_W / 2, -BLOCK_T + POCKET_D)]
    x0, x1, w = CENTRE_SLOT
    cuts.append(_slot_z((x0 + x1) / 2, 0, x1 - x0, w))
    for x, spacing, length, width in SLOT_PAIRS:
        cuts += [_slot_z(x, s * spacing / 2, length, width) for s in (-1, 1)]
    top, bottom = LEG_SLOT
    run = bottom - top + LEG_SLOT_W
    for y in (-p.MOUNT_PITCH / 2, p.MOUNT_PITCH / 2):
        slot = RectangleRounded(LEG_SLOT_W, run, LEG_SLOT_W / 2 - 0.01)
        cuts.append(extrude(Plane.YZ.offset(-1) * Pos(y, -(top + bottom) / 2) * slot,
                            dir=(1, 0, 0), amount=LEG_T + 2))
    return part - (Part() + cuts)


def on_case(part: Part, depth: float = sum(LEG_SLOT) / 2) -> Part:
    """Bolted to the front face (board frame), the M4s `depth` below the arm's outer face."""
    return Pos(p.PLATE_X1, p.MID_Y, p.MOUNT_Z + depth) * part


def shaft_height(depth: float) -> float:
    """How far the motor shaft sits beyond the arm's outer face, towards the focuser."""
    return p.MOUNT_DROP - depth
