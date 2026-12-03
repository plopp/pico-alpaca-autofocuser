"""Fit, clearance, and mounting-pattern checks for Case V2 (ZWO EAF-style)."""
import pytest

b3d = pytest.importorskip('build123d')

from case import eaf_params as p
from case.eaf_parts import eaf_body, eaf_bracket, eaf_lid, eaf_motor_envelope, eaf_plate
from case.parts import board_envelope, box, rod_z


@pytest.fixture(scope='module')
def parts():
    return {
        'body': eaf_body(),
        'plate': eaf_plate(),
        'lid': eaf_lid(),
        'bracket': eaf_bracket(),
        'board': board_envelope(),
        'motor': eaf_motor_envelope(),
    }


def _vol(shape):
    return shape.volume if shape else 0.0


def test_all_parts_are_valid_solids(parts):
    for name in ('body', 'plate', 'lid', 'bracket'):
        part = parts[name]
        assert part.is_valid
        assert _vol(part) > 1000.0


def test_board_clears_body_lid_and_plate(parts):
    for name in ('body', 'lid', 'plate'):
        overlap = parts[name] & parts['board']
        assert _vol(overlap) < 0.5, f'{name} collides with board ({_vol(overlap):.2f} mm^3)'


def test_motor_clears_body_lid_and_plate(parts):
    for name in ('body', 'lid', 'plate'):
        overlap = parts[name] & parts['motor']
        assert _vol(overlap) < 0.5, f'{name} collides with motor ({_vol(overlap):.2f} mm^3)'


def test_bottom_eaf_m4_inserts_are_open_and_have_skin_above(parts):
    body = parts['body']
    for mx in p.EAF_M4_XS:
        for my in p.EAF_M4_YS:
            # Inside the insert hole must be empty
            hole_probe = rod_z(mx, my, p.M4_INSERT_D - 1.0,
                               p.BOTTOM_Z + 0.5, p.BOTTOM_Z + p.M4_INSERT_DEPTH - 0.5)
            assert _vol(body & hole_probe) < 0.1
            # Floor skin directly above the insert must be solid
            skin_probe = rod_z(mx, my, 2.0,
                               p.FLOOR_Z - p.FLOOR_SKIN + 0.2, p.FLOOR_Z - 0.2)
            assert _vol(body & skin_probe) > 2.0


def test_eaf_case_is_slimmer_than_v1(parts):
    bb = (parts['body'] + parts['lid']).bounding_box()
    height = bb.max.Z - bb.min.Z
    assert 60.0 < height < 66.0


def test_bracket_clears_body(parts):
    overlap = parts['body'] & parts['bracket']
    assert _vol(overlap) < 0.1


def test_rear_jacks_are_clear(parts):
    body = parts['body']
    # J1 barrel jack opening
    j1_probe = box(-p.REAR_WALL, p.J1_Y - 2, 2.0, 0, p.J1_Y + 2, 8.0)
    assert _vol(body & j1_probe) < 0.1
    # J3 3.5 mm jack opening
    j3_probe = box(-p.REAR_WALL, p.J3_Y - 1.5, p.J3_Z - 1.5, 0, p.J3_Y + 1.5, p.J3_Z + 1.5)
    assert _vol(body & j3_probe) < 0.1
