# DualSense RC Vacuum

Drive a Xiaomi robot vacuum around like an RC car using a PS5 DualSense
controller, over your local network — no cloud round-trip needed once it's
set up.

Built and tested against a **Xiaomi Robot Vacuum S40 Pro**
(`xiaomi.vacuum.ov71gl`), a MIoT-protocol device. It likely also works, or is
close to working, on sibling models from the same OEM family (e.g.
`xiaomi.vacuum.b108gl`, `xiaomi.vacuum.ov81gl`), since they share the same
firmware/spec generation — but the exact direction codes below are only
confirmed on the ov71gl. See **Adapting to your model** if yours differs.

## How it works

Newer Xiaomi vacuums dropped the older Roborock-style `manual_control`
protocol (continuous angle + velocity) in favor of the generic **MIoT spec**,
which only exposes a discrete "remote control direction" action. This script
repeatedly re-sends a direction command while you hold a stick direction,
which approximates continuous driving even though each individual command is
a small discrete step.

| Code | Direction |
|------|-----------|
| 1    | Forward   |
| 3    | Left      |
| 5    | Right     |
| 7    | Reverse   |

(Codes 2/4/6/8 were tested and do nothing on this model — possibly unused
diagonal slots.)

## Requirements

- Python 3.9+
- A PS5 DualSense controller (USB recommended; Bluetooth works but can be
  flaky with `pygame`/SDL on some systems — see Troubleshooting)
- Your vacuum and PC on the same local network

## Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   On Windows, if `python-miio`'s optional `netifaces` dependency fails to
   build (needs a C++ compiler), you can skip it — it's not required for this
   script:
   ```bash
   pip install python-miio --no-deps
   pip install PyYAML android_backup appdirs attrs click construct croniter cryptography defusedxml micloud pytz tqdm zeroconf pygame
   ```

2. **Give the vacuum a fixed IP** in your router (DHCP reservation), so it
   doesn't change later.

3. **Get your vacuum's local token.** This is the fiddly part — Xiaomi
   doesn't expose it directly. The most reliable method is the
   [Xiaomi Cloud Tokens Extractor](https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor):
   ```bash
   git clone https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor.git
   cd Xiaomi-cloud-tokens-extractor
   pip install requests pillow
   python token_extractor.py
   ```
   Log in with your Mi Home account credentials when prompted. It prints
   every device on your account with its IP, model, and **token**.

   ⚠️ This token grants local control of the vacuum to anyone on your
   network. Treat it like a password — never commit it to a public repo.

4. **Set your connection details as environment variables** (don't hardcode
   them in the script):

   **Windows (PowerShell)**
   ```powershell
   $env:VACUUM_IP="192.168.1.XX"
   $env:VACUUM_TOKEN="your32charactertoken"
   ```

   **Linux / macOS**
   ```bash
   export VACUUM_IP=192.168.1.XX
   export VACUUM_TOKEN=your32charactertoken
   ```

5. **Run it**
   ```bash
   python vacuum_controller.py
   ```

## Controls

| Input          | Action               |
|----------------|-----------------------|
| Left stick     | Drive (forward/reverse/left/right) |
| Circle (○)     | Stop                  |
| Triangle (△)   | Return to dock        |
| Touchpad click | Print battery + state |

## Adapting to your model

If your vacuum's model string isn't `xiaomi.vacuum.ov71gl`, the direction
codes or siid/aiid numbers may differ. To find yours:

1. Confirm your model:
   ```bash
   miiocli device --ip <IP> --token <TOKEN> info
   ```
2. Install `python-miio` with a compatible `click` version if `miiocli`
   crashes with `TypeError: argument of type 'bool' is not iterable`:
   ```bash
   pip install "click==8.1.7"
   ```
3. Probe the remote-control action directly (back up anything breakable near
   the vacuum first — it may move):
   ```python
   from miio import MiotDevice
   vac = MiotDevice("<IP>", "<TOKEN>")
   for code in range(0, 9):
       input(f"Press ENTER to test code {code}...")
       print(vac.call_action_by(siid=2, aiid=26, params=[{"piid": 1, "value": code}]))
   ```
   Watch which codes move it and in which direction, then update
   `DIRECTION_CODE` in the script to match.

If `siid=2, aiid=26` doesn't respond at all on your model, your vacuum may
not expose remote control over the MIoT spec, or may use a different
siid/aiid — check your model's spec at `home.miot-spec.com` or search
GitHub issues on [`python-miio`](https://github.com/rytilahti/python-miio)
and [`hass-xiaomi-miot`](https://github.com/al-one/hass-xiaomi-miot) for your
exact model string.

## Troubleshooting

- **`No controller found`, even though it's paired over Bluetooth** —
  `pygame`/SDL doesn't always see a Bluetooth-paired DualSense as a proper
  game controller on Windows. Try connecting via USB-C cable first. For
  Bluetooth, tools like DS4Windows or BetterJoy can help expose it correctly.
- **`miiocli` not recognized** — `python-miio` failed to install fully
  (commonly because the `netifaces` dependency needs a C++ compiler on
  Windows). See the install step above for a workaround.
- **`user ack timeout` from older vacuum-class commands** — your model
  speaks the newer MIoT protocol, not the legacy `miIO`/Roborock protocol.
  Use `MiotDevice` / `miiocli miotdevice`, not `miiocli vacuum` or
  `miiocli roborockvacuum`.

## Safety

This bypasses the vacuum's normal app-guided obstacle/cliff handling in favor
of direct manual control. Supervise it while driving, especially near
stairs, ledges, pets, or anything fragile.

## License

MIT — see `LICENSE`.
