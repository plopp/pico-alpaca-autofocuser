"""Hardware STEP pulse generator with smooth trapezoidal acceleration ramp.

Uses a single RP2350 PIO state machine at 10 MHz (exact integer divider of 150 MHz,
0 ns pulse jitter). Each FIFO word encodes one constant-speed segment:
  - bits 0..9:   steps - 1  (1..1024 steps)
  - bits 10..29: delay      (step period = delay + 24 cycles of 10 MHz)
  - word 0:      end-of-move sentinel (triggers completion IRQ and parks SM)

Up to 4 segments (~50+ ms of ramp, >2 s of cruise) sit in the TX FIFO at once, so Wi-Fi,
HTTP requests and garbage collection can never disturb pulse timing.
"""

SM_HZ = 10_000_000              # 150 MHz / 15: exact integer clock divider
OVERHEAD = 24                   # PIO cycles per step outside the delay loop
MAX_SEG_STEPS = 512             # keeps progress reporting responsive on long moves
MAX_DELAY = (1 << 20) - 1
START_SPEED = 100               # steps/s at start and end of every move
ACCEL = 3000                    # steps/s^2 (~0.23 s ramp from 100 to 800 steps/s)
STAGE_MS = 12                   # target duration of each ramp stage


def _pack(count, delay):
    return (count - 1) | (delay << 10)


def _delay_for(speed):
    d = SM_HZ // max(10, speed) - OVERHEAD
    return 1 if d < 1 else (MAX_DELAY if d > MAX_DELAY else d)


def _isqrt(n):
    if n <= 0:
        return 0
    x = n
    y = (x + 1) >> 1
    while y < x:
        x = y
        y = (x + n // x) >> 1
    return x


def build_ramp(total_steps, cruise_freq, start_speed=START_SPEED, accel=ACCEL):
    """Build [(count, word), ...] for a smooth trapezoidal (or triangular) move."""
    if total_steps <= 0:
        return []
    vmax = max(10, int(cruise_freq))
    v0 = min(start_speed, vmax)

    # Ramp-up stages: v(k) = sqrt(v0^2 + 2*a*k), stopping cleanly within half the move
    up = []
    if vmax > v0 and total_steps >= 2:
        half = total_steps // 2
        v0_sq = v0 * v0
        a2 = 2 * accel
        k = 0
        while k < half:
            v = _isqrt(v0_sq + a2 * k)
            if v >= vmax:
                break
            n = max(1, v * STAGE_MS // 1000)
            if k + n > half:
                n = half - k
            v_mid = min(vmax, _isqrt(v0_sq + a2 * (k + n // 2)))
            up.append((n, _pack(n, _delay_for(v_mid))))
            k += n

    ramp_steps = sum(n for n, _ in up)
    cruise_steps = total_steps - 2 * ramp_steps

    segs = list(up)
    if cruise_steps > 0:
        d = _delay_for(vmax)
        rem = cruise_steps
        while rem > 0:
            n = MAX_SEG_STEPS if rem > MAX_SEG_STEPS else rem
            segs.append((n, _pack(n, d)))
            rem -= n

    # Symmetric ramp-down
    for item in reversed(up):
        segs.append(item)
    return segs


try:
    import rp2
    from machine import Pin
except ImportError:             # pragma: no cover (CPython unit tests of build_ramp)
    rp2 = None


if rp2 is not None:             # pragma: no cover (runs on Pico hardware)
    @rp2.asm_pio(set_init=rp2.PIO.OUT_LOW, out_shiftdir=rp2.PIO.SHIFT_RIGHT,
                 autopull=False)
    def _step_pio():
        wrap_target()
        pull(block)             # next segment word, or 0 sentinel at end of move
        mov(y, osr)
        jmp(not_y, 'done')
        out(y, 10)              # y = steps - 1
        mov(isr, osr)           # isr = delay (kept across all steps in segment)
        label('step')
        set(pins, 1)    [19]    # 20 cycles = 2.0 us STEP high
        set(pins, 0)            # 1 cycle
        mov(x, isr)             # 1 cycle
        label('delay')
        jmp(x_dec, 'delay')     # delay + 1 cycles
        jmp(y_dec, 'step')      # 1 cycle -> total = delay + 24 cycles/step
        irq(rel(0))             # segment finished -> refill TX FIFO
        wrap()
        label('done')
        irq(rel(0))             # all segments finished
        label('park')
        jmp('park')


class PioPulser:
    """Emits hardware-timed, smoothly ramped STEP pulses on a single GPIO pin."""

    def __init__(self, step_pin, sm_id=0):
        self._pin = Pin(step_pin)
        self._sm = rp2.StateMachine(sm_id, _step_pio, freq=SM_HZ, set_base=self._pin)
        self._sm.irq(self._handle_irq)
        self._total = 0
        self._words = []
        self._counts = []
        self._cum = []
        self._pushed = 0
        self._active = False
        self._on_done = None

    def _fill(self):
        sm = self._sm
        words = self._words
        n = len(words)
        while self._pushed < n and sm.tx_fifo() < 4:
            sm.put(words[self._pushed])
            self._pushed += 1

    def _handle_irq(self, sm):
        if not self._active:
            return
        self._fill()
        if self._pushed >= len(self._words) and sm.tx_fifo() == 0:
            self._active = False
            if self._on_done is not None:
                self._on_done()

    def _clear_tx(self):
        sm = self._sm
        while sm.tx_fifo():
            sm.exec('pull(noblock)')

    def start(self, steps, freq, on_done=None):
        sm = self._sm
        sm.active(0)
        self._clear_tx()
        sm.restart()
        segs = build_ramp(steps, freq)
        counts = []
        words = []
        cum = []
        acc = 0
        for c, w in segs:
            counts.append(c)
            words.append(w)
            acc += c
            cum.append(acc)
        words.append(0)                     # end-of-move sentinel
        self._total = steps
        self._counts = counts
        self._words = words
        self._cum = cum
        self._pushed = 0
        self._on_done = on_done
        self._active = True
        self._fill()
        sm.active(1)

    def steps_done(self):
        if not self._active:
            return self._total
        pulled = self._pushed - self._sm.tx_fifo()
        n_segs = len(self._counts)
        if pulled <= 1:
            return 0
        if pulled > n_segs:
            return self._total
        return self._cum[pulled - 2]

    def stop(self):
        sm = self._sm
        sm.active(0)
        sm.exec('set(pins, 0)')
        if not self._active:
            return 0
        self._active = False
        pulled = self._pushed - sm.tx_fifo()
        n_segs = len(self._counts)
        if pulled <= 0:
            done = 0
        elif pulled > n_segs:
            done = self._total
        else:
            while sm.rx_fifo():
                sm.get()
            sm.exec('mov(isr, y)')
            sm.exec('push(noblock)')
            y = sm.get()
            rem = 0 if y == 0xFFFFFFFF else y
            completed_prev = self._cum[pulled - 2] if pulled >= 2 else 0
            cur = self._counts[pulled - 1]
            done = completed_prev + max(0, cur - rem)
        self._clear_tx()
        sm.restart()
        return done
