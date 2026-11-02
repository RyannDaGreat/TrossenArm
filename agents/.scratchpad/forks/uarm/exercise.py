# /// script
# requires-python = ">=3.10"
# dependencies = ["pyserial==3.5"]
# ///
"""Exercise a clear uArm workspace using its official SDK; writes physical motors."""
import json
import math
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'sdk'))
from uarm.wrapper import SwiftAPI

PORT = '/dev/cu.usbmodem1201'
SPEED_DEGREES_PER_MINUTE = 300
COMMAND_TIMEOUT_SECONDS = 15
FEEDBACK_TOLERANCE_DEGREES = 2
arm = SwiftAPI(port=PORT, baudrate=115200, timeout=3)
results = []

def move(servo_id, target):
    """
    Command. Move one physical joint, wait for idle, and check available feedback.

    Args:
        servo_id: Vendor joint index, base=0, left=1, right=2, wrist=3.
        target: Target angle in degrees within the vendor's 0..180 range.
    Returns:
        dict: Controller response and measured three-axis angles.
    """
    assert 0 <= target <= 180
    response = arm.set_servo_angle(servo_id=servo_id, angle=target, speed=SPEED_DEGREES_PER_MINUTE, wait=True, timeout=COMMAND_TIMEOUT_SECONDS)
    assert response == 'OK', response
    response = arm.flush_cmd(timeout=COMMAND_TIMEOUT_SECONDS, wait_stop=True)
    assert response == 'OK', response
    time.sleep(0.3)
    angles = arm.get_servo_angle(timeout=3)
    moving = arm.get_is_moving(timeout=3)
    assert isinstance(angles, list) and len(angles) == 3 and all(math.isfinite(a) for a in angles), angles
    assert moving is False, moving
    result = dict(servo_id=servo_id, target=target, angles=angles, moving=moving, feedback_available=servo_id < 3)
    results.append(result)
    print(json.dumps(result), flush=True)
    if servo_id < 3:
        assert abs(angles[servo_id] - target) < FEEDBACK_TOLERANCE_DEGREES, result
    return result

try:
    arm.waiting_ready(timeout=5)
    identity = arm.get_device_info(timeout=3)
    assert identity['device_type'] == 'SwiftPro', identity
    assert arm.get_power_status() is True
    assert arm.get_is_moving(timeout=3) is False
    start = arm.get_servo_angle(timeout=3)
    print('START', identity, start, flush=True)
    move(0, start[0] + 30)
    move(1, start[1] - 5)
    move(1, start[1])
    move(2, start[2] + 5)
    move(2, start[2])
    move(3, 85)
    move(3, 95)
    move(3, 90)
    print('FINAL', arm.get_servo_angle(timeout=3), 'PUMP', arm.get_pump_status(timeout=3), flush=True)
finally:
    Path(__file__).with_name('results.json').write_text(json.dumps(results, indent=2))
    arm.disconnect()
