"""Housing inserts, the two mounts (finder shoe or 1/4"-20 plate) and the motor slots."""
import math

import pytest

pytest.importorskip('build123d')

from build123d import Vector  # noqa: E402

from case import params as p  # noqa: E402
from case.parts import body, front_plate, shoe, underside_pockets  # noqa: E402

YC = p.MOTOR_Y
Z_OUT = p.BOTTOM_Z - p.SHOE_H            # outside face of both mounts
MID = p.BOTTOM_Z - p.SHOE_H / 2


@pytest.fixture(scope='module')
def finder_shoe():
    return shoe()


@pytest.fixture(scope='module')
def case_body():
    return body()


def test_shoe_is_narrow_at_the_housing_and_30_outside(finder_shoe):
    near_body = p.BOTTOM_Z - 0.5
    outside = Z_OUT + 0.5
    x = (p.SHOE_X[0] + p.SHOE_X[1]) / 2 + 20
    half_top, half_out = p.SHOE_TOP_W / 2, p.SHOE_W / 2
    assert finder_shoe.is_inside(Vector(x, YC + half_top - 0.5, near_body))
    assert not finder_shoe.is_inside(Vector(x, YC + half_top + 0.5, near_body))
    assert finder_shoe.is_inside(Vector(x, YC + half_out - 0.3, outside))
    assert not finder_shoe.is_inside(Vector(x, YC + half_out + 0.5, outside))


def test_shoe_sides_are_60_degrees():
    assert math.isclose(p.SHOE_ANGLE, 60.0)
    run = (p.SHOE_W - p.SHOE_TOP_W) / 2
    assert math.isclose(math.degrees(math.atan2(run, p.SHOE_H)), 30.0, abs_tol=1e-6)


def test_shoe_clears_the_housing(finder_shoe, case_body):
    assert (finder_shoe & case_body).volume < 1.0


@pytest.mark.parametrize('x', p.INSERT5_X)
def test_shoe_has_a_counterbored_hole(finder_shoe, x):
    assert not finder_shoe.is_inside(Vector(x, YC, MID))                          # shank hole
    assert not finder_shoe.is_inside(Vector(x, YC + 3.0, Z_OUT + 1.0))            # head pocket
    assert finder_shoe.is_inside(Vector(x, YC + 5.0, Z_OUT + 1.0))                # solid outside it
    assert not finder_shoe.is_inside(Vector(x, YC + 2.0, Z_OUT + p.MOUNT_CB_DEPTH + 1.0))  # shank
    assert finder_shoe.is_inside(Vector(x, YC + 4.0, Z_OUT + p.MOUNT_CB_DEPTH + 1.0))      # wall


@pytest.mark.parametrize('x', p.INSERT5_X)
def test_floor_has_an_insert_hole_with_material_around(case_body, x):
    z = p.BOTTOM_Z + p.INSERT5_DEPTH / 2
    assert not case_body.is_inside(Vector(x, YC, z))                            # insert hole
    assert case_body.is_inside(Vector(x + p.INSERT5_D / 2 + 1.0, YC, z))        # boss wall
    assert case_body.is_inside(Vector(x + 1.0, YC, p.BOTTOM_Z + p.INSERT5_DEPTH + 0.7))


@pytest.mark.parametrize('x', p.INSERT5_X)
def test_no_underside_pocket_near_an_insert(x):
    for pocket in underside_pockets():
        bb = pocket.bounding_box()
        nearest_x = min(max(x, bb.min.X), bb.max.X)
        nearest_y = min(max(YC, bb.min.Y), bb.max.Y)
        assert ((nearest_x - x) ** 2 + (nearest_y - YC) ** 2) ** 0.5 >= p.INSERT5_KEEP - 1e-6


@pytest.mark.parametrize('dy', [-p.MOTOR_HOLE_PITCH / 2, p.MOTOR_HOLE_PITCH / 2])
@pytest.mark.parametrize('dz', [-p.MOTOR_HOLE_PITCH / 2, p.MOTOR_HOLE_PITCH / 2])
def test_motor_slots_give_20mm_of_travel(dy, dz):
    plate = front_plate()
    x_mid = p.MOTOR_FACE_X + p.PLATE_T / 2
    y, z0 = p.MOTOR_Y + dy, p.SHAFT_Z + dz
    travel = p.MOTOR_SLOT_TRAVEL
    for offset in (-travel / 2, travel / 2):           # both ends of the travel are open
        assert not plate.is_inside(Vector(x_mid, y, z0 + offset))
    # Solid 2 mm beyond either end of the slot.
    assert plate.is_inside(Vector(x_mid, y, z0 + travel / 2 + p.SCREW_D / 2 + 1.0))
    assert plate.is_inside(Vector(x_mid, y, z0 - travel / 2 - p.SCREW_D / 2 - 1.0))


def test_pilot_hole_is_a_slot_with_20mm_of_travel():
    plate = front_plate()
    x_mid = p.MOTOR_FACE_X + p.PLATE_T / 2
    r = (p.MOTOR_BOSS_D + 1.0) / 2
    travel = p.MOTOR_SLOT_TRAVEL
    for offset in (-travel / 2, travel / 2):            # open at both ends of the travel
        assert not plate.is_inside(Vector(x_mid, YC, p.SHAFT_Z + offset))
    # solid 1 mm beyond the slot's end
    assert plate.is_inside(Vector(x_mid, YC, p.SHAFT_Z + travel / 2 + r + 1.0))
    assert plate.is_inside(Vector(x_mid, YC, p.SHAFT_Z - travel / 2 - r - 1.0))
