"""Command. Track the visible yellow held part by local color components; no motion."""
import json
from pathlib import Path
import cv2
import numpy as np

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
previous = np.array([355, 324])
rows = []
for folder in sorted(ROOT.joinpath('snapshots').iterdir()):
    if not folder.joinpath('status-after.json').exists():
        continue
    frame = cv2.imread(str(folder / 'left.jpg'))
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([15, 90, 50]), np.array([45, 255, 255]))
    count, labels, stats, centers = cv2.connectedComponentsWithStats(mask)
    candidates = [index for index in range(1, count)
                  if 1000 < stats[index, cv2.CC_STAT_AREA] < 7000
                  and 190 < centers[index, 0] < 550 and 140 < centers[index, 1] < 450]
    if not candidates:
        print('No candidate:', folder.name)
        continue
    selected = max(candidates, key=lambda index: stats[index, cv2.CC_STAT_AREA])
    distance = np.linalg.norm(centers[selected] - previous)
    if distance > 150:
        print('Rejected discontinuity:', folder.name, distance)
        continue
    previous = centers[selected]
    status = json.loads(folder.joinpath('status-after.json').read_text())
    arm = status['arms']['follower_left']
    row = {'time_ns': int(folder.name), 'centroid_uv_px': previous.tolist(),
           'area_px': int(stats[selected, cv2.CC_STAT_AREA]),
           'bbox_xywh_px': stats[selected, :4].tolist(),
           'tool': arm['tool'], 'q': arm['joints'], 'modes': arm['modes']}
    if not rows or np.linalg.norm(previous - rows[-1]['centroid_uv_px']) > 3:
        print(folder.name, 'uv', np.round(previous, 1), 'area', row['area_px'],
              'xyz', np.round(np.array(arm['tool'])[:3, 3], 4), 'roll', round(arm['joints'][5], 3))
    rows.append(row)
ROOT.joinpath('yellow-track.json').write_text(json.dumps(rows, indent=2))
print('Total samples', len(rows), 'last', json.dumps(rows[-1]))
