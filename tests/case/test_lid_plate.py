"""Front plate and lid, as assembled (board frame)."""
import math

import pytest

pytest.importorskip('build123d')

from case import params as p
from case.parts import body, board_envelope, box, front_plate, lid, motor_envelope

EPS = 1e-3
MID_PLATE = p.MOTOR_FACE_X + p.PLATE_T / 2


def overlap(a, b):
    return (a & b).volume


@pytest.fixture(scope='module')
def parts():
    return {'body': body(), 'plate': front_plate(), 'lid': lid()}


def test_parts_are_valid(parts):
    assert all(part.is_valid for part in parts.values())


def test_plate_motor_holes(parts):
    plate = parts['plate']
    half = p.MOTOR_HOLE_PITCH / 2
    for dy in (-half, half):
        for dz in (-half, half):
            assert not plate.is_inside((MID_PLATE, p.MOTOR_Y + dy, p.SHAFT_Z + dz))
    boss_r = (p.MOTOR_BOSS_D + 1.0) / 2
    assert not plate.is_inside((MID_PLATE, p.MOTOR_Y, p.SHAFT_Z + boss_r - 0.1))
    assert plate.is_inside((MID_PLATE, p.MOTOR_Y + boss_r + 0.5, p.SHAFT_Z))   # beside the slot


def test_plate_screws_line_up_with_inserts(parts):
    for y, z in p.PLATE_SCREWS:
        assert not parts['plate'].is_inside((MID_PLATE, y, z)), (y, z)
        assert not parts['body'].is_inside((p.MOTOR_FACE_X - 1, y, z)), (y, z)


def test_lid_screws_line_up_with_inserts(parts):
    for x, y in p.LID_SCREWS:
        assert not parts['lid'].is_inside((x, y, p.LID_UNDER_Z + 1)), (x, y)
        assert not parts['body'].is_inside((x, y, p.LID_UNDER_Z - 1)), (x, y)


@pytest.mark.parametrize('length', [34, 48])
def test_plate_and_lid_clear_envelopes(parts, length):
    for name in ('plate', 'lid'):
        assert overlap(parts[name], board_envelope()) < EPS, name
        assert overlap(parts[name], motor_envelope(length)) < EPS, name
    for a, b in [('plate', 'body'), ('lid', 'body'), ('lid', 'plate')]:
        assert overlap(parts[a], parts[b]) < EPS, (a, b)


def test_board_stop_independent_of_motor(parts):
    """The lid, not the motor, stops the board sliding forward (a 34 mm motor is far away)."""
    moved = box(1.0, 0, -p.BOARD_T, p.BOARD_L + 1.0, p.BOARD_W, 0)
    assert overlap(parts['lid'], moved) > 0.1


def test_lid_is_closed_over_the_driver(parts):
    # No opening in the lid: the driver's current pot is only reachable with the lid off.
    above = p.LID_UNDER_Z + 1
    assert parts['lid'].is_inside((69.0, 19.0, above))   # where the pot sits under the lid
    assert parts['lid'].is_inside((40.0, 25.0, above))


def test_front_plate_vents_open_and_ribs_between_them(parts):
    # Slots run through the plate (along x) above the motor; the land between two slots is solid.
    x_mid = p.MOTOR_FACE_X + p.PLATE_T / 2
    z = sum(p.FRONT_VENT_Z) / 2
    for y in p.FRONT_VENT_YS:
        assert not parts['plate'].is_inside((x_mid, y, z)), y
    between = p.FRONT_VENT_YS[0] + 3.5 / 2
    assert parts['plate'].is_inside((x_mid, between, z))


def test_board_stop_fins_rest_in_floor_notches(parts):
    """Fin tips sit in notches in the floor and rest against the notch walls, so a board pushed
    towards the motor is held by the floor, and the fins never block the board's insertion."""
    assert p.BOARD_STOP_X[1] - p.BOARD_STOP_X[0] >= 5.0
    x_mid = sum(p.BOARD_STOP_X) / 2
    for y0, y1 in p.BOARD_STOP_YS:
        y = (y0 + y1) / 2
        assert parts['lid'].is_inside((x_mid, y, p.BOARD_STOP_Z + 0.5)), y     # fin tip in the notch
        assert parts['lid'].is_inside((p.BOARD_STOP_X[0] + 0.5, y, -p.BOARD_T / 2)), y   # in front of edge
        assert not parts['body'].is_inside((x_mid, y, p.FLOOR_Z - 1.0)), y    # notch is open
        assert parts['body'].is_inside((p.BOARD_STOP_X[1] + 0.6, y, p.FLOOR_Z - 1.0)), y  # notch wall


def test_plate_outline_runs_on_from_the_body(parts):
    """The plate's bottom edges are the body's: same section either side of the joint."""
    from build123d import Vector
    y0, y1, z0 = p.OUTER_Y[0], p.OUTER_Y[1], p.BOTTOM_Z
    points = [(y0 + 0.3, z0 + 0.3, False), (y0 + 1.5, z0 + 0.3, False), (y0 + 2.8, z0 + 0.3, True),
              (y0 + 0.5, z0 + 2.5, True), (y0 + 0.2, z0 + 1.5, False), (y1 - 0.5, z0 + 2.5, True),
              (y1 - 1.5, z0 + 0.3, False)]
    for y, z, solid in points:
        in_body = parts['body'].is_inside(Vector(p.MOTOR_FACE_X - 1.0, y, z))
        in_plate = parts['plate'].is_inside(Vector(MID_PLATE, y, z))
        assert in_body == in_plate == solid, (y, z)


HALF = p.MOTOR_SLOT_TRAVEL / 2


@pytest.mark.parametrize('connector, dz', [('up', -HALF), ('up', HALF - p.CONNECTOR_OUT),
                                           ('down', HALF), ('down', -HALF + p.CONNECTOR_OUT)])
@pytest.mark.parametrize('length', [34.0, 48.0])
def test_motor_travel_with_the_connector_up_or_down(parts, length, connector, dz):
    """The connector takes the last CONNECTOR_OUT of the travel at the end it faces; flip the
    motor to get that end back."""
    motor = motor_envelope(length, dz, connector)
    for name in ('body', 'lid'):
        assert overlap(parts[name], motor) < EPS, (name, connector, dz)


def test_motor_body_alone_travels_the_whole_slot(parts):
    for dz in (-HALF, HALF):
        motor = box(p.MOTOR_REAR_X, p.MOTOR_Y - p.MOTOR_SQUARE / 2, p.MOTOR_BOTTOM_Z + dz,
                    p.MOTOR_FACE_X, p.MOTOR_Y + p.MOTOR_SQUARE / 2,
                    p.MOTOR_BOTTOM_Z + p.MOTOR_SQUARE + dz)
        for name in ('body', 'lid'):
            assert overlap(parts[name], motor) < EPS, (name, dz)
