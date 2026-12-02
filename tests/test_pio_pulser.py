"""Unit tests for the PIO trapezoidal ramp generator (build_ramp)."""
import pytest

from pio_pulser import MAX_DELAY, MAX_SEG_STEPS, OVERHEAD, SM_HZ, START_SPEED, build_ramp


def unpack(word):
    return (word & 0x3FF) + 1, word >> 10


def speed_of(word):
    _, delay = unpack(word)
    return SM_HZ / (delay + OVERHEAD)


@pytest.mark.parametrize('steps', [1, 2, 3, 5, 10, 50, 100, 210, 211, 500, 1000, 10000, 100000])
def test_total_steps_exact_and_valid_words(steps):
    segs = build_ramp(steps, cruise_freq=800)
    assert sum(c for c, _ in segs) == steps
    for c, w in segs:
        assert 0 < w < (1 << 30), 'word must fit in MicroPython 30-bit small int'
        uc, delay = unpack(w)
        assert uc == c
        assert 1 <= c <= MAX_SEG_STEPS
        assert 1 <= delay <= MAX_DELAY


def test_ramp_starts_slow_cruises_at_target_and_ends_slow():
    segs = build_ramp(2000, cruise_freq=800)
    speeds = [speed_of(w) for _, w in segs]
    assert speeds[0] == pytest.approx(START_SPEED, rel=0.15)
    assert speeds[-1] == pytest.approx(START_SPEED, rel=0.15)
    assert max(speeds) == pytest.approx(800, rel=0.01)
    # Symmetric ramp up and down
    assert speeds[0] == speeds[-1]


def test_short_move_forms_triangle_below_cruise():
    segs = build_ramp(40, cruise_freq=800)
    speeds = [speed_of(w) for _, w in segs]
    assert sum(c for c, _ in segs) == 40
    assert max(speeds) < 800
    assert speeds[0] < max(speeds)


def test_low_cruise_speed_skips_ramp():
    segs = build_ramp(200, cruise_freq=80)
    assert len(segs) == 1
    assert speed_of(segs[0][1]) == pytest.approx(80, rel=0.01)


def test_single_step_move():
    segs = build_ramp(1, cruise_freq=800)
    assert len(segs) == 1
    assert segs[0][0] == 1
