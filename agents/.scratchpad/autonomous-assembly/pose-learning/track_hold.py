"""Command. Track the isolated right-held nut in left-camera hold-test images."""

import json
from pathlib import Path
import cv2
import numpy as np

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
RESTART_NS = 1793668117442851000
MIN_AREA_PX = 400
MAX_RIGHT_PX = 310
MIN_TOP_PX = 120
rows = [json.loads(line) for line in ROOT.joinpath('observations.jsonl').read_text().splitlines()]
results = []
for row in rows:
    if row['time_ns'] < RESTART_NS:
        continue
    camera = cv2.imread(str(Path(row['folder']) / 'left.jpg'))
    hsv = cv2.cvtColor(camera, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([8, 60, 60]), np.array([45, 255, 255]))
    mask[:MIN_TOP_PX] = 0
    mask[:, MAX_RIGHT_PX:] = 0
    _, labels, stats, centers = cv2.connectedComponentsWithStats(mask)
    candidates = [index for index in range(1, len(stats))
                  if stats[index, cv2.CC_STAT_AREA] >= MIN_AREA_PX
                  and stats[index, cv2.CC_STAT_LEFT] + stats[index, cv2.CC_STAT_WIDTH] < MAX_RIGHT_PX
                  and stats[index, cv2.CC_STAT_TOP] > MIN_TOP_PX]
    if not candidates:
        print('No isolated nut candidate at', row['time_ns'])
        continue
    index = max(candidates, key=lambda candidate: stats[candidate, cv2.CC_STAT_AREA])
    result = {
        'time_ns': row['time_ns'], 'uv': centers[index].tolist(),
        'bbox_xywh': stats[index, :4].tolist(), 'area_px': int(stats[index, cv2.CC_STAT_AREA]),
        'xyz': row['arms']['follower_left']['xyz'],
        'modes': row['arms']['follower_left']['modes'],
    }
    results.append(result)
    print(json.dumps(result))
ROOT.joinpath('held-nut-track.json').write_text(json.dumps(results, indent=2) + '\n')
