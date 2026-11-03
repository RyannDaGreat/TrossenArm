"""Command. Test a constrained pinhole model with nominal camera mount geometry."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
rows = json.loads(ROOT.joinpath('yellow-track.json').read_text())
training_stamps = [1793666950154444000, 1793667154594023000, 1793667200761398000, 1793667212794612000]
testing_stamps = [1793667285068468000, 1793667359318444000, 1793667401434433000]
samples = [next(row for row in rows if row['time_ns'] == stamp) for stamp in training_stamps + testing_stamps]
mount_rotation = Rotation.from_euler('y', 20, degrees=True).as_matrix()
camera_from_flange = np.eye(4)
camera_from_flange[:3, :3] = mount_rotation @ Rotation.from_euler('xyz', [-90, 0, -90], degrees=True).as_matrix()
camera_from_flange[:3, 3] = np.array([.012 + .02927207801, 0, .03824951197]) + mount_rotation @ np.array([.01085, .009, .021])
camera_from_tool = camera_from_flange.copy()
camera_from_tool[0, 3] -= .156062
camera_to_base = np.array([np.array(row['tool']) @ camera_from_tool for row in samples])
base_to_camera = np.linalg.inv(camera_to_base)
observed = np.array([row['centroid_uv_px'] for row in samples])


def project(parameters, transforms):
    """
    Pure function. Project one stationary point through multiple pinhole cameras.

    Args:
        parameters: (4,) array: base XYZ meters and common focal length pixels.
        transforms: (N,4,4) base-to-camera transforms; e.g. (4,4,4).
    Returns:
        (N,2) pixel coordinates (u,v), e.g. (4,2).
    Examples:
        >>> project(np.array([0., 0., 1., 400.]), np.eye(4)[None]).tolist()
        [[320.0, 240.0]]
        >>> project(np.array([.1, -.2, 1., 400.]), np.eye(4)[None]).tolist()
        [[360.0, 160.0]]
    """
    camera_points = transforms @ np.r_[parameters[:3], 1.]
    return parameters[3] * camera_points[:, :2] / camera_points[:, 2:3] + [320, 240]


def residual(parameters, transforms, targets):
    """
    Pure function. Return predicted-minus-observed pixel residuals.

    Args:
        parameters: (4,) XYZ meters and focal pixels.
        transforms: (N,4,4) base-to-camera transforms.
        targets: (N,2) measured (u,v) coordinates.
    Returns:
        (2*N,) flattened pixel residuals.
    Examples:
        >>> residual(np.array([.1, -.2, 1., 400.]), np.eye(4)[None], np.array([[355., 165.]])).tolist()
        [5.0, -5.0]
    """
    return (project(parameters, transforms) - targets).ravel()


fit = least_squares(residual, [.48, -.10, .30, 400], args=(base_to_camera[:4], observed[:4]),
                    bounds=([.2, -.4, .05, 150], [.8, .4, .6, 1500]), x_scale='jac')
prediction = project(fit.x, base_to_camera)
all_residual = prediction - observed
tool_to_target = [np.linalg.inv(np.array(row['tool'])) @ np.r_[fit.x[:3], 1.] for row in samples]
result = {'assumptions': 'Fixed nominal URDF mount; no distortion; cx320 cy240; fx=fy; stationary colored centroid. Experimental constrained fit, NOT calibrated intrinsics or measured rigid transform.',
          'training_times_ns': training_stamps, 'heldout_times_ns': testing_stamps,
          'fitted_target_leftbase_xyz_m': fit.x[:3].tolist(), 'focal_px': float(fit.x[3]),
          'singular_values': np.linalg.svd(fit.jac, compute_uv=False).tolist(),
          'predicted_uv': prediction.tolist(), 'observed_uv': observed.tolist(),
          'predicted_minus_observed_uv': all_residual.tolist(),
          'residual_norm_px': np.linalg.norm(all_residual, axis=1).tolist(),
          'tool_relative_target_xyz_m': [point[:3].tolist() for point in tool_to_target]}
ROOT.joinpath('projection-validation.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
