"""Tests for the MoonLite USB serial protocol handler."""
import pytest

from conftest import FakePin, FakePulser
from moonlite import MoonliteProtocol
from stepper import Stepper


class FakeSensor:
    def __init__(self, value=None, error=None):
        self._value = value
        self._error = error

    def read(self):
        if self._error is not None:
            raise self._error
        return self._value


def make(start_position=1000, max_step=65535, sensor=None, hold_when_idle=True):
    pulser, dirp, en = FakePulser(), FakePin(), FakePin()
    stepper = Stepper(pulser, dirp, en, steps_per_sec=800,
                      start_position=start_position, max_step=max_step,
                      hold_when_idle=hold_when_idle)
    proto = MoonliteProtocol(stepper, max_step, sensor)
    return proto, stepper, pulser, en


def test_get_position_and_version():
    proto, *_ = make(start_position=0x1234)
    assert proto.feed(':GP#') == '1234#'
    assert proto.feed(':GN#') == '1234#'
    assert proto.feed(':GV#') == '10#'
    assert proto.feed(':GB#') == '00#'
    assert proto.feed(':GI#') == '00#'


def test_set_target_and_go_moves_stepper():
    proto, stepper, pulser, en = make(start_position=0x1000)
    assert proto.feed(':SN100A#') == ''
    assert stepper.is_moving is False             # :SN only sets target; :FG starts the move
    assert proto.feed(':GN#') == '100A#'
    assert proto.feed(':FG#') == ''
    assert proto.feed(':GI#') == '01#'
    assert en.value() == 0
    pulser.tick(4)
    assert proto.feed(':GP#') == '1004#'
    pulser.tick(20)
    assert proto.feed(':GI#') == '00#'
    assert proto.feed(':GP#') == '100A#'


def test_halt_stops_mid_move():
    proto, stepper, pulser, _ = make(start_position=0x1000)
    proto.feed(':SN1020#:FG#')
    pulser.tick(5)
    assert proto.feed(':FQ#') == ''
    assert proto.feed(':GI#') == '00#'
    assert proto.feed(':GP#') == '1005#'
    assert proto.feed(':GN#') == '1005#'


def test_set_position_syncs_without_moving():
    proto, stepper, pulser, _ = make(start_position=0x1000)
    assert proto.feed(':SP2500#') == ''
    assert proto.feed(':GP#') == '2500#'
    assert proto.feed(':GN#') == '2500#'
    assert pulser.pulses == 0


def test_set_position_ignored_while_moving():
    proto, stepper, pulser, _ = make(start_position=0x1000)
    proto.feed(':SN1010#:FG#')
    pulser.tick(2)
    assert proto.feed(':SP0000#') == ''
    assert stepper.position == 0x1002


def test_temperature_encoding_positive_negative_and_missing():
    proto_pos, *_ = make(sensor=FakeSensor(20.0))
    assert proto_pos.feed(':C#:GT#') == '0028#'   # 20.0 * 2 = 40 = 0x0028

    proto_half, *_ = make(sensor=FakeSensor(12.5))
    assert proto_half.feed(':GT#') == '0019#'     # 12.5 * 2 = 25 = 0x0019

    proto_neg, *_ = make(sensor=FakeSensor(-5.0))
    assert proto_neg.feed(':GT#') == 'FFF6#'      # -10 in 16-bit two's complement

    proto_none, *_ = make(sensor=None)
    assert proto_none.feed(':GT#') == '0000#'

    proto_err, *_ = make(sensor=FakeSensor(error=RuntimeError('stale')))
    assert proto_err.feed(':GT#') == '0000#'


def test_speed_half_step_and_coeff_state():
    proto, *_ = make()
    assert proto.feed(':GD#') == '02#'
    assert proto.feed(':SD08#:GD#') == '08#'
    assert proto.feed(':GH#') == '00#'
    assert proto.feed(':SH#:GH#') == 'FF#'
    assert proto.feed(':SF#:GH#') == '00#'
    assert proto.feed(':GC#') == '02#'
    assert proto.feed(':SC04#:GC#') == '04#'


def test_chunked_input_and_noise_are_handled():
    proto, *_ = make(start_position=0x0042)
    assert proto.feed('junk\r\n:G') == ''
    assert proto.feed('P') == ''
    assert proto.feed('#') == '0042#'


def test_position_clamped_to_max_step_and_16_bit():
    proto, stepper, pulser, _ = make(start_position=50000, max_step=100000)
    stepper.set_position(80000)
    assert proto.feed(':GP#') == 'FFFF#'          # MoonLite protocol is 16-bit max

    proto2, stepper2, pulser2, _ = make(start_position=100, max_step=500)
    proto2.feed(':SNFFFF#:FG#')
    pulser2.tick(1000)
    assert stepper2.position == 500


def test_malformed_and_unknown_commands_do_not_crash():
    proto, *_ = make(start_position=0x0100)
    assert proto.feed(':SNZZZZ#:SPZZZZ#:XX#:##') == ''
    assert proto.feed(':' + 'A' * 50 + '#:GP#') == '0100#'
