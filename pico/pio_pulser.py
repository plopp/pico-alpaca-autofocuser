"""Hardware STEP pulse generator using a single RP2350 PIO state machine.

Runs the STEP pin purely in hardware at exact frequency (2500 PIO cycles per step),
so Wi-Fi, HTTP requests and garbage collection cannot cause pulse jitter.
"""
import rp2
from machine import Pin

CYCLES_PER_STEP = 2500          # 1..5000 steps/s -> 2.5 kHz..12.5 MHz SM clock


@rp2.asm_pio(set_init=rp2.PIO.OUT_LOW)
def _step_pio():
    label('step')
    set(pins, 1)        [19]    # 20 cycles STEP high (>= 1.6 us at 5000 steps/s)
    set(pins, 0)        [26]    # 27 cycles STEP low
    jmp(x_dec, 'd')             # 1 cycle: x -= 1 right after the rising edge
    label('d')
    set(y, 30)                  # 1 cycle
    label('delay')
    nop()               [31]    # 32 cycles
    nop()               [31]    # 32 cycles
    jmp(y_dec, 'delay') [14]    # 15 cycles -> 31 * 79 = 2449 cycles
    jmp(not_x, 'done')          # 1 cycle: all steps emitted?
    jmp('step')                 # 1 cycle -> 2500 cycles per step exact
    label('done')
    irq(rel(0))                 # notify CPU that the move finished
    label('park')
    jmp('park')                 # idle until the next move restarts the SM


class PioPulser:
    """Emits an exact number of hardware-timed STEP pulses on a single GPIO pin."""

    def __init__(self, step_pin, sm_id=0):
        self._pin = Pin(step_pin)
        self._sm = rp2.StateMachine(sm_id, _step_pio,
                                    freq=800 * CYCLES_PER_STEP, set_base=self._pin)
        self._sm.irq(self._handle_irq)
        self._freq = 800
        self._total = 0
        self._active = False
        self._on_done = None

    def _read_x(self):
        sm = self._sm
        while sm.rx_fifo():
            sm.get()
        sm.exec('mov(isr, x)')
        sm.exec('push(noblock)')
        return sm.get()

    def _handle_irq(self, sm):
        if not self._active:
            return
        self._active = False
        if self._on_done is not None:
            self._on_done()

    def start(self, steps, freq, on_done=None):
        sm = self._sm
        sm.active(0)
        if freq != self._freq:
            sm.init(_step_pio, freq=freq * CYCLES_PER_STEP, set_base=self._pin)
            sm.irq(self._handle_irq)
            self._freq = freq
        else:
            sm.restart()
        self._total = steps
        self._on_done = on_done
        self._active = True
        sm.put(steps)
        sm.exec('pull()')
        sm.exec('mov(x, osr)')
        sm.active(1)

    def steps_done(self):
        if not self._active:
            return self._total
        return self._total - self._read_x()

    def stop(self):
        sm = self._sm
        sm.active(0)
        sm.exec('set(pins, 0)')
        if not self._active:
            return 0
        self._active = False
        done = self._total - self._read_x()
        sm.restart()
        return done
