"""Command. Evaluate nominal URDF camera axes against read-only saved status."""
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
arm = json.loads(ROOT.parent.joinpath('last-status.json').read_text())['arms']['follower_left']
tool = np.array(arm['tool'])
mount_rotation = Rotation.from_euler('y', 20, degrees=True).as_matrix()
optical_rotation = mount_rotation @ Rotation.from_euler('xyz', [-90, 0, -90], degrees=True).as_matrix()
camera_translation = np.array([.012 + .02927207801, 0, .03824951197]) + mount_rotation @ np.array([.01085, .009, .021])
camera_rotation_base = tool[:3, :3] @ optical_rotation
result = {'tool_xyz_m': tool[:3, 3].tolist(), 'camera_translation_from_flange_m': camera_translation.tolist(),
          'camera_axes_in_left_base_columns': camera_rotation_base.tolist(),
          'tool_forward_axis_base': tool[:3, 0].tolist(), 'axis_points': []}
for distance in [.156062, .176062, .196062, .216062, .256062]:
    camera_point = optical_rotation.T @ (np.array([distance, 0, 0]) - camera_translation)
    result['axis_points'].append({'ahead_of_tool_m': distance - .156062, 'camera_xyz_m': camera_point.tolist(),
                                  'normalized_uv': (camera_point[:2] / camera_point[2]).tolist()})
ROOT.joinpath('nominal-camera-axes.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
