# pico-alpaca-autofocuser

The Kempe Electronics Focuser: an ASCOM Alpaca focuser (IFocuserV4, absolute) for a Raspberry Pi Pico 2 W, written in
MicroPython, for autofocus with NINA. It drives a TMC2209 stepper driver over Wi-Fi with
hardware-timed PIO step pulses and passes ASCOM ConformU 4.5.3 (`alpacaprotocol` and
`conformance`, including all response-time targets) on the live Pico 2 W.

## Hardware

There's a carrier PCB in [`hardware/`](hardware/README.md): 80 × 50 mm,
with sockets for the Pico 2 W and the TMC2209, a 12 V barrel jack, a motor connector and a
3.5 mm jack for a DS18B20 temperature sensor. A printable case for the board and the motor (one design, a compact servo-style housing) is
in [`case/`](case/README.md). The table below is for breadboard builds.

## Wiring (breadboard)

| TMC2209 (BigTreeTech v1.3) | Connect to |
|---|---|
| STEP | Pico GP16 (pin 21) |
| DIR | Pico GP20 (pin 26) |
| EN | Pico GP21 (pin 27) |
| VIO | Pico 3V3 OUT (pin 36) |
| GND (both) | Pico GND and the motor supply's GND |
| VM | Motor supply, 12 V recommended, with ~100 µF across VM/GND |
| A1/A2, B1/B2 | One motor coil each |
| MS1, MS2 | Unconnected (1/8 microstepping) |

## Setup

1. Install MicroPython 1.27+ for the Pico 2 W.
2. Create `pico/secret.toml` (never committed):
   ```toml
   [wifi]
   ssid = "your-network-name"
   password = "your-wifi-password"
   ```
3. Adjust `pico/config.toml` if needed (range, speed, direction).
4. `python3 -m venv .venv && .venv/bin/pip install mpremote`, then `tools/deploy.sh`.

At power-up the LED blinks while joining Wi-Fi and stays on when connected. In NINA,
choose the focuser from the Alpaca devices list. Discovery only works when NINA's PC is on
the same subnet as the Pico; otherwise add it manually by IP address, port 5555.

**USB (Windows / NINA without Wi-Fi):** the Pico also speaks the **MoonLite** serial protocol
over its USB COM port alongside Wi-Fi Alpaca. Plug it into Windows (no USB driver needed),
install the free ASCOM MoonLite driver, select the Pico's `COM` port in NINA, and connect.
MoonLite uses 16-bit positions (`0..65535`), so set `max_step = 65535` if you use USB.

**Position:** the focuser has no encoder. Every power-up it reports the middle of the
range (50000 of 0–100000 by default), so set focus roughly by hand before powering on.

## Control page

Open `http://<pico-ip>:5555/setup` in a browser (phone or laptop). You can:
- see the live position and temperature
- jog ±1 / 10 / 100 / 1000 steps, move to a position, or halt
- reset the position to the start value (50000) without moving
- change the basic settings: name, range, start position, speed, direction, hold when idle

Speed, direction and hold take effect at once; the others after **Restart**. Wi-Fi, port and
pins can only be changed in the files on the Pico. Without NINA connected, a manual move powers
the motor only for the move, unless "Hold motor when idle" is ticked. While NINA is connected the page warns you that moves will disturb
autofocus.

## Temperature (DS18B20) and refocusing

The focuser reports `Temperature` to NINA from a DS18B20 on GP22 (the 3.5 mm jack on the
carrier board). In NINA's Advanced Sequencer, add the trigger **"Autofocus after temperature
change"**, for example 1 °C. The focuser only measures; NINA decides when to refocus.

A **Shelly DS18B20** probe works directly. Fit a 3-pole (TRS) 3.5 mm plug:

| Shelly wire | 3.5 mm plug |
|---|---|
| yellow (data) | tip |
| red (VCC) | ring (3.3 V from the board) |
| black (GND) | sleeve |

Check the colours against the label or documentation of your probe before plugging in. On a
breadboard, add a 4.7 kΩ resistor from data to 3.3 V.

With no sensor plugged in, `Temperature` reports "not implemented" and NINA's trigger simply
won't fire. A sensor plugged in later is found within 30 s.

## ConformU verification (live Pico 2 W)

Verified against real hardware (Raspberry Pi Pico 2 W + BTT TMC2209 v1.3 over Wi-Fi) using
ASCOM Conform Universal 4.5.3:

```bash
./tools/conformu.linux-x64/conformu alpacaprotocol http://<pico-ip>:5555/api/v1/focuser/0
./tools/conformu.linux-x64/conformu conformance   http://<pico-ip>:5555/api/v1/focuser/0
.venv/bin/python tools/moonlite_check.py /dev/ttyACM0   # USB MoonLite conformance check
```

| Suite | Result | Notes |
|---|---|---|
| `alpacaprotocol` | **PASS** — 0 errors, 0 issues, 0 alerts | Full HTTP/JSON wire protocol & parameter validation |
| `conformance` | **PASS** — 0 errors, 0 warnings, 0 issues | All IFocuserV4 properties, `Halt`, and 10,000-step moves |
| Response times | **100% within target** | 22–65 ms per call (FAST target: 100 ms; STANDARD: 1000 ms) |
| Step timing | **Hardware PIO** | 0 ns measured pulse-to-pulse jitter at 800 steps/s under load |

## Development

```bash
python3 -m pytest tests -q   # tests on the PC with simulated hardware
python3 sim.py               # run the server on the PC with a simulated motor
```

## License

- **Firmware & software (`pico/`, `tests/`, `tools/`, `sim.py`):** [MIT License](LICENSE)
- **Carrier PCB (`hardware/`) and 3D-printed case (`case/`):** [CC BY-NC-SA 4.0](hardware/LICENSE) (non-commercial; contact the author for commercial licensing)
