# /// script
# requires-python = ">=3.10"
# dependencies = ["pyserial==3.5"]
# ///
"""Read-only uArm identity and state probe; requires the adjacent official SDK clone."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'sdk'))
from uarm.wrapper import SwiftAPI

SAMPLE_INTERVAL_SECONDS = 1
arm = SwiftAPI(port='/dev/cu.usbmodem1201', baudrate=115200, timeout=3)
results = []
try:
    arm.waiting_ready(timeout=5)
    identity = arm.get_device_info(timeout=3)
    print('IDENTITY', identity, flush=True)
    for _ in range(3):
        state = dict(identity=identity, power=arm.get_power_status(), angles=arm.get_servo_angle(timeout=3), position=arm.get_position(timeout=3), moving=arm.get_is_moving(timeout=3), pump=arm.get_pump_status(timeout=3))
        results.append(state)
        print(json.dumps(state), flush=True)
        time.sleep(SAMPLE_INTERVAL_SECONDS)
finally:
    Path(__file__).with_name('probe-results.json').write_text(json.dumps(results, indent=2))
    arm.disconnect()
