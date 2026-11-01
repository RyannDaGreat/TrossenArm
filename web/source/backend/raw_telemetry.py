"""Lossless numeric copies of the public Trossen 1.8.8 robot output schema.

All seven-joint arrays contain six revolute joints then the linear gripper.
Efforts are SDK estimates; they are not independent force-sensor measurements.
Voltage/current and device acquisition timestamps are not exposed by this SDK.
"""

JOINT_FIELDS = (
    "positions", "velocities", "accelerations", "efforts", "external_efforts",
    "compensation_efforts", "rotor_temperatures", "driver_temperatures",
)
CARTESIAN_FIELDS = ("positions", "velocities", "accelerations", "external_efforts")
UNITS = {
    "joint_order": ["base", "shoulder", "elbow", "wrist_pitch", "wrist_yaw", "wrist_roll", "gripper"],
    "joint": {"positions": ["rad", "m"], "velocities": ["rad/s", "m/s"],
              "accelerations": ["rad/s^2", "m/s^2"], "efforts": ["Nm", "N"],
              "external_efforts": ["Nm", "N"], "compensation_efforts": ["Nm", "N"],
              "rotor_temperatures": ["degC", "degC"], "driver_temperatures": ["degC", "degC"]},
    "joint_unit_order": "first six joints, then gripper",
    "cartesian": {"positions": ["x_m", "y_m", "z_m", "axis_angle_x_rad", "axis_angle_y_rad", "axis_angle_z_rad"],
                  "velocities": ["vx_m/s", "vy_m/s", "vz_m/s", "wx_rad/s", "wy_rad/s", "wz_rad/s"],
                  "accelerations": ["ax_m/s^2", "ay_m/s^2", "az_m/s^2", "alpha_x_rad/s^2", "alpha_y_rad/s^2", "alpha_z_rad/s^2"],
                  "external_efforts": ["fx_N", "fy_N", "fz_N", "tx_Nm", "ty_Nm", "tz_Nm"]},
    "cartesian_frame": "each arm's local base; external wrench assumes tool-frame application",
    "unavailable": ["voltage", "motor_current", "device_acquisition_timestamp"],
}


def copy_robot_output(output):
    """
    Pure function. Copy a stable SDK output value to JSON-compatible lists.

    Args:
        output: RobotOutput with joint.all and cartesian fields; must not mutate during copy.
    Returns:
        dict: joint arrays shape (7,) and Cartesian arrays shape (6,); e.g. six
        arm positions in radians followed by one gripper position in meters.
    Examples:
        >>> from types import SimpleNamespace as N
        >>> joint = N(**{key: [0.1] * 6 + [0.02] for key in JOINT_FIELDS})
        >>> cart = N(**{key: [0.0] * 6 for key in CARTESIAN_FIELDS})
        >>> copy_robot_output(N(joint=N(all=joint), cartesian=cart))["joint"]["positions"]
        [0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.02]
    """
    return {"joint": {key: list(getattr(output.joint.all, key)) for key in JOINT_FIELDS},
            "cartesian": {key: list(getattr(output.cartesian, key)) for key in CARTESIAN_FIELDS}}


def read_raw_telemetry(driver):
    """
    Query. Copy the existing owner's SDK output without opening another connection.

    Args:
        driver: Connected, exclusively owned TrossenArmDriver version 1.8.8.
    Returns:
        dict: Full output plus SDK/controller versions; joint shape (7,), Cartesian
        shape (6,), e.g. result['joint']['positions'][-1] is gripper opening in meters.

    The SDK daemon updates RobotOutput; get_robot_output synchronizes access through
    its existing driver lock. No configuration getter or motor command is issued.
    """
    return {**copy_robot_output(driver.get_robot_output()),
            "driver_version": driver.get_driver_version(),
            "controller_version": driver.get_controller_version()}
