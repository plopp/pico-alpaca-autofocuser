"""Shared helpers for the case parts, built in the board frame (see params.py).

box(), rod_x() and rod_z() make the primitives; board_envelope() is the keep-out volume of
the populated board; _rear_holes() and _slots() are the rear jack openings and board slots the
body cuts. to_world() mirrors a part into a real (right-handed) frame for export.
"""
from build123d import Box, Circle, Part, Plane, Polygon, Pos, RectangleRounded, extrude

from case import params as p



def box(x0, y0, z0, x1, y1, z1) -> Part:
    """Axis-aligned box between two corners."""
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def rod_x(y, z, d, x0, x1) -> Part:
    """Cylinder along x."""
    return extrude(Plane.YZ.offset(x0) * Pos(y, z) * Circle(d / 2), amount=x1 - x0)


def rod_z(x, y, d, z0, z1) -> Part:
    """Cylinder along z."""
    return extrude(Plane.XY.offset(z0) * Pos(x, y) * Circle(d / 2), amount=z1 - z0)


def to_world(part: Part) -> Part:
    """Board frame (KiCad y, mirror-imaged) -> real frame: y becomes -y."""
    return part.mirror(Plane.XZ)


def board_envelope() -> Part:
    """Board v1.0 with everything on it, including the jacks' overhang and the pins below."""
    parts = [
        box(0, 0, -p.BOARD_T, p.BOARD_L, p.BOARD_W, 0),                 # PCB
        box(0, 2.5, -p.BOARD_T - 3.4, p.BOARD_L, 47.5, -p.BOARD_T),     # through-hole pins
        box(0, 2.9, 0, 53.0, 23.9, 15.0),                               # Pico on sockets
        box(63.0, 3.0, 0, 80.0, 24.0, 22.0),                            # TMC2209 + heatsink
        box(55.5, 29.8, 0, 64.5, 42.2, 11.0),                           # C1
        box(66.0, 24.6, 0, 79.5, 31.4, 16.0),                           # J2 + motor plug
        box(-p.REAR_WALL, p.J1_Y - p.J1_BODY[0] / 2, 0,
            11.5, p.J1_Y + p.J1_BODY[0] / 2, p.J1_BODY[1]),             # J1 DC-005
        box(0, 35.95, 0, 12.1, 45.05, 5.2),                             # J3 PJ-320D body
        rod_x(p.J3_Y, p.J3_Z, 5.0, -p.REAR_WALL, 0),                    # J3 nose
        box(66.0, 24.6, 0, 79.5, 31.4, 16.0),                           # J2 + motor plug
        box(-p.REAR_WALL, p.J1_Y - p.J1_BODY[0] / 2, 0,
            11.5, p.J1_Y + p.J1_BODY[0] / 2, p.J1_BODY[1]),             # J1 DC-005
        box(0, 35.95, 0, 12.1, 45.05, 5.2),                             # J3 PJ-320D body
        rod_x(p.J3_Y, p.J3_Z, 5.0, -p.REAR_WALL, 0),                    # J3 nose
    ]
    return Part() + parts


MID_PLANE = Plane((0, p.BOARD_W / 2, 0), z_dir=(0, 1, 0))


def _rear_holes() -> list[Part]:
    x0, x1 = -p.REAR_WALL - 1, 0.5
    usb_w, usb_h, usb_r = p.USB_HOLE
    rec_w, rec_h, rec_d = p.USB_RECESS
    return [
        extrude(Plane.YZ.offset(x0) * Pos(p.USB_Y, p.USB_Z)
                * RectangleRounded(usb_w, usb_h, usb_r), amount=x1 - x0),
        extrude(Plane.YZ.offset(x0) * Pos(p.USB_Y, p.USB_Z)
                * RectangleRounded(rec_w, rec_h, 2.0), amount=1 + rec_d),
        box(x0, p.J1_CUT_Y[0], p.J1_CUT_Z[0], x1, p.J1_CUT_Y[1], p.J1_CUT_Z[1]),
        rod_x(p.J3_Y, p.J3_Z, p.J3_HOLE_D, x0, x1),
    ]


def _slots() -> list[Part]:
    """Board slots. The ceiling is flat for 0.5 mm, then rises at 45° to the inner wall face,
    so the wall above prints without a 2 mm flat overhang."""
    y0, flat = p.SLOT_Y[0], p.SLOT_Y[0] + 0.5
    z0, z1 = p.SLOT_Z
    rise = p.INNER_Y[0] + 0.5 - flat
    profile = Polygon((y0, z0), (y0, z1), (flat, z1), (flat + rise, z1 + rise),
                      (flat + rise, z0))
    low = extrude(Plane.YZ.offset(0) * profile, dir=(1, 0, 0), amount=p.MOTOR_FACE_X + 1)
    return [low, low.mirror(MID_PLANE)]
