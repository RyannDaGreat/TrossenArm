"""Offline bounded WXAI IK. This module never opens a robot connection."""
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path('web/source/backend').resolve()))
from geometry import forward


def pose_error(joints, target):
    """
    Pure function. Return XYZ error in meters and rotation-vector error in radians.

    Args:
        joints: (6,) arm angles in radians, excluding gripper.
        target: (4, 4) desired tool transform in the same robot base frame.
    Returns:
        ndarray: (6,) ordered (dx, dy, dz, rx, ry, rz).
    Examples:
        >>> _, target = forward([0, 1, 1, 0, 0, 0])
        >>> np.allclose(pose_error([0, 1, 1, 0, 0, 0], target), 0)
        True
    """
    _, actual = forward(joints)
    return np.r_[actual[:3, 3] - target[:3, 3],
                 Rotation.from_matrix(target[:3, :3].T @ actual[:3, :3]).as_rotvec()]


def solve_pose(target, seed, bounds, max_joint_delta, position_tolerance_m,
               angle_tolerance_rad, max_evaluations=300):
    """
    Pure function. Solve a local pose within factory bounds and a supplied trust box.

    This checks endpoint geometry only. It proves neither collision clearance nor
    controller feasibility. A caller must inspect the whole path and fresh images.
    No joint wrap, gripper control, bounds widening, or failed-solve fallback occurs.

    Args:
        target: (4, 4) homogeneous tool pose in this robot's base coordinates.
        seed: (6,) current arm angles in radians.
        bounds: (6, 2) lower/upper factory command limits in radians.
        max_joint_delta: Scalar or (6,) permitted distance from seed in radians.
        position_tolerance_m: Positive endpoint translation tolerance in meters.
        angle_tolerance_rad: Positive endpoint rotation tolerance in radians.
        max_evaluations: Positive least-squares evaluation budget.
    Returns:
        dict: joints (6,), measured residuals, and solver evaluation count.
    Examples:
        >>> q = np.array([0, 1, 1, 0, 0, 0.])
        >>> _, target = forward(q)
        >>> limits = np.array([[-3,3],[0,3],[0,2.35],[-1.5,1.5],[-1.5,1.5],[-3,3]])
        >>> result = solve_pose(target, q, limits, .1, .001, .01)
        >>> np.allclose(result['joints'], q)
        True
    """
    target, seed, bounds = map(lambda x: np.asarray(x, dtype=float), (target, seed, bounds))
    delta = np.broadcast_to(np.asarray(max_joint_delta, dtype=float), (6,))
    if target.shape != (4, 4) or seed.shape != (6,) or bounds.shape != (6, 2):
        raise ValueError('Expected target (4,4), seed (6,), bounds (6,2)')
    if not all(np.isfinite(x).all() for x in [target, seed, bounds, delta]):
        raise ValueError('All inputs must be finite')
    if not np.allclose(target[3], [0, 0, 0, 1]):
        raise ValueError('Invalid homogeneous target row')
    rotation = target[:3, :3]
    if not np.allclose(rotation.T @ rotation, np.eye(3)) or not np.isclose(np.linalg.det(rotation), 1):
        raise ValueError('Target rotation must be orthonormal with determinant +1')
    if np.any(delta <= 0) or min(position_tolerance_m, angle_tolerance_rad) <= 0:
        raise ValueError('Trust box and residual tolerances must be positive')
    lower = np.maximum(bounds[:, 0], seed - delta)
    upper = np.minimum(bounds[:, 1], seed + delta)
    if np.any(lower >= upper) or np.any(seed < lower) or np.any(seed > upper):
        raise ValueError('Seed must lie inside nonempty factory/trust bounds')
    result = least_squares(pose_error, seed, args=(target,), bounds=(lower, upper),
                           max_nfev=max_evaluations, ftol=1e-12, xtol=1e-12, gtol=1e-12)
    error = pose_error(result.x, target)
    position_error = float(np.linalg.norm(error[:3]))
    angle_error = float(np.linalg.norm(error[3:]))
    if not result.success or position_error > position_tolerance_m or angle_error > angle_tolerance_rad:
        raise ValueError(f'IK failed: {result.message}; position={position_error}m angle={angle_error}rad')
    return {'joints': result.x.tolist(), 'position_error_m': position_error,
            'angle_error_rad': angle_error, 'evaluations': result.nfev}
