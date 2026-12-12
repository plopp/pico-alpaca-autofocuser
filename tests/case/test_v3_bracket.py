"""The focuser L-bracket: drawing dimensions and fit on Case V3."""
import pytest

pytest.importorskip('build123d')

from case import v3_params as p
from case.parts import rod_x
from case.v3_bracket import (DROP, LEG_SLOT, LEG_T, LENGTH, SCREW_L, WIDTH, bracket, on_case,
                             shaft_height)
from case.v3_parts import v3_body, v3_lid, v3_plate, v3_screws


def _vol(shape):
    return shape.volume if shape else 0.0


def test_bracket_matches_the_drawing():
    part = bracket()
    assert part.is_valid and len(part.solids()) == 1
    size = part.bounding_box().size
    assert (size.X, size.Y, size.Z) == pytest.approx((LENGTH, WIDTH, DROP), abs=0.01)


@pytest.mark.parametrize('depth', [LEG_SLOT[0], 19.0, LEG_SLOT[1]])
def test_bracket_bolts_to_the_front_face_over_its_whole_adjustment(depth):
    fitted = on_case(bracket(), depth)
    for other in [v3_body(), v3_plate(), v3_lid()] + v3_screws():
        assert _vol(fitted & other) < 0.5
    for y in p.MOUNT_YS:
        # the M4 shank passes the leg, and its 7 mm head has a free seat on the leg's face
        shank = rod_x(y, p.MOUNT_Z, 4.0, p.PLATE_X1, p.PLATE_X1 + LEG_T)
        head = rod_x(y, p.MOUNT_Z, 7.0, p.PLATE_X1 + LEG_T + 0.01, p.PLATE_X1 + LEG_T + 4.0)
        assert _vol(fitted & shank) < 0.1 and _vol(fitted & head) < 0.1


def test_bracket_screws_do_not_bottom_out():
    reach = SCREW_L - LEG_T
    assert 4.0 <= reach <= p.M4_INSERT_L                     # ends inside the insert
    assert p.PLATE_T - reach >= 2.0                          # the hole runs through the plate


def test_shaft_stays_clear_of_the_arm():
    assert shaft_height(LEG_SLOT[1]) == pytest.approx(6.5)
    assert shaft_height(LEG_SLOT[0]) == pytest.approx(22.0)
