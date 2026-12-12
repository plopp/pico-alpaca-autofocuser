"""Fit, clearance and mounting-interface checks for Case V3 (compact servo housing)."""
import pytest

pytest.importorskip('build123d')

from build123d import Pos, Rot

from case import v3_params as p
from case.parts import board_envelope, box, rod_x, rod_z
from case.v3_mounts import (CB_DEPTH, FACES, FOOT_H, MOUNTS, SCREW_LENGTHS, SHOE_BASE,
                            finder_shoe, place, shoe_foot)
from case.v3_parts import (envelope, rod_y, surface_cuts, v3_body, v3_lid, v3_motor_envelope,
                           v3_plate, v3_screws)

PRINTED = ('body', 'plate', 'lid')


@pytest.fixture(scope='module')
def parts():
    return {'body': v3_body(), 'plate': v3_plate(), 'lid': v3_lid(), 'board': board_envelope()}


def _vol(shape):
    return shape.volume if shape else 0.0


def test_printed_parts_are_single_valid_solids(parts):
    for name in PRINTED:
        assert parts[name].is_valid, name
        assert len(parts[name].solids()) == 1, name


def test_printed_parts_do_not_overlap_each_other(parts):
    for a, b in (('body', 'plate'), ('body', 'lid'), ('plate', 'lid')):
        assert _vol(parts[a] & parts[b]) < 0.5, (a, b)


def test_mounting_interface():
    assert p.SHAFT_Z - p.MOUNT_Z == pytest.approx(33.5)
    assert p.MOUNT_YS[1] - p.MOUNT_YS[0] == pytest.approx(18.0)
    assert sum(p.MOUNT_YS) / 2 == pytest.approx(p.MID_Y)


def test_front_m4_insert_holes_run_through_the_plate(parts):
    for y in p.MOUNT_YS:
        hole = rod_x(y, p.MOUNT_Z, 5.0, p.MOTOR_FACE_X, p.PLATE_X1)
        assert _vol(parts['plate'] & hole) < 0.1


@pytest.mark.parametrize('length', [34.0, 40.0, 48.0])
def test_motor_clears_case_and_board(parts, length):
    motor = v3_motor_envelope(length)
    for name in PRINTED + ('board',):
        assert _vol(parts[name] & motor) < 0.5, name


def test_motor_and_plate_lower_into_the_open_body(parts):
    for length in (34.0, 48.0):
        for lift in range(2, 62, 4):
            moved = Pos(0, 0, lift) * v3_motor_envelope(length)
            assert _vol(parts['body'] & moved) < 0.5, (length, lift)
            assert _vol(parts['board'] & moved) < 0.5, (length, lift)


def test_board_slides_in_from_the_front(parts):
    for dx in (0, 1, 5, 15, 30, 45, 60, 75):
        assert _vol(parts['body'] & (Pos(dx, 0, 0) * parts['board'])) < 0.5, dx


def test_plate_and_lid_clear_the_board(parts):
    for name in ('plate', 'lid'):
        assert _vol(parts[name] & parts['board']) < 0.5, name


def test_rear_jacks_are_open(parts):
    for y, z in ((p.MID_Y + 4.2, 5.0), (40.5, 2.5), (13.39, 13.3)):    # J1, J3, USB
        assert _vol(parts['body'] & box(-p.REAR_WALL, y - 1, z - 1, 0, y + 1, z + 1)) < 0.1


def test_overall_size(parts):
    bb = (parts['body'] + parts['plate'] + parts['lid']).bounding_box()
    assert bb.size.X == pytest.approx(90.3, abs=0.1)
    assert bb.size.Y == pytest.approx(61.0, abs=0.1)
    assert bb.size.Z == pytest.approx(93.0, abs=0.1)


def test_screw_counterbores_stay_clear_of_chamfers_and_grooves():
    r = p.CB_D / 2
    for y, z in p.PLATE_SCREWS + p.LID_SCREWS:      # front face and rear face
        assert min(y - p.OUTER_Y[0], p.OUTER_Y[1] - y) - r >= p.END_CHAMFER
        assert min(z - p.BOTTOM_Z, p.LID_TOP_Z - z) - r >= p.END_CHAMFER
    for _, z in p.LID_SCREWS:                       # the level gap across the rear face
        for groove in p.SHADOW_ZS:
            assert z + r <= groove or z - r >= groove + p.SHADOW_W


def test_m3_screws_end_in_the_insert_well_clear_of_the_hole_floor():
    """A screw tip on the hole floor jacks the insert out and splits the layers under it."""
    plate_left = p.PLATE_T - p.CB_DEPTH            # front plate and rear cap: both 8 thick
    assert p.REAR_CAP_X1 + p.REAR_WALL == pytest.approx(p.PLATE_T)
    for length, gap in ((p.BODY_SCREW_L, 0.0), (p.LID_SCREW_L, 0.0), (p.LID_SCREW_L, p.LID_FIT)):
        reach = length - plate_left - gap          # past the insert's mouth
        assert p.INSERT_DEPTH - 1.5 <= reach <= p.INSERT_DEPTH + 0.1
        assert p.M3_HOLE_DEPTH - reach >= 2.0


def test_no_screw_pulls_across_the_layers_of_the_body_or_lid():
    """Body and lid print flat (layers in xy): every insert in them that holds a screw runs along x."""
    for screw in v3_screws():
        bb = screw.bounding_box()
        assert bb.size.Z <= p.HEAD_D + 0.01      # lying along x


def test_lid_slides_in_under_the_ribs_and_the_plate_follows(parts):
    """The end ribs stop a straight drop: the lid goes in a little forward, slides back so its
    rear rib enters the cap's groove, then the plate (with its ribs) slides on from the front."""
    reach = p.END_GROOVE_D + 0.5
    lid, body, plate = parts['lid'], parts['body'], parts['plate']
    for slide in (reach, reach / 2, 0.0):          # forward of home, back to home
        moved = Pos(slide, 0, 0) * lid
        assert _vol(body & moved) < 0.01, slide
    for lift in (0.5, 3.0, 10.0):                  # lowered with the rib clear of the cap's groove
        assert _vol(body & (Pos(reach, 0, lift) * lid)) < 0.01, lift
    assert _vol(body & (Pos(0, 0, 3.0) * lid)) > 1.0       # not straight down: the rib is in the way
    for slide in (reach, reach / 2, 0.0):
        moved = Pos(slide, 0, 0) * plate
        assert _vol(moved & lid) < 0.01 and _vol(moved & body) < 0.01, slide


def test_end_ribs_sit_in_their_grooves_with_play(parts):
    assert p.END_GROOVE_TIP - p.END_RIB_TIP >= 0.4 - 1e-9 and p.END_GROOVE_D - p.END_RIB_H >= 0.2 - 1e-9
    lid, body, plate = parts['lid'], parts['body'], parts['plate']
    y = p.MID_Y
    for z, groove_part in ((p.LID_RIB_Z, lid), (p.FLOOR_RIB_Z, body)):
        rib = box(p.MOTOR_FACE_X - p.END_RIB_H + 0.2, y - 5, z - 0.5, p.MOTOR_FACE_X - 0.05, y + 5, z + 0.5)
        assert _vol(plate & rib) == pytest.approx(rib.volume, rel=1e-4)
        assert _vol(groove_part & rib) < 0.01
        for dz in (-1.0, 1.0):                       # the rib holds the plate in z
            assert _vol(groove_part & (Pos(0, 0, dz) * plate)) > 0.5
    rib = box(p.LID_X0 - p.END_RIB_H + 0.2, y - 5, p.LID_RIB_Z - 0.5, p.LID_X0 - 0.05, y + 5,
              p.LID_RIB_Z + 0.5)
    assert _vol(lid & rib) == pytest.approx(rib.volume, rel=1e-4)
    assert _vol(body & rib) < 0.01
    for dz in (-1.0, 1.0):
        assert _vol(body & (Pos(0, 0, dz) * lid)) > 0.5
    for y in p.SIDE_RIB_YS:                          # the long sides: vertical ribs in the walls
        rib = box(p.MOTOR_FACE_X - p.SIDE_RIB_H + 0.3, y - 0.4, 10, p.MOTOR_FACE_X - 0.05, y + 0.4, 40)
        assert _vol(plate & rib) == pytest.approx(rib.volume, rel=1e-4)
        assert _vol(body & rib) < 0.01
        for dy in (-1.0, 1.0):                       # the rib holds the plate in y
            assert _vol(body & (Pos(0, dy, 0) * plate)) > 0.5
        wall = box(p.MOTOR_FACE_X - 1.0, y - 0.9, 10, p.MOTOR_FACE_X - 0.05, y + 0.9, 40)
        assert _vol(body & wall) < wall.volume                        # the groove is cut ...
        left = min(y, 2 * p.MID_Y - y)               # mirror the right wall onto the left
        half = p.SIDE_GROOVE_W / 2
        assert left - half >= p.OUTER_Y[0] + p.SHADOW_D + 1.0 - 1e-9     # 1 mm outside the groove
        assert left + half <= p.SLOT_Y[0] - 1.0 + 1e-9                   # 1 mm to the board slot
    # the ribs end INSERT_WALL clear of the screw columns
    y0, y1 = p.END_RIB_Y
    for sy in p.SCREW_Y:
        assert min(abs(y0 - sy), abs(y1 - sy)) >= p.INSERT_D / 2 + p.INSERT_WALL


def test_rear_cap_is_as_thick_as_the_plate_and_prints_without_support(parts):
    y = p.MID_Y
    solid = box(-p.REAR_WALL + 0.1, y - 5, p.LID_UNDER_Z + 0.1, p.REAR_CAP_X1 - p.END_GROOVE_D - 0.4, y + 5,
                p.LID_TOP_Z - p.SHADOW_D - 0.1)
    assert _vol(parts['body'] & solid) == pytest.approx(solid.volume, rel=1e-4)
    # 45 degree underside: open below the diagonal from (0, cap underside) to (cap front, lid)
    drop = p.REAR_CAP_X1
    assert _vol(parts['body'] & box(0.5, y - 5, p.LID_UNDER_Z - drop - 3, drop, y + 5,
                                    p.LID_UNDER_Z - drop + 0.4)) < 0.01
    assert _vol(parts['body'] & box(drop - 0.6, y - 5, p.FLOOR_Z + 1, drop + 1, y + 5,
                                    p.LID_UNDER_Z - 0.7)) < 0.01


def test_screws_sit_flush_in_their_counterbores(parts):
    screws = v3_screws()
    assert len(screws) == 12
    for screw in screws:
        bb = screw.bounding_box()
        assert bb.max.X <= p.PLATE_X1 + 0.01 and bb.min.X >= -p.REAR_WALL - 0.01
        for name in PRINTED + ('board',):
            assert _vol(parts[name] & screw) < 0.5, name


@pytest.mark.parametrize('face', FACES)
def test_every_face_has_two_m5_inserts_40_apart_open_past_the_insert(parts, face):
    case = parts['body'] + parts['lid']
    assert p.ACC_XS[1] - p.ACC_XS[0] == pytest.approx(40.0)
    for x in p.ACC_XS:
        # probes in the plate frame: z < 0 is inside the case
        local = Pos(x - p.ACC_X, 0, 0)
        deep = p.ACC_BOTTOM_DEPTH if face == 'bottom' else p.ACC_HOLE_DEPTH
        hole = place(local * rod_z(0, 0, p.ACC_INSERT_D - 0.4, -deep + 0.1, 0), face)
        assert _vol(case & hole) < 0.1


@pytest.mark.parametrize('name', list(MOUNTS))
def test_mounts_are_single_solids_that_sit_on_any_face(parts, name):
    mount = MOUNTS[name]()
    assert mount.is_valid and len(mount.solids()) == 1
    assert mount.bounding_box().min.Z == pytest.approx(0, abs=1e-6)
    for face in FACES:
        placed = place(mount, face)
        for part in PRINTED:
            assert _vol(parts[part] & placed) < 0.5, (face, part)


@pytest.mark.parametrize('name', list(MOUNTS))
def test_mount_screws_reach_the_insert_without_bottoming_out(name):
    top = SHOE_BASE if name == 'finder_shoe' else MOUNTS[name]().bounding_box().max.Z
    engagement = SCREW_LENGTHS[name] - (top - CB_DEPTH)
    assert 5.0 <= engagement <= p.ACC_INSERT_L                  # ends inside the insert
    assert p.ACC_BOTTOM_DEPTH - engagement >= 2.0                # room for displaced plastic


def test_bottom_m5_holes_keep_a_skin_under_the_board(parts):
    """A screw that is too long bottoms out in the floor instead of touching the board's pins."""
    assert p.ACC_BOTTOM_DEPTH >= p.ACC_INSERT_L + 0.3 - 1e-9
    for x in p.ACC_XS:
        skin = rod_z(x, p.MID_Y, p.ACC_INSERT_D, p.FLOOR_Z - p.BOTTOM_SKIN + 0.05, p.FLOOR_Z - 0.05)
        assert _vol(parts['body'] & skin) == pytest.approx(skin.volume, rel=0.01)
    assert _vol(parts['body'] & board_envelope()) < 0.01


def test_lid_tongues_sit_in_the_wall_grooves_with_play(parts):
    assert p.GROOVE_W - p.TONGUE_W >= 0.4 and p.GROOVE_D - p.TONGUE_H >= 0.2 - 1e-9
    lid, body = parts['lid'], parts['body']
    for y in p.GROOVE_YS:
        tongue = box(20, y - 0.5, p.LID_UNDER_Z - p.TONGUE_H + p.TONGUE_TIP + 0.1, 60, y + 0.5,
                     p.LID_UNDER_Z - 0.1)
        assert _vol(lid & tongue) == pytest.approx(tongue.volume, rel=1e-4)
    # the tongues stop the lid moving sideways
    for dy in (-0.4, 0.4):
        assert _vol(body & (Pos(0, dy, 0) * lid)) > 1.0
    # INSERT_WALL between each groove and the front plate's top inserts
    for y, z in p.PLATE_SCREWS:
        probe = rod_x(y, z, p.INSERT_D + 2 * (p.INSERT_WALL - 0.02),
                      p.MOTOR_FACE_X - p.M3_HOLE_DEPTH, p.MOTOR_FACE_X)
        assert _vol(probe & box(0, -10, p.LID_UNDER_Z - p.GROOVE_D, 90, 60, p.LID_UNDER_Z)) < 0.01


def test_finder_shoe_takes_the_foot():
    seated = Pos(0, 0, SHOE_BASE + FOOT_H) * Rot(180, 0, 0) * shoe_foot()
    assert _vol(finder_shoe() & seated) < 0.5


def test_each_face_is_symmetric_about_the_middle_of_its_inserts():
    front, rear = p.PLATE_X1, -p.REAR_WALL
    left, right = p.ACC_XS
    assert left - rear == pytest.approx(front - right)                 # case ends
    rear_groove, front_groove = p.SHADOW_XS
    assert left - (rear_groove + p.SHADOW_W) == pytest.approx(front_groove - right)
    assert sum(p.FIN_X) / 2 == pytest.approx(p.ACC_X)
    assert p.REAR_CAP_X1 + p.MOTOR_FACE_X == pytest.approx(2 * p.ACC_X)     # the two end seams
    assert sum(p.OUTER_Y) / 2 == pytest.approx(p.MID_Y)                # top and bottom, across
    assert p.SIDE_Z == pytest.approx((p.BOTTOM_Z + p.LID_TOP_Z) / 2)   # sides, up and down


def test_part_seams_sit_at_the_back_of_the_shadow_gaps(parts):
    inset = p.SHADOW_D - 0.15
    gap = p.SHADOW_W - 0.2
    both = parts['body'] + parts['lid']
    for x in (20.0, 60.0):          # lid seam, along both sides: the gap is on the body
        for y0 in (p.OUTER_Y[0], p.OUTER_Y[1] - inset):
            probe = box(x, y0, p.LID_UNDER_Z - gap - 0.05, x + 2, y0 + inset, p.LID_UNDER_Z - 0.05)
            assert _vol(both & probe) < 0.01
            flat = box(x, y0, p.LID_UNDER_Z + 0.05, x + 2, y0 + inset, p.LID_UNDER_Z + 1.5)
            assert _vol(parts['lid'] & flat) == pytest.approx(flat.volume, rel=1e-4)   # lid: no gap
    for y0 in (p.OUTER_Y[0], p.OUTER_Y[1] - inset):          # front plate seam, both sides
        x0 = p.MOTOR_FACE_X - gap - 0.05
        assert _vol(both & box(x0, y0, 20, x0 + gap, y0 + inset, 40)) < 0.01
        flat = box(p.MOTOR_FACE_X + 0.05, y0, 20, p.MOTOR_FACE_X + 1.5, y0 + inset, 40)
        assert _vol(parts['plate'] & flat) == pytest.approx(flat.volume, rel=1e-4)    # plate: none
    x0 = p.MOTOR_FACE_X - gap - 0.05
    assert _vol(both & box(x0, 20, p.LID_TOP_Z - inset, x0 + gap, 40, p.LID_TOP_Z)) < 0.01
    # rear cap seam, across the top: the gap is on the lid, the cap is flat up to it
    x0 = p.LID_X0 + 0.05
    assert _vol(both & box(x0, 20, p.LID_TOP_Z - inset, x0 + gap - p.LID_FIT, 40, p.LID_TOP_Z)) < 0.01
    flat = box(p.REAR_CAP_X1 - 1.5, 20, p.LID_TOP_Z - inset, p.REAR_CAP_X1 - 0.05, 40, p.LID_TOP_Z)
    assert _vol(parts['body'] & flat) == pytest.approx(flat.volume, rel=1e-4)


def _inserts():
    """(name, probe) for every heat-set insert: its hole grown by INSERT_WALL all round."""
    grow = 2 * (p.INSERT_WALL - 0.01)
    m3, m4, m5 = p.INSERT_D + grow, p.M4_INSERT_D + grow, p.ACC_INSERT_D + grow
    deep3, deep4, deep5 = p.M3_HOLE_DEPTH, p.M4_HOLE_DEPTH, p.ACC_HOLE_DEPTH
    for y, z in p.LID_SCREWS:
        yield f'lid front {y:.0f}', rod_x(y, z, m3, p.MOTOR_FACE_X - deep3, p.MOTOR_FACE_X)
        yield f'lid rear {y:.0f}', rod_x(y, z, m3, p.LID_X0, p.LID_X0 + deep3)
    for y, z in p.PLATE_SCREWS:
        yield f'plate screw {y:.0f},{z:.0f}', rod_x(y, z, m3, p.MOTOR_FACE_X - deep3, p.MOTOR_FACE_X)
    for x in p.ACC_XS:
        yield f'bottom {x:.0f}', rod_z(x, p.MID_Y, m5, p.BOTTOM_Z, p.BOTTOM_Z + deep5)
        yield f'top {x:.0f}', rod_z(x, p.MID_Y, m5, p.LID_TOP_Z - deep5, p.LID_TOP_Z)
        yield f'left {x:.0f}', rod_y(x, p.SIDE_Z, m5, p.OUTER_Y[0], p.OUTER_Y[0] + deep5)
        yield f'right {x:.0f}', rod_y(x, p.SIDE_Z, m5, p.OUTER_Y[1] - deep5, p.OUTER_Y[1])
    for y in p.MOUNT_YS:
        yield f'front {y:.0f}', rod_x(y, p.MOUNT_Z, m4, p.PLATE_X1 - deep4, p.PLATE_X1)


def test_no_groove_fin_or_vent_comes_near_an_insert():
    cuts = [cut & envelope() for cut in surface_cuts()]
    close = [name for name, probe in _inserts() if any(_vol(probe & cut) > 0.01 for cut in cuts)]
    assert not close


def _collar(rod, a, b, mouth, into, d):
    """A thin slab, just inside the mouth, INSERT_WALL wide all round an insert hole."""
    z0, z1 = sorted((mouth + into * 0.1, mouth + into * 0.3))
    return (rod(a, b, d + 2 * (p.INSERT_WALL - 0.02), z0, z1)
            - rod(a, b, d + 0.02, z0 - 1, z1 + 1))


def test_every_insert_has_material_all_round_to_any_edge(parts):
    m3, m4, m5 = p.INSERT_D, p.M4_INSERT_D, p.ACC_INSERT_D
    collars = [('body', _collar(rod_x, y, z, p.MOTOR_FACE_X, -1, m3)) for y, z in p.PLATE_SCREWS]
    for y, z in p.LID_SCREWS:
        collars += [('lid', _collar(rod_x, y, z, p.MOTOR_FACE_X, -1, m3)),
                    ('lid', _collar(rod_x, y, z, p.LID_X0, 1, m3))]
    for x in p.ACC_XS:
        collars += [('lid', _collar(rod_z, x, p.MID_Y, p.LID_TOP_Z, -1, m5)),
                    ('body', _collar(rod_z, x, p.MID_Y, p.BOTTOM_Z, 1, m5)),
                    ('body', _collar(rod_y, x, p.SIDE_Z, p.OUTER_Y[0], 1, m5)),
                    ('body', _collar(rod_y, x, p.SIDE_Z, p.OUTER_Y[1], -1, m5))]
    collars += [('plate', _collar(rod_x, y, p.MOUNT_Z, p.PLATE_X1, -1, m4)) for y in p.MOUNT_YS]
    for i, (name, collar) in enumerate(collars):
        assert _vol(parts[name] & collar) == pytest.approx(collar.volume, rel=0.002), (i, name)


def test_corner_insert_holes_keep_apart():
    for y, z in p.LID_SCREWS:
        lid_hole = rod_x(y, z, p.INSERT_D + 2 * (p.INSERT_WALL - 0.02),
                         p.MOTOR_FACE_X - p.M3_HOLE_DEPTH, p.MOTOR_FACE_X)
        for py, pz in p.PLATE_SCREWS:
            plate_hole = rod_x(py, pz, p.INSERT_D, p.MOTOR_FACE_X - p.M3_HOLE_DEPTH,
                               p.MOTOR_FACE_X)
            assert _vol(lid_hole & plate_hole) < 0.01


def test_rear_grill_is_open_into_the_case(parts):
    z0, z1 = p.GRILL_Z
    assert z1 <= p.LID_UNDER_Z - p.SHADOW_W / 2 - 2          # a solid band under the lid seam
    for y in p.GRILL_YS:
        slot = box(-p.REAR_WALL, y - 0.5, z0 + 1, 0.4, y + 0.5, z1 - 1)
        assert _vol(parts['body'] & slot) < 0.01


def test_rear_grill_is_the_only_ventilation(parts):
    """Unbroken sheets through the side walls, floor and lid, apart from the insert holes."""
    both = parts['body'] + parts['lid']
    x1 = p.MOTOR_FACE_X - 1
    skin = p.SHADOW_D + 0.2
    holes = [rod_y(x, p.SIDE_Z, p.ACC_INSERT_D, p.OUTER_Y[0] - 1, p.OUTER_Y[1] + 1) for x in p.ACC_XS]
    holes += [rod_x(y, z, p.INSERT_D, 0, p.MOTOR_FACE_X) for y, z in p.PLATE_SCREWS]
    for y in (p.OUTER_Y[0] + skin, p.OUTER_Y[1] - skin - 0.2):
        sheet = box(1, y, p.FLOOR_Z, x1, y + 0.2, p.LID_UNDER_Z - 1)
        for hole in holes:
            sheet -= hole
        assert _vol(parts['body'] & sheet) == pytest.approx(sheet.volume, rel=1e-4)
    floor = box(1, p.INNER_Y[0] + 1, p.FLOOR_Z - 0.4, x1 - 8, p.INNER_Y[1] - 1, p.FLOOR_Z - 0.2)
    for x in p.ACC_XS:
        floor -= rod_z(x, p.MID_Y, p.ACC_INSERT_D, p.BOTTOM_Z - 1, p.FLOOR_Z + 1)
    assert _vol(parts['body'] & floor) == pytest.approx(floor.volume, rel=1e-4)
    z = p.LID_TOP_Z - p.FIN_D - 0.4
    sheet = box(-1, p.OUTER_Y[0] + 3, z, x1, p.OUTER_Y[1] - 3, z + 0.2)
    sheet -= box(p.REAR_CAP_X1 - 0.1, p.OUTER_Y[0], z - 1, p.LID_X0 + 0.1, p.OUTER_Y[1], z + 1)
    for x in p.ACC_XS:
        sheet -= rod_z(x, p.MID_Y, p.ACC_INSERT_D, p.LID_UNDER_Z - 1, p.LID_TOP_Z)
    assert _vol(both & sheet) == pytest.approx(sheet.volume, rel=1e-4)
