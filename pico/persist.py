"""Keeps the focus position in flash so a watchdog or software reset doesn't lose it.

The position is written while the focuser rests, and at most every `moving_s` seconds during
a move, and only when it changed (flash wear). It is restored only after a reset the board did
to itself; after a power cycle the user may have turned the focuser by hand, so the usual
start position applies.
"""
import asyncio
import os
import time


class PositionStore:
    def __init__(self, stepper, path='position.txt', moving_s=5, clock=time.time):
        self._stepper = stepper
        self._path = path
        self._moving_s = moving_s
        self._clock = clock
        self._saved = None
        self._saved_at = None

    def load(self, max_step):
        """The saved position, or None if there is none or it is unusable."""
        try:
            with open(self._path) as f:
                value = int(f.read().strip())
        except (OSError, ValueError):
            return None
        return value if 0 <= value <= max_step else None

    def save_if_due(self):
        position = self._stepper.position
        if position == self._saved:
            return False
        now = self._clock()
        if (self._stepper.is_moving and self._saved_at is not None
                and now - self._saved_at < self._moving_s):
            return False
        try:
            with open(self._path + '.tmp', 'w') as f:
                f.write(str(position))
            os.rename(self._path + '.tmp', self._path)
        except OSError as e:             # a full or broken flash must not stop the focuser
            print('[persist] save failed:', repr(e))
            return False
        self._saved, self._saved_at = position, now
        return True

    async def run(self, interval=1):
        while True:
            try:
                self.save_if_due()
            except Exception as e:
                print('[persist] error:', repr(e))
            await asyncio.sleep(interval)
