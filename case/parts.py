"""The printed parts, built in the board frame (see params.py) as assembled.

    body()        floor, side walls with the board slots, cross bars under the lid,
                  rear wall with the jack holes,
                  1/4"-20 insert hole, M3 and M5 insert holes; open front and top
    front_plate() carries the motor
    lid()         board stop, de-warping pockets (no openings: the pot is set lid off)

board_envelope() and motor_envelope() are keep-out volumes for the tests and previews.
to_world() mirrors a part into a real (right-handed) frame for printing.
"""
import math

from build123d import (Box, Circle, Part, Plane, Polygon, Pos, RectangleRounded,
                       extrude)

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
    ]
    return Part() + parts


def motor_envelope(length: float = p.MOTOR_MAX_L, dz: float = 0.0, connector: str = 'up') -> Part:
    """NEMA 17 body hanging from the front plate, boss, shaft, and the connector with its plug
    at the rear, facing 'up' or 'down'. dz moves it along the plate's slots
    (±MOTOR_SLOT_TRAVEL / 2)."""
    rear = p.MOTOR_FACE_X - length
    half = p.MOTOR_SQUARE / 2
    bottom, shaft = p.MOTOR_BOTTOM_Z + dz, p.SHAFT_Z + dz
    top = bottom + p.MOTOR_SQUARE
    plug_z = (top, top + p.CONNECTOR_OUT) if connector == 'up' else (bottom - p.CONNECTOR_OUT, bottom)
    w = p.CONNECTOR_W / 2
    parts = [
        box(rear, p.MOTOR_Y - half, bottom, p.MOTOR_FACE_X, p.MOTOR_Y + half, top),
        rod_x(p.MOTOR_Y, shaft, p.MOTOR_BOSS_D, p.MOTOR_FACE_X,
              p.MOTOR_FACE_X + p.MOTOR_BOSS_H),
        rod_x(p.MOTOR_Y, shaft, 5.0, p.MOTOR_FACE_X, p.MOTOR_FACE_X + 24),
        box(rear, p.MOTOR_Y - w, plug_z[0], rear + p.CONNECTOR_L, p.MOTOR_Y + w, plug_z[1]),
    ]
    return Part() + parts


MID_PLANE = Plane((0, p.BOARD_W / 2, 0), z_dir=(0, 1, 0))


def outline(x0, x1, z_top) -> Part:
    """The case's cross-section from x0 to x1: OUTER_Y wide from BOTTOM_Z to z_top, square at
    the top, the bottom long edges rounded (EDGE_R) down to 45° and chamfered at 45° to the
    bottom face. The body and the front plate share it, so their edges run on."""
    r, s = p.EDGE_R, p.EDGE_R / 2 ** 0.5
    y0, z0 = p.OUTER_Y[0], p.BOTTOM_Z
    yc, zc = y0 + r, z0 + r                                     # centre of the round
    solid = box(x0, y0, z0, x1, p.OUTER_Y[1], z_top) - box(x0, y0, z0, x1, yc, zc)
    tail = Polygon((yc, zc), (yc - s, zc - s), (y0 + p.EDGE_FOOT, z0), (yc, z0))
    corner = rod_x(yc, zc, 2 * r, x0, x1) + extrude(Plane.YZ.offset(x0) * tail, amount=x1 - x0)
    corner = corner - box(x0, yc, z0, x1, yc + r, zc + r)       # keep only the outer quarter
    solid = solid + corner
    solid = solid - box(x0, p.OUTER_Y[1] - r, z0, x1, p.OUTER_Y[1], zc)
    return solid + corner.mirror(MID_PLANE)


def _corner_bosses(x0, x1, z_top) -> list[Part]:
    """Bulges outside both side walls at the top, 45° underneath so they print unsupported."""
    y_wall, y_out = p.OUTER_Y[0], p.OUTER_Y[0] - p.BOSS_OUT
    profile = Polygon((y_wall, p.BOSS_BOTTOM_Z - p.BOSS_OUT), (y_wall, z_top),
                      (y_out, z_top), (y_out, p.BOSS_BOTTOM_Z))
    low = extrude(Plane.YZ.offset(x0) * profile, dir=(1, 0, 0), amount=x1 - x0)
    return [low, low.mirror(MID_PLANE)]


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


def _insert_holes() -> list[Part]:
    holes = [rod_z(x, y, p.INSERT_D, p.LID_UNDER_Z - p.INSERT_DEPTH, p.LID_UNDER_Z + 1)
             for x, y in p.LID_SCREWS]
    holes += [rod_x(y, z, p.INSERT_D, p.MOTOR_FACE_X - p.INSERT_DEPTH, p.MOTOR_FACE_X + 1)
              for y, z in p.PLATE_SCREWS]
    return holes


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


def _bars() -> list[Part]:
    """Cross bars between the side walls, under the lid. The underside rises at 45° from each
    wall to BAR_T under the lid at mid-span: a gable that prints without support."""
    y0, y1, top = p.INNER_Y[0] - 0.01, p.INNER_Y[1] + 0.01, p.LID_UNDER_Z
    ym, low = (y0 + y1) / 2, top - p.BAR_T - (y1 - y0) / 2
    profile = Polygon((y0, top), (y1, top), (y1, low), (ym, top - p.BAR_T), (y0, low))
    return [extrude(Plane.YZ.offset(x - p.BAR_W / 2) * profile, dir=(1, 0, 0), amount=p.BAR_W)
            for x in p.BAR_XS]


def _grid(x0, x1, y0, y1, pitch, rib, ny=None):
    """Cells of a grid over [x0, x1] x [y0, y1] with ribs `rib` wide on the interior lines;
    the outer edges carry no rib. ny overrides the number of rows. Yields (a, b, c, d)."""
    nx = max(1, round((x1 - x0) / pitch))
    ny = ny or max(1, round((y1 - y0) / pitch))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
    half = rib / 2
    for i in range(nx):
        a = xs[i] if i == 0 else xs[i] + half
        b = xs[i + 1] if i == nx - 1 else xs[i + 1] - half
        for j in range(ny):
            c = ys[j] if j == 0 else ys[j] + half
            d = ys[j + 1] if j == ny - 1 else ys[j + 1] - half
            yield a, b, c, d


def _near_disc(a, b, c, d, cx, cy, r) -> bool:
    dx = max(a - cx, 0.0, cx - b)
    dy = max(c - cy, 0.0, cy - d)
    return dx * dx + dy * dy < r * r


def _near_rect(a, b, c, d, x0, x1, y0, y1, m) -> bool:
    return a < x1 + m and b > x0 - m and c < y1 + m and d > y0 - m


def _lanes():
    """Pocket lanes along x: one CENTRE_LANE_W wide on the inserts' centre line, and the rest
    of CAVITY_Y either side split so no lane is wider than MAX_LANE_W. Yields (a, b, c, d)."""
    x0, x1 = p.CAVITY_X
    c0, c1 = p.MOTOR_Y - p.CENTRE_LANE_W / 2, p.MOTOR_Y + p.CENTRE_LANE_W / 2
    yield x0, x1, c0, c1
    for y0, y1 in [(p.CAVITY_Y[0], c0 - p.WARP_RIB), (c1 + p.WARP_RIB, p.CAVITY_Y[1])]:
        ny = math.ceil((y1 - y0) / p.MAX_LANE_W)
        yield from _grid(x0, x1, y0, y1, x1 - x0, p.WARP_RIB, ny=ny)


def underside_pockets() -> list[Part]:
    """A few large pockets under the floor: lanes along x (see _lanes), ribs between them and a
    solid rim round the edge. A lane stops at a solid disc round each insert; a piece of it
    shorter than MIN_POCKET is left solid."""
    keeps = [(p.CAM_X, p.CAM_Y, p.CAM_KEEP)] + [(x, p.MOTOR_Y, p.INSERT5_KEEP) for x in p.INSERT5_X]
    pockets = []
    for a, b, c, d in _lanes():
        cuts = []                                       # x spans the inserts take out of this lane
        for x, y, r in keeps:
            dy = max(c - y, 0.0, y - d)
            if dy < r:
                h = (r * r - dy * dy) ** 0.5
                cuts.append((x - h, x + h))
        x0 = a
        for k0, k1 in sorted(cuts) + [(b, b)]:
            if min(k0, b) - x0 >= p.MIN_POCKET:
                pockets.append(box(x0, c, p.BOTTOM_Z - 1, min(k0, b), d, p.CAVITY_TOP_Z))
            x0 = max(x0, k1)
    return pockets


def lid_pockets() -> list[Part]:
    """Shallow pockets in the lid's outside face, which is the bed face when printed. Each
    pocket is dropped near a screw hole."""
    m = p.LID_POCKET_CLEAR
    screws = [(x, y, p.SCREW_D / 2 + m) for x, y in p.LID_SCREWS]
    pockets = []
    for a, b, c, d in _grid(p.WARP_EDGE, p.MOTOR_FACE_X - p.WARP_EDGE, *p.LID_CAVITY_Y,
                            p.WARP_PITCH, p.WARP_RIB):
        if any(_near_disc(a, b, c, d, x, y, r) for x, y, r in screws):
            continue
        pockets.append(box(a, c, p.LID_TOP_Z - p.LID_POCKET_D, b, d, p.LID_TOP_Z + 1))
    return pockets


def body() -> Part:
    shell = outline(-p.REAR_WALL, p.MOTOR_FACE_X, p.LID_UNDER_Z)
    for x0, x1 in p.BOSS_X:
        shell += _corner_bosses(x0, x1, p.LID_UNDER_Z)
    shell -= box(0, p.INNER_Y[0], p.FLOOR_Z, p.MOTOR_FACE_X + 1, p.INNER_Y[1], p.LID_UNDER_Z + 1)
    shell += _bars()
    cuts = _slots()
    cuts += _rear_holes() + _insert_holes()
    # Notches in the floor: the lid's fin tips sit in them and rest against their walls, so a
    # board pushed towards the motor is held by the notch, not by the fin alone.
    cuts += [box(p.BOARD_STOP_X[0] - p.CLEAR, y0 - p.CLEAR, p.FLOOR_Z - p.STOP_SOCKET_D,
                 p.BOARD_STOP_X[1] + p.CLEAR, y1 + p.CLEAR, p.FLOOR_Z + 1)
             for y0, y1 in p.BOARD_STOP_YS]
    cuts += [rod_z(p.CAM_X, p.CAM_Y, p.CAM_INSERT_D, p.BOTTOM_Z - 1,
                   p.BOTTOM_Z + p.CAM_INSERT_LEN)]
    cuts += underside_pockets()
    cuts += [rod_z(x, p.MOTOR_Y, p.INSERT5_D, p.BOTTOM_Z - 1, p.BOTTOM_Z + p.INSERT5_DEPTH)
             for x in p.INSERT5_X]
    return shell - cuts

def mount_holes(z_out: float, z_in: float) -> list[Part]:
    """M5 clearance holes at the insert positions, with a straight counterbore on the outside
    face z_out (the mount's outer face, below the housing: z_out < z_in) for the hex head."""
    yc = p.MOTOR_Y
    holes = []
    for x in p.INSERT5_X:
        holes.append(rod_z(x, yc, p.MOUNT_HOLE_D, z_out - 1, z_in + 1))
        holes.append(rod_z(x, yc, p.MOUNT_CB_D, z_out - 1, z_out + p.MOUNT_CB_DEPTH))
    return holes


def shoe() -> Part:
    """Vixen-style finder shoe: 25 mm wide against the housing, 33 mm on the outside, where the
    counterbored M5 screws go in from."""
    x0, x1 = p.SHOE_X
    yc = p.MOTOR_Y
    z_top, z_low = p.BOTTOM_Z, p.BOTTOM_Z - p.SHOE_H
    profile = Polygon((yc - p.SHOE_TOP_W / 2, z_top), (yc + p.SHOE_TOP_W / 2, z_top),
                      (yc + p.SHOE_W / 2, z_low), (yc - p.SHOE_W / 2, z_low))
    part = extrude(Plane.YZ.offset(x0) * profile, dir=(1, 0, 0), amount=x1 - x0)
    return part - mount_holes(z_low, z_top)


def slot_x(y: float, z: float, travel: float, width: float, x0: float, x1: float) -> Part:
    """Vertical slot through the plate along x: centred at (y, z), `travel` long centre-to-centre."""
    return (rod_x(y, z - travel / 2, width, x0, x1) + rod_x(y, z + travel / 2, width, x0, x1)
            + box(x0, y - width / 2, z - travel / 2, x1, y + width / 2, z + travel / 2))


def front_plate() -> Part:
    """Motor plate: the body's outline, vertical motor slots for belt tension, front vents."""
    x0, x1 = p.MOTOR_FACE_X, p.PLATE_X1
    plate = outline(x0, x1, p.LID_TOP_Z) + _corner_bosses(x0, x1, p.LID_TOP_Z)
    half = p.MOTOR_HOLE_PITCH / 2
    holes = [slot_x(p.MOTOR_Y + dy, p.SHAFT_Z + dz, p.MOTOR_SLOT_TRAVEL, p.SCREW_D, x0 - 1, x1 + 1)
             for dy in (-half, half) for dz in (-half, half)]
    # The motor's pilot boss moves with the motor, so its hole is a slot too.
    holes.append(slot_x(p.MOTOR_Y, p.SHAFT_Z, p.MOTOR_SLOT_TRAVEL, p.MOTOR_BOSS_D + 1.0, x0 - 1, x1 + 1))
    holes += [rod_x(y, z, p.SCREW_D, x0 - 1, x1 + 1) for y, z in p.PLATE_SCREWS]
    holes += [box(x0 - 1, y - p.FRONT_VENT_W / 2, p.FRONT_VENT_Z[0], x1 + 1,
                  y + p.FRONT_VENT_W / 2, p.FRONT_VENT_Z[1]) for y in p.FRONT_VENT_YS]
    return plate - holes


def lid() -> Part:
    """Closed over the driver: no openings (the current pot is set with the lid off)."""
    z0, z1 = p.LID_UNDER_Z, p.LID_TOP_Z
    x0, x1 = -p.REAR_WALL, p.MOTOR_FACE_X
    xc, yc = (x0 + x1) / 2, (p.OUTER_Y[0] + p.OUTER_Y[1]) / 2
    top = extrude(Plane.XY.offset(z0) * Pos(xc, yc)
                  * RectangleRounded(x1 - x0, p.OUTER_Y[1] - p.OUTER_Y[0], p.LID_CORNER_R),
                  amount=z1 - z0)
    for bx0, bx1 in p.BOSS_X:
        for by0, by1 in [(p.OUTER_Y[0] - p.BOSS_OUT, p.OUTER_Y[0]),
                         (p.OUTER_Y[1], p.OUTER_Y[1] + p.BOSS_OUT)]:
            top += box(bx0, by0, z0, bx1, by1, z1)
        # The boss tabs stand square outside the walls, so fill the rounded-off corner under
        # them: no notch round the screw hole.
        for by0, by1 in [(p.OUTER_Y[0], p.OUTER_Y[0] + p.LID_CORNER_R),
                         (p.OUTER_Y[1] - p.LID_CORNER_R, p.OUTER_Y[1])]:
            top += box(bx0, by0, z0, bx1, by1, z1)
    top += [box(p.BOARD_STOP_X[0], y0, p.BOARD_STOP_Z, p.BOARD_STOP_X[1], y1, z0 + 0.01)
            for y0, y1 in p.BOARD_STOP_YS]
    holes = [rod_z(x, y, p.SCREW_D, z0 - 1, z1 + 1) for x, y in p.LID_SCREWS]
    return top - holes - lid_pockets()
