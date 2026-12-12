"""Runs at power-up: join Wi-Fi, then serve the Alpaca focuser and discovery.

Stop it from the REPL with Ctrl-C.
"""
import asyncio
import gc
import time

import machine
import network
from machine import Pin

from alpaca import create_app
from discovery import run_discovery
from moonlite import run_moonlite
from persist import PositionStore
from pio_pulser import PioPulser
from settings import load_settings
from state import FocuserState
from stepper import Stepper
from temperature import TemperatureSensor

WIFI_RETRY_S = 10
WIFI_CHECK_S = 30
WIFI_REBUILD_AFTER = 10      # bad checks in a row (5 min) before the Wi-Fi interface is rebuilt
WIFI_REBUILD_MAX_GAP = 120   # then again after 10, 20, 40 ... checks, at most this many
WDT_FEED_S = 2


def unique_id():
    """Stable GUID-shaped ID from the RP2350's 8-byte board ID."""
    h = ''.join('{:02x}'.format(b) for b in machine.unique_id())
    return '5049434f-4643-5352-{}-{}'.format(h[:4], h[4:16])


def connect_wifi(wlan, settings, led):
    """Block until connected, retrying every WIFI_RETRY_S. LED blinks meanwhile."""
    while not wlan.isconnected():
        print('[main] Connecting to Wi-Fi "{}"...'.format(settings['wifi_ssid']))
        wlan.connect(settings['wifi_ssid'], settings['wifi_password'])
        deadline = time.time() + WIFI_RETRY_S
        while not wlan.isconnected() and time.time() < deadline:
            led.toggle()
            time.sleep(0.25)
        if not wlan.isconnected():
            print('[main] Wi-Fi failed (status {}), retrying'.format(wlan.status()))
            wlan.disconnect()
    led.on()
    print('[main] Wi-Fi connected, IP address', wlan.ifconfig()[0])


def wifi_up(wlan):
    """Associated and holding an IP address."""
    return wlan.isconnected() and wlan.ifconfig()[0] not in ('', '0.0.0.0')


def rebuild_wifi(wlan, settings):
    """Switch the radio off and on, for a link that reconnecting doesn't revive."""
    wlan.disconnect()
    wlan.active(False)
    wlan.active(True)
    pm_none = getattr(network.WLAN, 'PM_NONE', None)
    if pm_none is not None:
        wlan.config(pm=pm_none)
    wlan.connect(settings['wifi_ssid'], settings['wifi_password'])


async def wifi_watchdog(wlan, settings, led, interval=WIFI_CHECK_S):
    """Reconnects when the link is down. Only after WIFI_REBUILD_AFTER bad checks in a row
    does it rebuild the interface, then backs off, so a router that is off or rebooting
    isn't hammered. Never resets the board: that would lose the focus position."""
    bad, next_rebuild, gap = 0, WIFI_REBUILD_AFTER, WIFI_REBUILD_AFTER
    started = time.time()
    while True:
        await asyncio.sleep(interval)
        try:
            gc.collect()
            if wifi_up(wlan):
                if bad:
                    print('[main] Wi-Fi back after {} checks'.format(bad))
                bad, next_rebuild, gap = 0, WIFI_REBUILD_AFTER, WIFI_REBUILD_AFTER
                led.on()
            else:
                bad += 1
                led.off()
                if bad >= next_rebuild:
                    print('[main] Wi-Fi down for {} checks, rebuilding the interface'.format(bad))
                    rebuild_wifi(wlan, settings)
                    gap = min(gap * 2, WIFI_REBUILD_MAX_GAP)
                    next_rebuild = bad + gap
                else:
                    print('[main] Wi-Fi lost, reconnecting')
                    wlan.connect(settings['wifi_ssid'], settings['wifi_password'])
            print('[main] up {} s, free {} bytes'.format(int(time.time() - started),
                                                          getattr(gc, 'mem_free', lambda: -1)()))
        except Exception as e:      # Never let a Wi-Fi hiccup stop the server
            print('[main] Wi-Fi watchdog error:', repr(e))


async def feed_watchdog(wdt, period=WDT_FEED_S):
    """Feeds the hardware watchdog from the event loop, so a frozen loop resets the board."""
    while True:
        wdt.feed()
        await asyncio.sleep(period)


async def serve(app, port, wlan, settings, led, sensor=None, stepper=None, wdt=None,
                store=None):
    tasks = [app.start_server(host='0.0.0.0', port=port), run_discovery(port)]
    if wdt is not None:
        tasks.append(feed_watchdog(wdt))
    if store is not None:
        tasks.append(store.run())
    if stepper is not None:
        tasks.append(run_moonlite(stepper, settings['max_step'], sensor))
    if sensor is not None:
        tasks.append(sensor.poll_forever())
    if wlan is not None:
        tasks.append(wifi_watchdog(wlan, settings, led))
    await asyncio.gather(*tasks)


def self_reset():
    """True if the last reset was the board's own (watchdog or machine.reset), not a power-up."""
    return machine.reset_cause() in (machine.WDT_RESET, getattr(machine, 'SOFT_RESET', -1))


def make_stepper(settings):
    return Stepper(PioPulser(settings['step_pin']),
                   Pin(settings['dir_pin'], Pin.OUT, value=0),
                   Pin(settings['en_pin'], Pin.OUT, value=1),
                   settings['steps_per_sec'], settings['start_position'],
                   settings['max_step'], settings['reverse'],
                   settings['hold_when_idle'])


def make_sensor(settings):
    """DS18B20 on the 3.5 mm jack; None if this firmware has no 1-Wire support."""
    try:
        import ds18x20
        import onewire
        bus = onewire.OneWire(Pin(settings['temp_pin']))
        return TemperatureSensor(ds18x20.DS18X20(bus), poll_s=settings['temp_poll_s'])
    except Exception as e:
        print('[main] No temperature support:', repr(e))
        return None


def main():
    settings = load_settings()
    # After a reset the board did to itself the focuser hasn't moved: resume where it was.
    # After a power cycle it may have been turned by hand, so the usual start position applies.
    saved = PositionStore(None).load(settings['max_step']) if self_reset() else None
    if saved is not None:
        print('[main] Resuming at saved position', saved)
        settings['start_position'] = saved
    # Drive EN high (driver off) before anything slow, like joining Wi-Fi
    stepper = make_stepper(settings)
    store = PositionStore(stepper)
    led = Pin('LED', Pin.OUT, value=0)
    wlan = None
    if settings['wifi_ssid']:
        network.hostname(settings['hostname'])
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        pm_none = getattr(network.WLAN, 'PM_NONE', None)
        if pm_none is not None:
            wlan.config(pm=pm_none)       # Wi-Fi power saving adds big latency
        connect_wifi(wlan, settings, led)
    else:
        print('[main] No Wi-Fi configured: put ssid/password in secret.toml')

    ip = (lambda: wlan.ifconfig()[0]) if wlan else (lambda: '')
    sensor = make_sensor(settings)
    state = FocuserState(settings, sensor=sensor, settings_path='config.toml',
                         restart=machine.reset)
    app = create_app(stepper, settings, unique_id(), ip, state=state)
    print('[main] Alpaca focuser on port {}'.format(settings['port']))
    wdt = machine.WDT(timeout=min(settings['watchdog_s'], 8) * 1000) if settings['watchdog_s'] else None
    try:
        asyncio.run(serve(app, settings['port'], wlan, settings, led, sensor, stepper,
                          wdt, store))
    except KeyboardInterrupt:            # Ctrl-C from the REPL: stop, don't reset
        stepper.disable()
        raise
    except Exception as e:               # Anything else: restart rather than go dark
        stepper.disable()
        print('[main] Server stopped:', repr(e), '- resetting in 5 s')
        time.sleep(5)
        machine.reset()


if __name__ == '__main__':
    main()
