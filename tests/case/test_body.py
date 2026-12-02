"""Body: checked with solid intersections and point containment (board frame)."""
import math

import pytest

pytest.importorskip('build123d')
from build123d import Pos

from case import params as p
from build123d import Vector  # noqa: E402

from case.parts import body, board_envelope, box, motor_envelope, to_world

EPS = 1e-3      # mm³: touching faces may leave a sliver of numerical volume


def overlap(a, b):
    return (a & b).volume


@pytest.fixture(scope='module')
def part():
    return body()


def test_body_is_valid(part):
    assert part.is_valid


def test_board_slides_in(part):
    board = box(0, 0, -p.BOARD_T, p.BOARD_L, p.BOARD_W, 0)
    assert overlap(part, board) < EPS
    wider = box(0, -0.25, -p.BOARD_T, p.BOARD_L, p.BOARD_W + 0.25, 0)
    assert overlap(part, wider) > 1.0               # the slots hold it in y


def test_board_slides_in_from_the_front(part):
    """Board, its parts and the pins underneath pass the whole length (motor not fitted yet)."""
    env = board_envelope()
    for d in (0.5, 10, 30, 54, 60):
        assert overlap(part, Pos(d, 0, 0) * env) < EPS, d


def test_parts_clear_board_envelope(part):
    assert overlap(part, board_envelope()) < EPS


@pytest.mark.parametrize('length', [34, 40, 48])
def test_motor_fits(part, length):
    assert overlap(part, motor_envelope(length)) < EPS


def test_rear_holes_open(part):
    for point in [(-1.0, p.USB_Y, p.USB_Z), (-1.0, p.J1_Y, 6.5), (-1.0, p.J3_Y, p.J3_Z)]:
        assert not part.is_inside(point), point
    assert part.is_inside((-1.0, p.USB_Y, p.USB_Z + 8))            # wall between the holes
    assert part.is_inside((-1.0, p.J3_Y, p.J3_Z + 6))


@pytest.mark.parametrize('z', [12.3, 13.3, 14.3])
def test_usb_hole_tolerates_height(part, z):
    """A micro-B plug shell (7 x 2.5) reaches the Pico even if it sits 1 mm off."""
    plug = box(-p.REAR_WALL - 1, p.USB_Y - 3.5, z - 1.25, 0.5, p.USB_Y + 3.5, z + 1.25)
    assert overlap(part, plug) < EPS


def test_cam_insert_hole(part):
    """1/4"-20 insert pressed in from the underside: open for its length, solid round it and
    with 1.4 mm of floor left above it."""
    x, y = p.CAM_X, p.CAM_Y
    mid = p.BOTTOM_Z + p.CAM_INSERT_LEN / 2
    assert not part.is_inside(Vector(x, y, mid))                              # hole
    assert not part.is_inside(Vector(x, y, p.BOTTOM_Z + 0.5))                 # open at the bottom
    assert part.is_inside(Vector(x + p.CAM_INSERT_D / 2 + 1.0, y, mid))       # wall round it
    assert part.is_inside(Vector(x, y, p.BOTTOM_Z + p.CAM_INSERT_LEN + p.FLOOR_SKIN / 2))


def test_cam_insert_hole_is_not_under_the_groove_or_a_pocket():
    """With no key groove, the floor under the insert is solid all the way round."""
    assert p.BOTTOM_Z + p.CAM_INSERT_LEN <= p.FLOOR_Z - p.FLOOR_SKIN + 1e-9


def test_antenna_end_plastic_only():
    """Pico antenna (x 43..53): no inserts or bosses near it."""
    for x, _ in p.LID_SCREWS:
        assert not 40 <= x <= 56
    for x0, x1 in p.BOSS_X:
        assert x1 < 40 or x0 > 56


def test_world_frame_is_not_mirrored(part):
    """Seen from behind, the USB is on the left of the 3.5 mm jack: world y = -board y."""
    world = to_world(part)
    bb = world.bounding_box()
    assert math.isclose(bb.min.Y, -(p.OUTER_Y[1] + p.BOSS_OUT), abs_tol=0.01)
    assert not world.is_inside((-1.0, -p.USB_Y, p.USB_Z))
    assert not world.is_inside((-1.0, -p.J3_Y, p.J3_Z))
    assert world.is_inside((-1.0, -p.J3_Y, p.USB_Z))


def test_corner_bosses_where_the_inserts_are(part):
    z = p.LID_UNDER_Z - 1
    for y in (p.OUTER_Y[0] - 1, p.OUTER_Y[1] + 1):
        for x0, x1 in p.BOSS_X:
            assert part.is_inside(((x0 + x1) / 2, y, z)), (x0, y)
        assert not part.is_inside((60.0, y, z))
        assert not part.is_inside((p.BOSS_X[1][0] - 1, y, z))
    assert part.bounding_box().min.X > -p.REAR_WALL - 0.01


@pytest.mark.parametrize('dz', [-p.SLOT_GAP / 2, p.SLOT_GAP / 2])
def test_board_slides_in_at_either_end_of_the_slot_play(part, dz):
    """Gravity holds the board on the slot floor during assembly: the jacks still clear."""
    env = Pos(0, 0, dz) * board_envelope()
    for d in (0, 0.5, 30, 60):
        assert overlap(part, Pos(d, 0, 0) * env) < EPS, d


def test_slot_ceiling_prints_without_support(part):
    """Above the slot the wall slopes 45° instead of a 2 mm flat overhang."""
    assert not part.is_inside((40.0, 1.5, 1.0))
    assert part.is_inside((40.0, -0.1, 0.4))
    raised = box(0, 0, -p.BOARD_T + 0.25, p.BOARD_L, p.BOARD_W, 0.25)
    assert overlap(part, raised) > 0.1                  # board edge still held from above


def test_insert_holes_keep_apart():
    """Pressing one heat-set insert must not break into the next hole."""
    r = p.INSERT_D / 2
    for x, y in p.LID_SCREWS:
        for py, pz in p.PLATE_SCREWS:
            if abs(py - y) > 1:
                continue
            dx = (p.MOTOR_FACE_X - p.INSERT_DEPTH) - (x + r)     # lid hole to plate hole, in x
            dz = (p.LID_UNDER_Z - p.INSERT_DEPTH) - (pz + r)     # and in z
            assert max(dx, dz) >= 1.5 or (dx >= 1.0 and dz >= 0.5), (x, y, pz)


def test_insert_holes_are_sized_from_the_od():
    """Notation is thread x length x OD: 1/4"-20 x 12.7 x 8 and M5 x 10 x 7. Each hole is
    0.5 mm under the OD and as deep as the insert is long."""
    assert (p.CAM_INSERT_D, p.CAM_INSERT_LEN) == (8.0 - 0.5, 12.7)
    assert (p.INSERT5_D, p.INSERT5_DEPTH) == (7.0 - 0.5, 10.0)


@pytest.mark.parametrize('x', p.INSERT5_X)
def test_m5_insert_hole_full_depth(part, x):
    assert not part.is_inside(Vector(x, p.MOTOR_Y, p.BOTTOM_Z + p.INSERT5_DEPTH - 0.3))
    assert part.is_inside(Vector(x, p.MOTOR_Y, p.BOTTOM_Z + p.INSERT5_DEPTH + 0.5))
    assert part.is_inside(Vector(x + p.INSERT5_D / 2 + 0.5, p.MOTOR_Y, p.BOTTOM_Z + 1.0))


def test_bottom_edges_rounded_and_print_without_overhang(part):
    """Round down to 45°, then a 45° chamfer to the bed: nothing outside that line."""
    r, y0, z0 = p.EDGE_R, p.OUTER_Y[0], p.BOTTOM_Z
    assert not part.is_inside(Vector(60.0, y0 + 0.3, z0 + 0.3))             # corner gone
    assert part.is_inside(Vector(60.0, y0 + 0.3, z0 + r + 0.5))             # side wall above it
    assert part.is_inside(Vector(60.0, y0 + p.EDGE_FOOT + 0.3, z0 + 0.3))   # bottom face starts
    assert not part.is_inside(Vector(60.0, y0 + p.EDGE_FOOT - 0.3, z0 + 0.1))
    for y in (y0 + 0.2, p.OUTER_Y[1] - 0.2):
        assert not part.is_inside(Vector(60.0, y, z0 + 0.5))


def test_bars_tie_the_walls_and_print_without_support(part):
    top = p.LID_UNDER_Z
    for x in p.BAR_XS:
        ym = (p.INNER_Y[0] + p.INNER_Y[1]) / 2
        assert part.is_inside(Vector(x, ym, top - p.BAR_T / 2))                  # mid-span
        assert not part.is_inside(Vector(x, ym, top - p.BAR_T - 0.5))
        low = top - p.BAR_T - (ym - p.INNER_Y[0])                                 # at the walls
        for d in (5.0, 15.0):                                                    # 45° underside
            assert part.is_inside(Vector(x, p.INNER_Y[0] + d, low + d + 0.5))
            assert not part.is_inside(Vector(x, p.INNER_Y[0] + d, low + d - 0.5))
            assert not part.is_inside(Vector(x, p.INNER_Y[1] - d, low + d - 0.5))


def test_bars_leave_the_pot_and_the_motor_open():
    for x in p.BAR_XS:
        assert x + p.BAR_W / 2 < 63.0 or x - p.BAR_W / 2 > p.BOARD_L
        assert x + p.BAR_W / 2 < p.MOTOR_REAR_X
