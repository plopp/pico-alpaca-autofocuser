#!/usr/bin/env python3
"""Live MoonLite serial conformance check against the Pico over USB.

Usage:
    .venv/bin/python tools/moonlite_check.py [/dev/ttyACM0]

Exercises the full command sequence used by the ASCOM MoonLite driver in NINA
and returns the motor to its starting position when done.
"""
import sys
import time

import serial


def run_check(port='/dev/ttyACM0', baud=9600):
    ser = serial.Serial(port, baud, timeout=1.0)
    time.sleep(0.15)
    ser.reset_input_buffer()

    timings = []

    def send(cmd, expect_reply=True):
        t0 = time.perf_counter()
        ser.write(cmd.encode('ascii'))
        ser.flush()
        if not expect_reply:
            return ''
        reply = ser.read_until(b'#').decode('ascii', errors='replace')
        dt_ms = (time.perf_counter() - t0) * 1000
        timings.append((cmd, dt_ms))
        if not reply.endswith('#'):
            raise AssertionError('Timeout / bad reply to {}: {!r}'.format(cmd, reply))
        return reply

    def check(label, cond, detail=''):
        status = 'OK  ' if cond else 'FAIL'
        print('{:<32} {}  {}'.format(label, status, detail))
        if not cond:
            raise AssertionError('{} failed ({})'.format(label, detail))

    def wait_idle(timeout=15.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if send(':GI#') == '00#':
                return True
            time.sleep(0.05)
        return False

    try:
        # 1. Identity & state queries
        gv = send(':GV#')
        check('Firmware version (:GV#)', len(gv) == 3 and gv.endswith('#'), gv)
        gb = send(':GB#')
        check('Backlight (:GB#)', gb == '00#', gb)
        gi = send(':GI#')
        check('Idle before test (:GI#)', gi == '00#', gi)

        # 2. Stepping delay, half-step mode, temperature coefficient
        gd = send(':GD#')
        check('Get speed (:GD#)', len(gd) == 3, gd)
        send(':SD04#', False)
        check('Set/get speed (:SD04#)', send(':GD#') == '04#')
        send(':SD' + gd, False)

        send(':SH#', False)
        check('Half-step mode (:SH#/:GH#)', send(':GH#') == 'FF#')
        send(':SF#', False)
        check('Full-step mode (:SF#/:GH#)', send(':GH#') == '00#')

        gc = send(':GC#')
        send(':SC04#', False)
        check('Temp coeff (:SC04#/:GC#)', send(':GC#') == '04#')
        send(':SC' + gc, False)

        # 3. Temperature
        send(':C#', False)
        gt = send(':GT#')
        raw = int(gt[:-1], 16)
        temp_c = (raw - 65536 if raw >= 32768 else raw) / 2.0
        check('Temperature (:C#/:GT#)', len(gt) == 5, '{} ({:.1f} C)'.format(gt, temp_c))

        # 4. Position & absolute move (+200 steps)
        start = int(send(':GP#')[:-1], 16)
        check('Read start position (:GP#)', 0 <= start <= 65535, str(start))
        delta = 200 if start + 200 <= 65535 else -200
        target = start + delta
        send(':SN{:04X}#'.format(target), False)
        check('Read target (:GN#)', int(send(':GN#')[:-1], 16) == target, str(target))
        check('Not moving before :FG#', send(':GI#') == '00#')

        send(':FG#', False)
        moving_seen = send(':GI#') == '01#'
        check('Moving after :FG# (:GI#)', moving_seen)
        check('Move completes', wait_idle())
        pos = int(send(':GP#')[:-1], 16)
        check('Arrived at target (:GP#)', pos == target, '{} == {}'.format(pos, target))

        # 5. Mid-move halt (:FQ#)
        halt_target = start + 2 * delta if 0 <= start + 2 * delta <= 65535 else start
        send(':SN{:04X}#'.format(halt_target), False)
        send(':FG#', False)
        time.sleep(0.06)
        send(':FQ#', False)
        check('Stopped after :FQ# (:GI#)', send(':GI#') == '00#')
        halted_pos = int(send(':GP#')[:-1], 16)
        time.sleep(0.08)
        settled_pos = int(send(':GP#')[:-1], 16)
        check('Halt holds position', halted_pos == settled_pos and halted_pos != halt_target,
              'stopped at {} (target was {})'.format(halted_pos, halt_target))

        # 6. Sync position (:SP#) without moving, then restore
        sync_test = 12345 if halted_pos != 12345 else 12346
        send(':SP{:04X}#'.format(sync_test), False)
        check('Sync position (:SP#)', int(send(':GP#')[:-1], 16) == sync_test)
        send(':SP{:04X}#'.format(halted_pos), False)

        # 7. Return to original start position
        send(':SN{:04X}#'.format(start), False)
        send(':FG#', False)
        check('Return to start completes', wait_idle())
        end = int(send(':GP#')[:-1], 16)
        check('Back at start position', end == start, '{} == {}'.format(end, start))

        avg_ms = sum(t for _, t in timings) / len(timings)
        max_cmd, max_ms = max(timings, key=lambda x: x[1])
        print('\nALL CHECKS PASSED ({} replies, avg {:.1f} ms, max {:.1f} ms on {})'.format(
            len(timings), avg_ms, max_ms, max_cmd))
    finally:
        ser.close()


if __name__ == '__main__':
    run_check(sys.argv[1] if len(sys.argv) > 1 else '/dev/ttyACM0')
