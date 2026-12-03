"""Case V2 (ZWO EAF-style) printed parts in the board frame.

    eaf_body()      chamfered octagonal housing, side grip ribs, board slide slots,
                    rear J1/USB/J3 cutouts, 6 bottom M4 EAF bracket insert holes
    eaf_plate()     flush direct-coupled NEMA 17 faceplate (fixed shaft, no belt slot)
    eaf_lid()       flush chamfered top lid with board-stop fins
    eaf_bracket()   ZWO EAF-style L-bracket with M4 mounting holes + telescope slots
"""
from build123d import Circle, Part, Plane, Polygon, Pos, RectangleRounded, extrude

from case import eaf_params as p
from case.parts import board_envelope, box, rod_x, rod_z, to_world


def _oct_profile(y0, y1, z0, z1, c):
    """45-degree chamfered rectangle in YZ (ZWO EAF silhouette, prints with no overhangs > 45°)."""
    return Polygon(
        (y0 + c, z0), (y1 - c, z0),
        (y1, z0 + c), (y1, z1 - c),
        (y1 - c, z1), (y0 + c, z1),
        (y0, z1 - c), (y0, z0 + c),
    )


def _oct_prism(x0, x1, z0=p.BOTTOM_Z, z1=p.LID_TOP_Z) -> Part:
    return extrude(Plane.YZ.offset(x0) * _oct_profile(p.OUTER_Y[0], p.OUTER_Y[1], z0, z1, p.CHAMFER),
                   amount=x1 - x0)


def _rounded_x(y, z, w, h, r, x0, x1) -> Part:
    return extrude(Plane.YZ.offset(x0) * Pos(y, z) * RectangleRounded(w, h, r), amount=x1 - x0)


def eaf_motor_envelope(length: float = p.MOTOR_MAX_L) -> Part:
    """Fixed direct-coupled NEMA 17 envelope (connector facing up)."""
    rear = p.MOTOR_FACE_X - length
    half = p.MOTOR_SQUARE / 2
    bottom, top = p.MOTOR_BOTTOM_Z, p.MOTOR_BOTTOM_Z + p.MOTOR_SQUARE
    w = p.CONNECTOR_W / 2
    return Part() + [
        box(rear, p.MOTOR_Y - half, bottom, p.MOTOR_FACE_X, p.MOTOR_Y + half, top),
        rod_x(p.MOTOR_Y, p.SHAFT_Z, p.MOTOR_BOSS_D, p.MOTOR_FACE_X,
              p.MOTOR_FACE_X + p.MOTOR_BOSS_H),
        rod_x(p.MOTOR_Y, p.SHAFT_Z, 5.0, p.MOTOR_FACE_X, p.MOTOR_FACE_X + 24.0),
        box(rear, p.MOTOR_Y - w, top, rear + p.CONNECTOR_L, p.MOTOR_Y + w, top + p.CONNECTOR_OUT),
    ]


def eaf_body() -> Part:
    """Chamfered EAF-style body with board slots, rear cutouts, side ribs and bottom M4 inserts."""
    # Outer shell up to LID_UNDER_Z (keep top square at LID_UNDER_Z so lid completes the top chamfer)
    shell = _oct_prism(-p.REAR_WALL, p.MOTOR_FACE_X, p.BOTTOM_Z, p.LID_TOP_Z)
    shell = shell - box(-p.REAR_WALL - 1, p.OUTER_Y[0] - 1, p.LID_UNDER_Z,
                        p.MOTOR_FACE_X + 1, p.OUTER_Y[1] + 1, p.LID_TOP_Z + 1)

    # Interior cavity (above floor, between INNER_Y) + board slide slots along y
    cuts = [
        box(0, p.INNER_Y[0], p.FLOOR_Z, p.MOTOR_FACE_X + 1, p.INNER_Y[1], p.LID_UNDER_Z + 1),
        box(0, p.SLOT_Y[0], p.SLOT_Z[0], p.MOTOR_FACE_X + 1, p.SLOT_Y[1], p.SLOT_Z[1]),
        # Floor sockets for the lid's board-stop fins
        *[box(p.BOARD_STOP_X[0] - p.CLEAR, y0 - p.CLEAR, p.FLOOR_Z - p.STOP_SOCKET_D,
              p.BOARD_STOP_X[1] + p.CLEAR, y1 + p.CLEAR, p.FLOOR_Z + 1)
          for y0, y1 in p.BOARD_STOP_YS],
    ]

    # Rear wall cutouts (exact same PCB coordinates as V1)
    cuts += [
        _rounded_x(p.USB_Y, p.USB_Z, *p.USB_HOLE, -p.REAR_WALL - 1, 1),
        _rounded_x(p.USB_Y, p.USB_Z, *p.USB_RECESS, -p.REAR_WALL - 1, -p.REAR_WALL + 1.0),
        box(-p.REAR_WALL - 1, p.J1_CUT_Y[0], p.J1_CUT_Z[0], 1, p.J1_CUT_Y[1], p.J1_CUT_Z[1]),
        rod_x(p.J3_Y, p.J3_Z, p.J3_HOLE_D, -p.REAR_WALL - 1, 1),
    ]

    # Decorative ZWO EAF-style horizontal side grooves (45° V-chamfered slots, no support needed)
    for zc in p.RIB_ZS:
        for side_y in (p.OUTER_Y[0], p.OUTER_Y[1]):
            inward = p.RIB_DEPTH if side_y == p.OUTER_Y[0] else -p.RIB_DEPTH
            tri = Polygon((side_y, zc - p.RIB_W / 2),
                          (side_y + inward, zc),
                          (side_y, zc + p.RIB_W / 2))
            cuts.append(extrude(Plane.YZ.offset(p.RIB_X[0]) * tri, amount=p.RIB_X[1] - p.RIB_X[0]))

    # Internal corner pillars for lid & front plate M3 inserts (clear of PCB & motor)
    pillars = []
    for sx, sy in p.LID_SCREWS:
        pillars.append(box(sx - 4.0, sy - 4.0, p.LID_UNDER_Z - 10.0,
                           sx + 4.0, sy + 4.0, p.LID_UNDER_Z))
    for py, pz in p.PLATE_SCREWS:
        pillars.append(box(p.MOTOR_FACE_X - 8.0, py - 4.0, pz - 4.0,
                           p.MOTOR_FACE_X, py + 4.0, pz + 4.0))
    # Keep pillars trimmed to outer shell
    outer_clip = _oct_prism(-p.REAR_WALL, p.MOTOR_FACE_X, p.BOTTOM_Z, p.LID_TOP_Z)
    body = shell - Part() - cuts
    body = body + (Part() + pillars & outer_clip)
    # Re-clear motor & board interior where pillars might overlap
    body = body - box(0, p.INNER_Y[0], p.FLOOR_Z, p.BOARD_L, p.INNER_Y[1], 24.0)
    body = body - box(p.MOTOR_REAR_X, p.MOTOR_Y - p.MOTOR_SQUARE / 2 - p.CLEAR, p.MOTOR_BOTTOM_Z,
                      p.MOTOR_FACE_X + 1, p.MOTOR_Y + p.MOTOR_SQUARE / 2 + p.CLEAR,
                      p.MOTOR_BOTTOM_Z + p.MOTOR_SQUARE + p.CLEAR)

    # M3 insert holes for lid (top) and front plate (front)
    holes = [rod_z(sx, sy, p.INSERT_D, p.LID_UNDER_Z - p.INSERT_DEPTH, p.LID_UNDER_Z + 1)
             for sx, sy in p.LID_SCREWS]
    holes += [rod_x(py, pz, p.INSERT_D, p.MOTOR_FACE_X - p.INSERT_DEPTH, p.MOTOR_FACE_X + 1)
              for py, pz in p.PLATE_SCREWS]

    # ZWO EAF-compatible bottom M4 heat-set insert holes
    for mx in p.EAF_M4_XS:
        for my in p.EAF_M4_YS:
            holes.append(rod_z(mx, my, p.M4_INSERT_D,
                               p.BOTTOM_Z - 1, p.BOTTOM_Z + p.M4_INSERT_DEPTH))

    return body - (Part() + holes)


def eaf_plate() -> Part:
    """Flush front faceplate for direct-coupled NEMA 17."""
    plate = _oct_prism(p.MOTOR_FACE_X, p.PLATE_X1, p.BOTTOM_Z, p.LID_TOP_Z)
    half = p.MOTOR_HOLE_PITCH / 2
    holes = [
        rod_x(p.MOTOR_Y, p.SHAFT_Z, p.MOTOR_BOSS_D + 0.6, p.MOTOR_FACE_X - 1, p.PLATE_X1 + 1),
    ]
    for dy in (-half, half):
        for dz in (-half, half):
            holes.append(rod_x(p.MOTOR_Y + dy, p.SHAFT_Z + dz, p.SCREW_D,
                               p.MOTOR_FACE_X - 1, p.PLATE_X1 + 1))
            holes.append(rod_x(p.MOTOR_Y + dy, p.SHAFT_Z + dz, 6.2,
                               p.PLATE_X1 - 2.2, p.PLATE_X1 + 1))
    for py, pz in p.PLATE_SCREWS:
        holes.append(rod_x(py, pz, p.SCREW_D, p.MOTOR_FACE_X - 1, p.PLATE_X1 + 1))
        holes.append(rod_x(py, pz, 6.2, p.PLATE_X1 - 2.2, p.PLATE_X1 + 1))
    return plate - (Part() + holes)


def eaf_lid() -> Part:
    """Chamfered top lid completing the octagonal silhouette, with board-stop fins."""
    lid = _oct_prism(-p.REAR_WALL, p.MOTOR_FACE_X, p.BOTTOM_Z, p.LID_TOP_Z)
    lid = lid - box(-p.REAR_WALL - 1, p.OUTER_Y[0] - 1, p.BOTTOM_Z - 1,
                    p.MOTOR_FACE_X + 1, p.OUTER_Y[1] + 1, p.LID_UNDER_Z)
    # Board-stop fins reaching down into floor sockets
    fins = [box(p.BOARD_STOP_X[0], y0, p.BOARD_STOP_Z,
                p.BOARD_STOP_X[1], y1, p.LID_UNDER_Z + 0.5)
            for y0, y1 in p.BOARD_STOP_YS]
    lid = lid + (Part() + fins)
    holes = [rod_z(sx, sy, p.SCREW_D, p.LID_UNDER_Z - 1, p.LID_TOP_Z + 1)
             for sx, sy in p.LID_SCREWS]
    return lid - (Part() + holes)


def eaf_bracket() -> Part:
    """Printable ZWO EAF-style L-bracket bolting to the bottom M4 inserts."""
    y0 = p.MOTOR_Y - p.BRACKET_W / 2
    y1 = p.MOTOR_Y + p.BRACKET_W / 2
    x0, x1 = p.BRACKET_BASE_X
    t = p.BRACKET_T
    # Horizontal flange under BOTTOM_Z + vertical telescope-mounting flange at the front
    horiz = box(x0, y0, p.BOTTOM_Z - t, x1, y1, p.BOTTOM_Z)
    vert = box(x1 - t, y0, p.BOTTOM_Z - p.BRACKET_DROP_Z, x1, y1, p.BOTTOM_Z)
    # Side stiffening gussets
    gussets = []
    for gy0, gy1 in ((y0, y0 + 4.0), (y1 - 4.0, y1)):
        tri = Polygon((x1 - t, p.BOTTOM_Z - t), (x1 - t - 14.0, p.BOTTOM_Z - t),
                      (x1 - t, p.BOTTOM_Z - t - 14.0))
        gussets.append(extrude(Plane.XZ.offset(-gy1) * tri, amount=gy1 - gy0))
    bracket = horiz + vert

    # M4 clearance holes matching the front two pairs of case M4 inserts (x = 75, 105)
    holes = []
    for mx in p.EAF_M4_XS[1:]:
        for my in p.EAF_M4_YS:
            holes.append(rod_z(mx, my, p.M4_CLEAR_D, p.BOTTOM_Z - t - 1, p.BOTTOM_Z + 1))

    # Slotted M4 mounting slots on the vertical flange (spanning 22..36 mm pitch)
    s_lo, s_hi = p.BRACKET_SLOT_PITCH
    slot_len = (s_hi - s_lo) / 2 + p.M4_CLEAR_D
    slot_y_mid = (s_lo + s_hi) / 4
    z_slot = p.BOTTOM_Z - p.BRACKET_DROP_Z + 14.0
    for sign in (-1, 1):
        holes.append(_rounded_x(p.MOTOR_Y + sign * slot_y_mid, z_slot,
                                slot_len, p.M4_CLEAR_D, p.M4_CLEAR_D / 2 - 0.1,
                                x1 - t - 1, x1 + 1))
    return bracket - (Part() + holes)
