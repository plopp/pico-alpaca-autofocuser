"""Case V3 (compact servo housing) printed parts, in the board frame.

    v3_body()    floor, thick finned side walls with the board slots, rear wall with the jacks,
                 rising to a rear cap as thick as the front plate
    v3_plate()   front flange: motor mount, focuser interface (2 x M4), board stop
    v3_lid()     top cover between the rear cap and the front plate, screwed to both along x
"""
from build123d import (Circle, Part, Plane, Polygon, Pos, RectangleRounded, RegularPolygon,
                       Rot, extrude)

from case import v3_params as p
from case.parts import _rear_holes, _slots, box, rod_x, rod_z


def _chamfered(a0, a1, b0, b1, c):
    return Polygon((a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c),
                   (a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c), align=None)


def _prism_x(x0, x1, inset=0.0) -> Part:
    """The long octagon: the case's cross-section, shrunk by inset."""
    profile = _chamfered(p.OUTER_Y[0] + inset, p.OUTER_Y[1] - inset,
                         p.BOTTOM_Z + inset, p.LID_TOP_Z - inset, p.CHAMFER)
    return extrude(Plane.YZ.offset(x0) * profile, dir=(1, 0, 0), amount=x1 - x0)


def envelope() -> Part:
    """The whole case as one faceted block, end faces and corners chamfered."""
    x0, x1 = -p.REAR_WALL, p.PLATE_X1
    side = _chamfered(x0, x1, p.BOTTOM_Z, p.LID_TOP_Z, p.END_CHAMFER)
    plan = _chamfered(x0, x1, p.OUTER_Y[0], p.OUTER_Y[1], p.END_CHAMFER)
    solid = _prism_x(x0, x1)
    solid &= extrude(Plane.XZ * side, dir=(0, 1, 0), amount=100, both=True)
    solid &= extrude(Plane.XY * plan, dir=(0, 0, 1), amount=100, both=True)
    return solid


def _shadow_grooves() -> list[Part]:
    return [box(x, p.OUTER_Y[0] - 1, p.BOTTOM_Z - 1, x + p.SHADOW_W, p.OUTER_Y[1] + 1,
                p.LID_TOP_Z + 1) - _prism_x(x - 1, x + p.SHADOW_W + 1, p.SHADOW_D)
            for x in p.SHADOW_XS]


def _level_grooves() -> list[Part]:
    """The shadow gaps along the sides and rear face; they end in the front plate's seam."""
    return [box(-p.REAR_WALL - 1, p.OUTER_Y[0] - 1, z, p.MOTOR_FACE_X, p.OUTER_Y[1] + 1, z + p.SHADOW_W)
            - box(-p.REAR_WALL + p.SHADOW_D, p.OUTER_Y[0] + p.SHADOW_D, z - 1,
                  p.MOTOR_FACE_X + 1, p.OUTER_Y[1] - p.SHADOW_D, z + p.SHADOW_W + 1)
            for z in p.SHADOW_ZS]


def _end_rib(x, z, tip, h) -> Part:
    """A trapezoid bar along y between the screw columns, standing out of the face at x towards -x
    (a rib), or cut into it (a groove); the base is overshot by 0.2 so booleans overlap."""
    w, e = tip / 2, 0.2
    profile = Polygon((x + e, z - w - h - e), (x - h, z - w), (x - h, z + w),
                      (x + e, z + w + h + e), align=None)
    y0, y1 = p.END_RIB_Y
    return extrude(Plane.XZ * profile, dir=(0, 1, 0), amount=y1 - y0).moved(Pos(0, y0, 0))


def _side_rib(y, w, h) -> Part:
    """A bar along z standing out of the plate's rear face towards -x (a rib), or cut into the
    body's front face (a groove); the base is overshot by 0.2 so booleans overlap."""
    x, e, c, z0, z1 = p.MOTOR_FACE_X, 0.2, p.SIDE_RIB_C, *p.SIDE_RIB_ZS
    profile = Polygon((x + e, y - w / 2), (x - h + c, y - w / 2), (x - h, y - w / 2 + c),
                      (x - h, y + w / 2 - c), (x - h + c, y + w / 2), (x + e, y + w / 2), align=None)
    return extrude(Plane.XY.offset(z0) * profile, dir=(0, 0, 1), amount=z1 - z0)


def _rib(x, z) -> Part:
    return _end_rib(x, z, p.END_RIB_TIP, p.END_RIB_H)


def _groove(x, z) -> Part:
    return _end_rib(x, z, p.END_GROOVE_TIP, p.END_GROOVE_D)


def _end_grooves() -> list[Part]:
    """Where the plate's ribs and the lid's rear rib go (they all lie in the body and lid)."""
    return ([_groove(p.MOTOR_FACE_X, p.LID_RIB_Z), _groove(p.MOTOR_FACE_X, p.FLOOR_RIB_Z),
             _groove(p.REAR_CAP_X1, p.LID_RIB_Z)]
            + [_side_rib(y, p.SIDE_GROOVE_W, p.SIDE_GROOVE_D) for y in p.SIDE_RIB_YS])


def _side_fins() -> list[Part]:
    cuts = []
    for zc in p.FIN_ZS:
        for wall, inward in ((p.OUTER_Y[0], 1), (p.OUTER_Y[1], -1)):
            out, deep = wall - inward * 0.1, wall + inward * p.FIN_D
            profile = Polygon((out, zc - p.FIN_W / 2 - 0.1), (wall, zc - p.FIN_W / 2),
                              (deep, zc - p.FIN_FLOOR_W / 2), (deep, zc + p.FIN_FLOOR_W / 2),
                              (wall, zc + p.FIN_W / 2), (out, zc + p.FIN_W / 2 + 0.1),
                              align=None)
            cuts.append(extrude(Plane.YZ.offset(p.FIN_X[0]) * profile, dir=(1, 0, 0),
                                amount=p.FIN_X[1] - p.FIN_X[0]))
    return cuts


def _lid_fins() -> list[Part]:
    length = p.FIN_X[1] - p.FIN_X[0] - 8
    return [extrude(Plane.XY.offset(p.LID_TOP_Z - p.FIN_D) * Pos(sum(p.FIN_X) / 2, y)
                    * RectangleRounded(length, 2.0, 0.9), dir=(0, 0, 1), amount=p.FIN_D + 1)
            for y in p.LID_FIN_YS]


def _rear_grill() -> list[Part]:
    """The only ventilation: upright slots through the rear wall, just below the lid."""
    z0, z1 = p.GRILL_Z
    slot = RectangleRounded(p.GRILL_W, z1 - z0, p.GRILL_W / 2 - 0.01)
    return [extrude(Plane.YZ.offset(-p.REAR_WALL - 1) * Pos(y, (z0 + z1) / 2) * slot,
                    dir=(1, 0, 0), amount=p.REAR_WALL + 1.5)
            for y in p.GRILL_YS]


def surface_cuts() -> list[Part]:
    """Every groove, fin and vent. Inserts must keep INSERT_WALL away from all of them."""
    return (_shadow_grooves() + _level_grooves() + _side_fins() + _lid_fins()
            + _rear_grill() + _end_grooves())


def _corner_boss(x0, x1, z_low) -> list[Part]:
    """Inward bulges at the top of both side walls, from z_low up, 45 degrees underneath."""
    top, reach = p.LID_UNDER_Z, p.LID_BOSS_OUT_Y - p.INNER_Y[0]
    bosses = []
    for wall, face in ((p.INNER_Y[0], p.LID_BOSS_OUT_Y),
                       (p.INNER_Y[1], p.BOARD_W - p.LID_BOSS_OUT_Y)):
        back = wall - 0.1 if face > wall else wall + 0.1
        profile = Polygon((back, z_low - reach), (back, top), (face, top), (face, z_low),
                          align=None)
        bosses.append(extrude(Plane.YZ.offset(x0) * profile, dir=(1, 0, 0), amount=x1 - x0))
    return bosses


def _screw_bosses() -> list[Part]:
    """Material round the M3 inserts behind the top plate screws."""
    top_screw = max(z for _, z in p.PLATE_SCREWS)
    return _corner_boss(p.MOTOR_FACE_X - p.PLATE_BOSS_L, p.MOTOR_FACE_X, top_screw - p.BOSS_HALF)


def _rear_cap() -> Part:
    """The top of the rear end, from the rear face to the lid's rear seam, 45 degrees underneath."""
    t = p.REAR_CAP_X1
    profile = Polygon((-p.REAR_WALL, p.LID_UNDER_Z - t - 0.1), (0, p.LID_UNDER_Z - t),
                      (t, p.LID_UNDER_Z), (t, p.LID_TOP_Z), (-p.REAR_WALL, p.LID_TOP_Z),
                      align=None)
    return extrude(Plane.XZ * profile, dir=(0, 1, 0), amount=100, both=True)


def _counterbore() -> Part:
    """Flat-bottomed head recess with its mouth at z = 0 (with 0.5 overshoot)."""
    return rod_z(0, 0, p.CB_D, -p.CB_DEPTH, 0.5)


def _screw(length) -> Part:
    """DIN 912 M3 seated in a counterbore whose mouth is at z = 0, shank towards -z."""
    seat = -p.CB_DEPTH
    top = seat + p.HEAD_H
    screw = rod_z(0, 0, p.HEAD_D, seat, top) + rod_z(0, 0, 3.0, seat - length, seat)
    socket = RegularPolygon(p.HEX_AF / 2, 6, major_radius=False)
    return screw - extrude(Plane.XY.offset(top - p.HEX_DEPTH) * socket, dir=(0, 0, 1), amount=3)


def _on_front(shape, y, z) -> Part:
    return Pos(p.PLATE_X1, y, z) * Rot(0, 90, 0) * shape


def _on_rear(shape, y, z) -> Part:
    return Pos(-p.REAR_WALL, y, z) * Rot(0, -90, 0) * shape


def _motor_screw_positions():
    half = p.MOTOR_HOLE_PITCH / 2
    return [(p.MID_Y + dy, p.SHAFT_Z + dz) for dy in (-half, half) for dz in (-half, half)]


def v3_screws() -> list[Part]:
    """The 12 black screws (bought, not printed): motor, front plate to body, lid front, lid rear."""
    motor = [_on_front(_screw(p.MOTOR_SCREW_L), y, z) for y, z in _motor_screw_positions()]
    body = [_on_front(_screw(p.BODY_SCREW_L), y, z) for y, z in p.PLATE_SCREWS]
    front = [_on_front(_screw(p.LID_SCREW_L), y, z) for y, z in p.LID_SCREWS]
    rear = [_on_rear(_screw(p.LID_SCREW_L), y, z) for y, z in p.LID_SCREWS]
    return motor + body + front + rear


def rod_y(x, z, d, y0, y1) -> Part:
    """Cylinder along y."""
    return extrude(Plane.XZ * Pos(x, z) * Circle(d / 2), dir=(0, 1, 0), amount=y1 - y0).moved(
        Pos(0, y0, 0))


def _side_bosses() -> list[Part]:
    """Inward pads behind the side-face accessory inserts, 45 degrees underneath."""
    reach = p.ACC_BOSS_Y - p.INNER_Y[0]
    low, high = p.SIDE_Z - p.ACC_BOSS_H / 2, p.SIDE_Z + p.ACC_BOSS_H / 2
    bosses = []
    for x in p.ACC_XS:
        for wall, face in ((p.INNER_Y[0], p.ACC_BOSS_Y), (p.INNER_Y[1], p.BOARD_W - p.ACC_BOSS_Y)):
            back = wall - 0.1 if face > wall else wall + 0.1
            profile = Polygon((back, low - reach), (back, high), (face, high), (face, low),
                              align=None)
            bosses.append(extrude(Plane.YZ.offset(x - p.ACC_BOSS_L / 2) * profile, dir=(1, 0, 0),
                                  amount=p.ACC_BOSS_L))
    return bosses


def _accessory_inserts() -> list[Part]:
    """M5 insert holes in the bottom and side faces (the top ones are in the lid). The side ones
    run through the wall; the bottom ones stop under a skin that keeps screws off the board."""
    d, deep = p.ACC_INSERT_D, p.ACC_HOLE_DEPTH + 1
    holes = []
    for x in p.ACC_XS:
        holes.append(rod_z(x, p.MID_Y, d, p.BOTTOM_Z - 1, p.BOTTOM_Z + p.ACC_BOTTOM_DEPTH))
        holes.append(rod_y(x, p.SIDE_Z, d, p.OUTER_Y[0] - 1, p.OUTER_Y[0] + deep))
        holes.append(rod_y(x, p.SIDE_Z, d, p.OUTER_Y[1] - deep, p.OUTER_Y[1] + 1))
    return holes


def v3_body() -> Part:
    body = box(-p.REAR_WALL, p.OUTER_Y[0], p.BOTTOM_Z, p.MOTOR_FACE_X, p.OUTER_Y[1], p.LID_UNDER_Z)
    body -= box(0, p.INNER_Y[0], p.FLOOR_Z, p.MOTOR_FACE_X + 1, p.INNER_Y[1], p.LID_UNDER_Z + 1)
    body = envelope() & (body + _rear_cap())
    body -= Part() + _slots()
    body += Part() + _screw_bosses() + _side_bosses()
    cuts = _rear_holes() + _rear_grill() + _shadow_grooves() + _level_grooves()
    cuts += _side_fins() + _accessory_inserts()
    cuts += [rod_x(y, z, p.INSERT_D, p.MOTOR_FACE_X - p.M3_HOLE_DEPTH, p.MOTOR_FACE_X + 1)
             for y, z in p.PLATE_SCREWS]
    cuts += [_groove(p.MOTOR_FACE_X, p.FLOOR_RIB_Z), _groove(p.REAR_CAP_X1, p.LID_RIB_Z)]
    cuts += [_side_rib(y, p.SIDE_GROOVE_W, p.SIDE_GROOVE_D) for y in p.SIDE_RIB_YS]
    cuts += [box(p.REAR_CAP_X1, y - p.GROOVE_W / 2, p.LID_UNDER_Z - p.GROOVE_D,
                 p.MOTOR_FACE_X + 1, y + p.GROOVE_W / 2, p.LID_UNDER_Z + 0.01)
             for y in p.GROOVE_YS]
    for y, z in p.LID_SCREWS:
        cuts.append(rod_x(y, z, p.SCREW_D, -p.REAR_WALL - 1, p.REAR_CAP_X1 + 1))
        cuts.append(_on_rear(_counterbore(), y, z))
    return body - (Part() + cuts)


def v3_plate() -> Part:
    x0, x1 = p.MOTOR_FACE_X, p.PLATE_X1
    plate = envelope() & box(x0, p.OUTER_Y[0], p.BOTTOM_Z, x1, p.OUTER_Y[1], p.LID_TOP_Z)
    cuts = [rod_x(p.MID_Y, p.SHAFT_Z, p.MOTOR_BOSS_D + 0.6, x0 - 1, x1 + 1),
            rod_x(p.MID_Y, p.SHAFT_Z, p.RING_OD, x1 - p.RING_DEPTH, x1 + 1)
            - rod_x(p.MID_Y, p.SHAFT_Z, p.RING_ID, x1 - p.RING_DEPTH - 1, x1 + 2)]
    for y, z in _motor_screw_positions() + p.PLATE_SCREWS + p.LID_SCREWS:
        cuts.append(rod_x(y, z, p.SCREW_D, x0 - 1, x1 + 1))
        cuts.append(_on_front(_counterbore(), y, z))
    # through the plate: it is thinner than M4_HOLE_DEPTH
    cuts += [rod_x(y, p.MOUNT_Z, p.M4_INSERT_D, x0 - 1, x1 + 1)
             for y in p.MOUNT_YS]
    plate += Part() + [_rib(x0, p.LID_RIB_Z), _rib(x0, p.FLOOR_RIB_Z)]
    plate += Part() + [_side_rib(y, p.SIDE_RIB_W, p.SIDE_RIB_H) for y in p.SIDE_RIB_YS]
    return plate - (Part() + cuts)


def _tongue(y) -> Part:
    """The rib under one long edge of the lid, tip chamfered."""
    w, c, z0 = p.TONGUE_W / 2, p.TONGUE_TIP, p.LID_UNDER_Z - p.TONGUE_H
    profile = Polygon((y - w, p.LID_UNDER_Z + 0.1), (y - w, z0 + c), (y - w + c, z0),
                      (y + w - c, z0), (y + w, z0 + c), (y + w, p.LID_UNDER_Z + 0.1), align=None)
    return extrude(Plane.YZ.offset(p.LID_X0) * profile, dir=(1, 0, 0),
                   amount=p.MOTOR_FACE_X - p.LID_X0)


def v3_lid() -> Part:
    lid = envelope() & box(p.LID_X0, p.OUTER_Y[0], p.LID_UNDER_Z,
                           p.MOTOR_FACE_X, p.OUTER_Y[1], p.LID_TOP_Z)
    lid += Part() + [_tongue(y) for y in p.GROOVE_YS] + [_rib(p.LID_X0, p.LID_RIB_Z)]
    cuts = _shadow_grooves() + [_groove(p.MOTOR_FACE_X, p.LID_RIB_Z)]
    cuts += _lid_fins()
    for y, z in p.LID_SCREWS:      # blind M3 inserts in both end faces, along the layers
        cuts.append(rod_x(y, z, p.INSERT_D, p.MOTOR_FACE_X - p.M3_HOLE_DEPTH, p.MOTOR_FACE_X + 1))
        cuts.append(rod_x(y, z, p.INSERT_D, p.LID_X0 - 1, p.LID_X0 + p.M3_HOLE_DEPTH))
    cuts += [rod_z(x, p.MID_Y, p.ACC_INSERT_D, p.LID_TOP_Z - p.ACC_HOLE_DEPTH, p.LID_TOP_Z + 1)
             for x in p.ACC_XS]
    return lid - (Part() + cuts)


def v3_motor_envelope(length: float = p.MOTOR_MAX_L) -> Part:
    """NEMA 17 on the front plate, connector and plug facing down at its rear end."""
    rear, front = p.MOTOR_FACE_X - length, p.MOTOR_FACE_X
    half, w = p.MOTOR_SQUARE / 2, p.CONNECTOR_W / 2
    return Part() + [
        box(rear, p.MID_Y - half, p.MOTOR_BOTTOM_Z, front, p.MID_Y + half,
            p.MOTOR_BOTTOM_Z + p.MOTOR_SQUARE),
        rod_x(p.MID_Y, p.SHAFT_Z, p.MOTOR_BOSS_D, front, front + p.MOTOR_BOSS_H),
        rod_x(p.MID_Y, p.SHAFT_Z, p.SHAFT_D, front, front + p.SHAFT_L),
        box(rear, p.MID_Y - w, p.MOTOR_BOTTOM_Z - p.CONNECTOR_OUT,
            rear + p.CONNECTOR_L, p.MID_Y + w, p.MOTOR_BOTTOM_Z),
    ]
