"""main.py startup order and crash handling, with fake machine/network modules."""
import asyncio
import sys
import types

import pytest


class Stop(BaseException):
    """Ends an endless loop in a test without being caught by `except Exception`."""


@pytest.fixture
def main_module(monkeypatch):
    events = []

    machine = types.ModuleType('machine')

    class Pin:
        OUT = 1

        def __init__(self, ident, mode=None, value=None):
            self.ident = ident
            events.append(('pin', ident, value))

        def value(self, v=None):
            if v is not None:
                events.append(('pin_value', self.ident, v))

        def on(self):
            pass

        def off(self):
            pass

        def toggle(self):
            pass

    class Timer:
        PERIODIC = 1

        def __init__(self, ident=-1):
            pass

        def init(self, **kw):
            pass

        def deinit(self):
            pass

    machine.Pin = Pin
    machine.Timer = Timer
    machine.unique_id = lambda: bytes(range(8))
    machine.reset = lambda: events.append(('reset',))
    machine.PWRON_RESET, machine.WDT_RESET = 1, 3
    machine.cause = machine.PWRON_RESET
    machine.reset_cause = lambda: machine.cause

    class WDT:
        def __init__(self, timeout):
            events.append(('wdt', timeout))

        def feed(self):
            events.append(('feed',))

    machine.WDT = WDT

    network = types.ModuleType('network')
    network.STA_IF = 0
    network.hostname = lambda name: None

    class WLAN:
        PM_NONE = 0

        def __init__(self, iface):
            self._connected = False

        def active(self, on):
            pass

        def config(self, **kw):
            pass

        def connect(self, ssid, password):
            events.append(('wifi_connect',))
            self._connected = True

        def isconnected(self):
            return self._connected

        def status(self):
            return 3

        def ifconfig(self):
            return ('10.0.0.2', '', '', '')

        def disconnect(self):
            pass

    network.WLAN = WLAN

    pio_pulser = types.ModuleType('pio_pulser')

    class PioPulser:
        def __init__(self, step_pin, sm_id=0):
            events.append(('pulser', step_pin))

        def start(self, steps, freq, on_done=None):
            pass

        def steps_done(self):
            return 0

        def stop(self):
            return 0

    pio_pulser.PioPulser = PioPulser

    monkeypatch.setitem(sys.modules, 'pio_pulser', pio_pulser)
    monkeypatch.setitem(sys.modules, 'machine', machine)
    monkeypatch.setitem(sys.modules, 'network', network)
    sys.modules.pop('main', None)
    import main
    monkeypatch.setattr(main.time, 'sleep', lambda s: None)
    from settings import load_settings
    settings = load_settings('/nonexistent', '/nonexistent')
    settings['wifi_ssid'], settings['wifi_password'] = 'home', 'pw'
    monkeypatch.setattr(main, 'load_settings', lambda: settings)
    main.machine_module = machine
    yield main, events
    sys.modules.pop('main', None)


def test_importing_main_does_not_start(main_module):
    main, events = main_module
    assert events == []


def test_driver_disabled_before_wifi(main_module, monkeypatch):
    main, events = main_module
    monkeypatch.setattr(main.asyncio, 'run', lambda coro: (coro.close(), (_ for _ in ()).throw(Stop()))[1])
    with pytest.raises(Stop):
        main.main()
    en_index = events.index(('pin', 21, 1))
    assert en_index < events.index(('wifi_connect',))


def test_server_crash_resets_board(main_module, monkeypatch):
    main, events = main_module

    def crash(coro):
        coro.close()
        raise RuntimeError('boom')

    monkeypatch.setattr(main.asyncio, 'run', crash)
    main.main()
    assert events[-1] == ('reset',)
    assert ('pin_value', 21, 1) in events          # driver switched off first


def test_ctrl_c_does_not_reset(main_module, monkeypatch):
    main, events = main_module

    def interrupt(coro):
        coro.close()
        raise KeyboardInterrupt

    monkeypatch.setattr(main.asyncio, 'run', interrupt)
    with pytest.raises(KeyboardInterrupt):
        main.main()
    assert ('reset',) not in events


def test_watchdog_survives_connect_error(main_module):
    main, _ = main_module
    calls = []

    class FlakyWlan:
        def isconnected(self):
            return False

        def connect(self, ssid, password):
            calls.append(1)
            if len(calls) == 1:
                raise OSError('wifi chip busy')
            if len(calls) == 3:
                raise Stop()

    class Led:
        def on(self):
            pass

        def off(self):
            pass

    with pytest.raises(Stop):
        asyncio.run(main.wifi_watchdog(FlakyWlan(), {'wifi_ssid': 'a', 'wifi_password': 'b'},
                                       Led(), interval=0))
    assert len(calls) == 3


class Led:
    def on(self):
        pass

    def off(self):
        pass


def test_watchdog_started_with_the_setting(main_module, monkeypatch):
    main, events = main_module
    monkeypatch.setattr(main.asyncio, 'run', lambda coro: coro.close())
    main.main()
    assert ('wdt', 8000) in events


def test_watchdog_off_when_zero(main_module, monkeypatch):
    main, events = main_module
    settings = main.load_settings()
    settings['watchdog_s'] = 0
    monkeypatch.setattr(main.asyncio, 'run', lambda coro: coro.close())
    main.main()
    assert not any(e[0] == 'wdt' for e in events)


def test_feed_watchdog_feeds_repeatedly(main_module):
    main, events = main_module
    fed = []

    class Wdt:
        def feed(self):
            fed.append(1)
            if len(fed) == 3:
                raise Stop()

    with pytest.raises(Stop):
        asyncio.run(main.feed_watchdog(Wdt(), period=0))
    assert len(fed) == 3


def test_position_resumes_after_a_self_reset_only(main_module, monkeypatch, tmp_path):
    main, events = main_module
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'position.txt').write_text('12345')
    started = []
    monkeypatch.setattr(main.asyncio, 'run', lambda coro: coro.close())
    monkeypatch.setattr(main, 'create_app',
                        lambda stepper, *a, **k: started.append(stepper.position))
    main.main()                                         # power-up: the usual start position
    assert started == [50000]
    main.machine.cause = main.machine.WDT_RESET
    main.main()
    assert started == [50000, 12345]


def test_unusable_saved_position_is_ignored(main_module, monkeypatch, tmp_path):
    main, events = main_module
    monkeypatch.chdir(tmp_path)
    started = []
    monkeypatch.setattr(main.asyncio, 'run', lambda coro: coro.close())
    monkeypatch.setattr(main, 'create_app',
                        lambda stepper, *a, **k: started.append(stepper.position))
    main.machine.cause = main.machine.WDT_RESET
    for text in ('', 'abc', '-5', '999999'):
        (tmp_path / 'position.txt').write_text(text)
        main.main()
    assert started == [50000] * 4


class RadioWlan:
    def __init__(self, up_after=None):
        self.log, self.checks, self.up_after = [], 0, up_after

    def isconnected(self):
        return self.up_after is not None and self.checks > self.up_after

    def ifconfig(self):
        return ('10.0.0.2', '', '', '')

    def connect(self, ssid, password):
        self.log.append('connect')
        self.checks += 1

    def disconnect(self):
        self.log.append('disconnect')

    def active(self, on):
        self.log.append('active' if on else 'inactive')

    def config(self, **kw):
        self.log.append('config')


def _run_watchdog(main, wlan, checks):
    class Counted(Led):
        n = 0

        def off(self):
            Counted.n += 1
            if Counted.n >= checks:
                raise Stop()

    with pytest.raises(Stop):
        asyncio.run(main.wifi_watchdog(wlan, {'wifi_ssid': 'a', 'wifi_password': 'b'},
                                       Counted(), interval=0))


def test_interface_rebuilt_only_after_a_long_outage_then_backs_off(main_module):
    main, _ = main_module
    wlan = RadioWlan()
    _run_watchdog(main, wlan, 10)
    assert 'inactive' not in wlan.log                # 9 reconnects, no rebuild yet
    wlan = RadioWlan()
    _run_watchdog(main, wlan, 11)
    assert wlan.log.count('inactive') == 1
    assert wlan.log[-5:] == ['disconnect', 'inactive', 'active', 'config', 'connect']
    wlan = RadioWlan()
    _run_watchdog(main, wlan, 30)                    # next rebuild only 20 checks after the first
    assert wlan.log.count('inactive') == 1
    wlan = RadioWlan()
    _run_watchdog(main, wlan, 31)
    assert wlan.log.count('inactive') == 2


def test_wifi_without_an_ip_counts_as_down(main_module):
    main, _ = main_module

    class NoIp(RadioWlan):
        def isconnected(self):
            return True

        def ifconfig(self):
            return ('0.0.0.0', '', '', '')

    assert main.wifi_up(NoIp()) is False
    assert main.wifi_up(RadioWlan(up_after=-1)) is True
