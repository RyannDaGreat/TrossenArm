"""Command. Slowly bring slightly out-of-bounds joints back inside nominal limits, then idle. Sole SDK owner."""
import time

import trossen_arm as arm

ARMS = {"follower_right": "192.168.1.4", "leader_right": "192.168.1.2"}
ALIGN_SECONDS = 2.0  # Same duration as the documented raise_arm.py alignment.
MARGIN_RAD = 0.03  # Elbows sagged up to 0.013 rad when brakes engaged.
MAX_ALIGN_RAD = 0.1  # Only small corrections belong here.
MAX_ERROR_RAD = 0.03
CHECK_SECONDS = 0.05


def inside(value, low, high, margin):
    """
    Pure function. Keep a value at least margin inside its interval.

    Examples:
        >>> inside(-0.003, 0.0, 3.0, 0.01), inside(1.5, 0.0, 3.0, 0.01)
        (0.01, 1.5)
    """
    return max(low + margin, min(value, high - margin))


def align(role, ip):
    """Command. Align one arm's six joints; gripper stays idle. Always returns the arm to idle."""
    driver = arm.TrossenArmDriver()
    effector = getattr(arm.StandardEndEffector, f"wxai_v0_{role.split('_')[0]}")
    driver.configure(arm.Model.wxai_v0, effector, ip, False, 5.0)
    try:
        assert driver.get_error_information() == "No error", driver.get_error_information()
        assert list(driver.get_modes()) == [arm.Mode.idle] * 7
        start = list(driver.get_arm_positions())
        limits = driver.get_joint_limits()[:6]
        for q, l in zip(start, limits):
            assert l.position_min - l.position_tolerance <= q <= l.position_max + l.position_tolerance, (role, q)
        target = [inside(q, l.position_min, l.position_max, MARGIN_RAD) for q, l in zip(start, limits)]
        assert max(abs(a - b) for a, b in zip(start, target)) <= MAX_ALIGN_RAD, (role, start, target)
        print("ALIGN", role, "from", start, "to", target, flush=True)
        driver.set_arm_modes(arm.Mode.position)
        driver.set_arm_positions(target, ALIGN_SECONDS, False)
        until = time.monotonic() + ALIGN_SECONDS + 0.5
        while time.monotonic() < until:
            assert driver.get_error_information() == "No error", driver.get_error_information()
            time.sleep(CHECK_SECONDS)
        reached = list(driver.get_arm_positions())
        assert max(abs(a - b) for a, b in zip(reached, target)) < MAX_ERROR_RAD, (role, reached, target)
    finally:
        try:
            driver.set_all_modes(arm.Mode.idle)
            time.sleep(1)
            print("FINAL", role, list(driver.get_all_positions()), driver.get_modes(), driver.get_error_information(), flush=True)
        finally:
            driver.cleanup()


if __name__ == "__main__":
    for role, ip in ARMS.items():
        align(role, ip)
