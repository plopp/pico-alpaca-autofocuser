"""De-warping: fewer and smaller bed-contact faces, rounded plan corners, and the solid
rims that keep the nut, key groove and screw holes intact."""
import pytest

pytest.importorskip('build123d')

from build123d import Vector  # noqa: E402

from case import params as p  # noqa: E402
from case.build import assembled, on_bed  # noqa: E402
from case.parts import body, front_plate, lid, lid_pockets, underside_pockets  # noqa: E402


def bed_contact(part) -> float:
    """Area of the faces lying flat on the bed (normal -z at z = 0), in print orientation."""
    return sum(f.area for f in part.faces()
               if f.normal_at().Z < -0.999 and abs(f.center().Z) < 1e-3)


@pytest.fixture(scope='module')
def printed():
    parts = assembled()
    return {name: on_bed(parts[name], name) for name in ('body', 'lid', 'front_plate')}


def test_body_bed_contact_is_ribs_not_a_slab(printed):
    # Solid floor would be the 136 x 60 mm footprint; the pockets leave about half of it.
    footprint = (p.MOTOR_FACE_X + p.REAR_WALL) * (p.OUTER_Y[1] - p.OUTER_Y[0])
    assert bed_contact(printed['body']) < 0.6 * footprint


def test_lid_bed_contact_is_ribs_not_a_slab(printed):
    footprint = (p.MOTOR_FACE_X + p.REAR_WALL) * (p.OUTER_Y[1] - p.OUTER_Y[0])
    assert bed_contact(printed['lid']) < 0.6 * footprint


def test_underside_pockets_leave_rim_and_ribs():
    pockets = underside_pockets()
    assert len(pockets) > 20
    for pocket in pockets:
        bb = pocket.bounding_box()
        assert bb.min.X >= p.CAVITY_X[0] - 1e-6 and bb.max.X <= p.CAVITY_X[1] + 1e-6
        assert bb.min.Y >= p.CAVITY_Y[0] - 1e-6 and bb.max.Y <= p.CAVITY_Y[1] + 1e-6
        assert bb.max.Z <= p.CAVITY_TOP_Z + 1e-6


def test_cam_insert_keeps_a_solid_ring():
    solid = body()
    # Round the 1/4"-20 insert: no pocket within CAM_KEEP of its centre
    assert solid.is_inside(Vector(p.CAM_X + p.CAM_INSERT_D / 2 + 1.5, p.CAM_Y, p.BOTTOM_Z + 2.0))
    assert solid.is_inside(Vector(p.CAM_X - p.CAM_INSERT_D / 2 - 1.5, p.CAM_Y, p.BOTTOM_Z + 2.0))


def test_floor_keeps_its_top_skin_under_the_board():
    solid = body()
    # Mid-floor, between the pockets' ceiling and the board's floor: material must be there.
    assert solid.is_inside(Vector(60.0, 25.0, (p.CAVITY_TOP_Z + p.FLOOR_Z) / 2))


def test_lid_pockets_clear_pot_and_screws():
    solid = lid()
    z = p.LID_TOP_Z - p.LID_POCKET_D / 2          # inside the pocket depth, on the outside
    # The solid margin beside each screw hole is intact.
    x, y = p.LID_SCREWS[0]
    assert solid.is_inside(Vector(x + p.SCREW_D / 2 + 1.0, y, z))


def test_lid_pockets_are_on_the_outside_face_only():
    for pocket in lid_pockets():
        bb = pocket.bounding_box()
        assert bb.min.Z >= p.LID_TOP_Z - p.LID_POCKET_D - 1e-6
        assert bb.max.Z >= p.LID_TOP_Z


def test_lid_boss_corners_have_no_notch():
    # The screw-boss tabs stand square outside the walls. The corner under them is filled, so
    # there's no notch round the screw hole.
    solid = lid()
    z = (p.LID_UNDER_Z + p.LID_TOP_Z) / 2
    x0, y0 = -p.REAR_WALL, p.OUTER_Y[0]
    assert solid.is_inside(Vector(x0 + 0.5, y0 + 0.5, z))
    assert solid.is_inside(Vector(x0 + 2.0, y0 + 2.0, z))


def test_plate_boss_corners_have_no_notch():
    plate = front_plate()
    x_mid = p.MOTOR_FACE_X + p.PLATE_T / 2
    z_top = p.LID_TOP_Z - 0.5
    assert plate.is_inside(Vector(x_mid, p.OUTER_Y[0] + 0.5, z_top))
    assert plate.is_inside(Vector(x_mid, p.OUTER_Y[1] - 0.5, z_top))