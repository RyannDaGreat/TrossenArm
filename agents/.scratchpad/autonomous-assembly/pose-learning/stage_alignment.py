"""Command. Measure held-nut image response across recorded position-hold stages."""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path('agents/.scratchpad/autonomous-assembly')
rows = []
for stage in (3, 4, 5):
    folder = ROOT / 'hold-1793668122183221000' / ('stage-' + str(stage))
    image = cv2.imread(str(folder / 'left.jpg'))
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([8, 60, 60]), np.array([45, 255, 255]))
    mask[:215] = 0
    mask[355:] = 0
    mask[:, :285] = 0
    mask[:, 410:] = 0
    _, labels, stats, centers = cv2.connectedComponentsWithStats(mask)
    index = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    status = json.loads(folder.joinpath('status-after.json').read_text())
    tool = np.array(status['arms']['follower_left']['tool'])
    row = {'stage': stage, 'uv': centers[index].tolist(),
           'area_px': int(stats[index, cv2.CC_STAT_AREA]), 'xyz': tool[:3, 3].tolist(),
           'rotation': tool[:3, :3].tolist()}
    if rows:
        row['delta_xyz_mm'] = ((tool[:3, 3] - np.array(rows[-1]['xyz'])) * 1000).tolist()
        row['delta_uv_px'] = (centers[index] - np.array(rows[-1]['uv'])).tolist()
        row['angle_change_deg'] = float(np.linalg.norm(Rotation.from_matrix(tool[:3, :3] @ np.array(rows[-1]['rotation']).T).as_rotvec()) * 180 / np.pi)
    rows.append(row)
ROOT.joinpath('pose-learning/hold-stage-alignment.json').write_text(json.dumps(rows, indent=2) + '\n')
print(json.dumps(rows, indent=2))
