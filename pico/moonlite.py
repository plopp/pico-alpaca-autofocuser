"""MoonLite serial protocol over USB (COM port) for NINA / ASCOM MoonLite driver.

Runs alongside the Alpaca HTTP server on the same Stepper and TemperatureSensor,
so the Pico works over Wi-Fi (Alpaca) and over USB (ASCOM MoonLite) at the same time.

Protocol framing: commands are ASCII `:XX#` or `:XXnnnn#`; replies end with `#`
using uppercase hex. Positions are 16-bit (0..65535); temperature is signed 16-bit
in 0.5 C steps.
"""
try:
    import asyncio
except ImportError:          # pragma: no cover
    import uasyncio as asyncio


def _hex4(value):
    return '{:04X}#'.format(value & 0xFFFF)


class MoonliteProtocol:
    """Stateless-framed MoonLite command parser driving a Stepper."""

    def __init__(self, stepper, max_step, sensor=None):
        self._stepper = stepper
        self._max_step = max_step
        self._sensor = sensor
        self._target = stepper.target
        self._speed = '02'          # stepping delay code (02 = fastest)
        self._half = False
        self._coeff = '02'
        self._buf = ''
        self._in_cmd = False

    def feed(self, text):
        """Feed incoming characters; return concatenated reply string (may be empty)."""
        replies = []
        for ch in text:
            if ch == ':':
                self._buf = ''
                self._in_cmd = True
            elif ch == '#' and self._in_cmd:
                self._in_cmd = False
                reply = self._handle(self._buf)
                if reply:
                    replies.append(reply)
                self._buf = ''
            elif self._in_cmd:
                if len(self._buf) < 32:
                    self._buf += ch
                else:
                    self._in_cmd = False
                    self._buf = ''
        return ''.join(replies)

    def _clamp(self, pos):
        return max(0, min(self._max_step, pos))

    def _read_temp_raw(self):
        if self._sensor is None:
            return 0
        try:
            return int(round(self._sensor.read() * 2)) & 0xFFFF
        except Exception:
            return 0

    def _handle(self, cmd):
        if not cmd:
            return None
        op = cmd[:2]
        arg = cmd[2:]

        if op == 'GP':
            return _hex4(min(65535, self._stepper.position))
        if op == 'GN':
            return _hex4(min(65535, self._target))
        if op == 'SN':
            try:
                self._target = self._clamp(int(arg, 16))
            except ValueError:
                pass
            return None
        if op == 'SP':
            try:
                pos = self._clamp(int(arg, 16))
                self._stepper.set_position(pos)
                self._target = pos
            except ValueError:
                pass
            return None
        if op == 'FG':
            self._stepper.move_to(self._clamp(self._target))
            return None
        if op == 'FQ':
            self._stepper.halt()
            self._target = self._stepper.position
            return None
        if op == 'GI':
            return '01#' if self._stepper.is_moving else '00#'
        if op == 'GT':
            return _hex4(self._read_temp_raw())
        if op == 'GD':
            return self._speed + '#'
        if op == 'SD':
            if len(arg) == 2:
                self._speed = arg.upper()
            return None
        if op == 'GH':
            return 'FF#' if self._half else '00#'
        if op == 'SF':
            self._half = False
            return None
        if op == 'SH':
            self._half = True
            return None
        if op == 'GB':
            return '00#'
        if op == 'GV':
            return '10#'
        if op == 'GC':
            return self._coeff + '#'
        if op == 'SC':
            if len(arg) == 2:
                self._coeff = arg.upper()
            return None
        # :C# (start temp conversion), :POxx# (temp offset), :+# / :-# (temp comp): no-op
        return None


async def run_moonlite(stepper, max_step, sensor=None):  # pragma: no cover
    """Poll USB serial (sys.stdin) for MoonLite commands without blocking asyncio."""
    import select
    import sys

    proto = MoonliteProtocol(stepper, max_step, sensor)
    poller = select.poll()
    poller.register(sys.stdin, select.POLLIN)

    while True:
        chunks = []
        while poller.poll(0):
            ch = sys.stdin.read(1)
            if not ch:
                break
            chunks.append(ch)
        if chunks:
            reply = proto.feed(''.join(chunks))
            if reply:
                sys.stdout.write(reply)
        await asyncio.sleep(0.02)
