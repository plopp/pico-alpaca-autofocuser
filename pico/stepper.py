"""Hardware-timed stepper for a STEP/DIR/EN driver (TMC2209).

A pulser (PioPulser on the Pico) generates the STEP pulses in hardware so HTTP
requests, Wi-Fi and garbage collection cannot cause jitter. Pins and the pulser
are passed in, so the same code runs on the desktop with fakes for testing.
"""


class Stepper:
    def __init__(self, pulser, dir_pin, en_pin, steps_per_sec,
                 start_position, max_step, reverse=False, hold_when_idle=True):
        self._pulser = pulser
        self._dir = dir_pin
        self._en = en_pin
        self._freq = steps_per_sec
        self._max_step = max_step
        self._reverse = reverse
        self._hold = hold_when_idle
        self._position = start_position   # committed position (move start while moving)
        self._target = start_position
        self._dir_sign = 0                # +1 or -1 while moving
        self._running = False
        self._enabled = False
        self._release = False             # switch the driver off when the current move ends
        self._en.value(1)                 # Active low: start with the driver off

    @property
    def position(self):
        if self._running:
            return self._position + self._dir_sign * self._pulser.steps_done()
        return self._position

    @property
    def target(self):
        return self._target

    @property
    def is_moving(self):
        return self._running

    @property
    def enabled(self):
        return self._enabled

    def enable(self):
        self._en.value(0)
        self._enabled = True

    def hold(self):
        """A client took over: power the driver and cancel any pending switch-off."""
        self.enable()
        self._release = False

    def disable(self):
        self.halt()
        self._en.value(1)
        self._enabled = False

    def set_position(self, position):
        """Redefine where the focuser is, without moving."""
        if self._running:
            raise ValueError('cannot set the position while moving')
        if position < 0 or position > self._max_step:
            raise ValueError('position out of range')
        self._position = position
        self._target = position

    def configure(self, steps_per_sec, reverse, hold_when_idle):
        if self._running:
            raise ValueError('cannot change settings while moving')
        self._freq = steps_per_sec
        self._reverse = reverse
        self._hold = hold_when_idle

    def move_to(self, target, release=False):
        """Move to target. release=True switches the driver off again when the move ends
        (used for manual moves while no client holds the focuser)."""
        if target < 0 or target > self._max_step:
            raise ValueError('target out of range')
        was_running = self._running
        if was_running:
            delta_from_start = target - self._position
            if (delta_from_start * self._dir_sign > 0
                    and hasattr(self._pulser, 'retarget')
                    and self._pulser.retarget(abs(delta_from_start), self._freq)):
                self._target = target
                self._release = release
                return
            self._stop_motion()
        delta = target - self._position
        self._target = target
        if delta == 0:
            if was_running and (release or not self._hold):
                self._switch_off()
            return
        self._release = release
        if not self._enabled:             # hold_when_idle=False switched it off
            self.enable()
        up = delta > 0
        self._dir_sign = 1 if up else -1
        self._dir.value(1 if up != self._reverse else 0)
        self._running = True
        self._pulser.start(abs(delta), self._freq, self._on_done)

    def halt(self):
        if self._running:
            self._stop_motion()
        self._target = self._position
        if self._release:
            self._switch_off()

    def _stop_motion(self):
        self._running = False
        done = self._pulser.stop()
        self._position += self._dir_sign * done

    def _on_done(self):
        if not self._running:
            return
        self._position = self._target
        self._running = False
        if self._release or not self._hold:
            self._switch_off()

    def _switch_off(self):
        self._en.value(1)
        self._enabled = False
        self._release = False
