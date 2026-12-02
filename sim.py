"""Desktop simulator: the Pico focuser app on CPython with simulated hardware.

    python3 sim.py [port]

Then point ConformU (or NINA) at http://localhost:5555/api/v1/focuser/0.
"""
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pico'))

from alpaca import create_app  # noqa: E402
from moonlite import MoonliteProtocol  # noqa: E402
from settings import load_settings  # noqa: E402
from state import FocuserState  # noqa: E402
from stepper import Stepper  # noqa: E402

PICO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pico')


class SimPin:
    def __init__(self, value=0):
        self._value = value

    def value(self, v=None):
        if v is None:
            return self._value
        self._value = v


class SimPulser:
    """PioPulser look-alike that emits steps from a background thread."""

    def __init__(self):
        self._generation = 0
        self._done = 0

    def start(self, steps, freq, on_done=None):
        self._generation += 1
        generation = self._generation
        self._done = 0

        def run():
            for _ in range(steps):
                time.sleep(1.0 / freq)
                if self._generation != generation:
                    return
                self._done += 1
            if self._generation == generation and on_done is not None:
                on_done()

        threading.Thread(target=run, daemon=True).start()

    def steps_done(self):
        return self._done

    def stop(self):
        self._generation += 1
        return self._done


class SimSensor:
    """A DS18B20 that always reads 12.5 C."""
    available = True

    def read(self):
        return 12.5


def start_moonlite_pty(stepper, max_step, sensor):
    """Expose a virtual serial port speaking MoonLite (Linux/macOS)."""
    try:
        import pty
        import termios
    except ImportError:
        return None
    master, slave = pty.openpty()
    attrs = termios.tcgetattr(slave)
    attrs[3] &= ~(termios.ECHO | termios.ICANON)
    termios.tcsetattr(slave, termios.TCSANOW, attrs)
    name = os.ttyname(slave)
    proto = MoonliteProtocol(stepper, max_step, sensor)

    def serve():
        while True:
            try:
                data = os.read(master, 64)
            except OSError:
                time.sleep(0.05)
                continue
            if not data:
                time.sleep(0.05)
                continue
            reply = proto.feed(data.decode('ascii', errors='ignore'))
            if reply:
                os.write(master, reply.encode('ascii'))

    threading.Thread(target=serve, daemon=True).start()
    return name


def main():
    settings = load_settings(os.path.join(PICO_DIR, 'config.toml'), os.devnull)
    port = int(sys.argv[1]) if len(sys.argv) > 1 else settings['port']
    stepper = Stepper(SimPulser(), SimPin(), SimPin(1),
                      settings['steps_per_sec'], settings['start_position'],
                      settings['max_step'], settings['reverse'],
                      settings['hold_when_idle'])
    # Settings saved from the page go to a temp copy, never to pico/config.toml
    import shutil
    import tempfile
    config_copy = os.path.join(tempfile.mkdtemp(), 'config.toml')
    shutil.copy(os.path.join(PICO_DIR, 'config.toml'), config_copy)
    sensor = SimSensor()
    state = FocuserState(settings, sensor=sensor, settings_path=config_copy,
                         restart=lambda: print('(simulator: restart requested)'))
    app = create_app(stepper, settings, '5049434f-4643-5352-0000-000000000000',
                     lambda: '127.0.0.1', state=state)
    tty = start_moonlite_pty(stepper, settings['max_step'], sensor)
    if tty:
        print('Simulated MoonLite serial on {}'.format(tty), flush=True)
    print('Simulated focuser on http://localhost:{}/api/v1/focuser/0'.format(port), flush=True)
    app.run(host='0.0.0.0', port=port)


if __name__ == '__main__':
    main()
