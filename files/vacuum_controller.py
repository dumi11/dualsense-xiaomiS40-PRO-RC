"""
DualSense -> Xiaomi MIoT Vacuum Controller
-------------------------------------------
Drive a Xiaomi MIoT-based robot vacuum (e.g. S40 Pro / xiaomi.vacuum.ov71gl
and similar Shunzao-OEM models) like an RC car using a PS5 DualSense
controller.

Setup:
    1. pip install -r requirements.txt
    2. Get your vacuum's local IP and token (see README.md)
    3. Set environment variables before running:

         # Windows (PowerShell)
         $env:VACUUM_IP="192.168.1.XX"
         $env:VACUUM_TOKEN="your32characttoken"

         # Linux / macOS
         export VACUUM_IP=192.168.1.XX
         export VACUUM_TOKEN=your32characttoken

    4. python vacuum_controller.py

Controls:
    Left stick   - drive (forward / reverse / left / right)
    Circle (O)   - stop
    Triangle     - return to dock
    Touchpad     - print battery + state
"""

import os
import time

import pygame
from miio import MiotDevice, DeviceException

# --- Configuration -----------------------------------------------------
VAC_IP = os.environ.get("VACUUM_IP")
VAC_TOKEN = os.environ.get("VACUUM_TOKEN")

if not VAC_IP or not VAC_TOKEN:
    raise SystemExit(
        "Missing vacuum connection details.\n"
        "Set the VACUUM_IP and VACUUM_TOKEN environment variables first.\n"
        "See README.md for how to find these for your device."
    )

DEBUG = False  # set True to print raw button/axis indices for mapping

# DualSense button indices (may vary slightly by OS/driver -- verify with DEBUG=True)
CROSS, CIRCLE, SQUARE, TRIANGLE = 0, 1, 2, 3
TOUCHPAD = 15

LEFT_STICK_X, LEFT_STICK_Y = 0, 1
DEADZONE = 0.4          # direction-based control needs a firmer push than analog games
SEND_HZ = 6             # how many times per second to re-send a held direction

# MIoT siid/aiid/piid mapping discovered for this vacuum family.
# Direction codes found by trial on xiaomi.vacuum.ov71gl -- confirm on your
# own unit with the probe steps in README.md before relying on this.
DIRECTION_SIID = 2
DIRECTION_AIID = 26
DIRECTION_PIID = 1
DIRECTION_CODE = {
    "forward": 1,
    "left": 3,
    "right": 5,
    "reverse": 7,
}

STOP_SIID, STOP_AIID = 2, 2       # stop cleaning / movement
DOCK_SIID, DOCK_AIID = 3, 1       # return to dock
BATTERY_SIID, BATTERY_PIID = 3, 1
STATE_SIID, STATE_PIID = 2, 1

# --- Setup ---------------------------------------------------------------
vac = MiotDevice(VAC_IP, VAC_TOKEN)

pygame.init()
pygame.joystick.init()
if pygame.joystick.get_count() == 0:
    raise SystemExit("No controller found. Connect your DualSense first.")
pad = pygame.joystick.Joystick(0)
pad.init()
print("Connected:", pad.get_name())


def send_direction(name):
    code = DIRECTION_CODE[name]
    try:
        vac.call_action_by(
            siid=DIRECTION_SIID,
            aiid=DIRECTION_AIID,
            params=[{"piid": DIRECTION_PIID, "value": code}],
        )
    except DeviceException as e:
        print(f"Drive error ({name}):", e)


def show_status():
    try:
        battery = vac.get_property_by(siid=BATTERY_SIID, piid=BATTERY_PIID)[0]["value"]
        state = vac.get_property_by(siid=STATE_SIID, piid=STATE_PIID)[0]["value"]
        print(f"Battery: {battery}% | State: {state}")
    except DeviceException as e:
        print("Status read failed:", e)


# --- Main loop -------------------------------------------------------------
last_send = 0
send_interval = 1.0 / SEND_HZ

print("Ready. Drive with the left stick. Ctrl+C to quit.")
show_status()

try:
    while True:
        for event in pygame.event.get():
            if DEBUG and event.type == pygame.JOYBUTTONDOWN:
                print("Button index:", event.button)
            if DEBUG and event.type == pygame.JOYAXISMOTION:
                print("Axis", event.axis, "->", round(event.value, 2))

            if event.type == pygame.JOYBUTTONDOWN:
                try:
                    if event.button == CIRCLE:
                        vac.call_action_by(siid=STOP_SIID, aiid=STOP_AIID)
                        print("Stop")
                    elif event.button == TRIANGLE:
                        vac.call_action_by(siid=DOCK_SIID, aiid=DOCK_AIID)
                        print("Return to dock")
                    elif event.button == TOUCHPAD:
                        show_status()
                except DeviceException as e:
                    print("Command failed:", e)

        x = pad.get_axis(LEFT_STICK_X)
        y = -pad.get_axis(LEFT_STICK_Y)  # push up = positive

        direction = None
        if abs(y) > abs(x):
            if y > DEADZONE:
                direction = "forward"
            elif y < -DEADZONE:
                direction = "reverse"
        else:
            if x > DEADZONE:
                direction = "right"
            elif x < -DEADZONE:
                direction = "left"

        now = time.time()
        if direction and now - last_send >= send_interval:
            last_send = now
            send_direction(direction)
            print("Drive:", direction)

        time.sleep(0.01)

except KeyboardInterrupt:
    print("\nStopped.")
