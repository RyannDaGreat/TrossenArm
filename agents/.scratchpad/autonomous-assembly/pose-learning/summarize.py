"""Command. Summarize nominal target/reached/idle FK without hardware access."""
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path('web/source/backend').resolve()))
from geometry import forward

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
events = [json.loads(line) for line in ROOT.parent.joinpath('chronology.jsonl').read_text().splitlines()]
rows = []
for event in events:
    if event['event'] != 'end':
        continue
    preset = event['preset']
    target = forward(preset['target_positions'][:6])[1]
    reached = forward(preset['actual_positions'][:6])[1]
    settled = np.array(event['after']['tool'])
    row = {'time_ns': event['time_ns'], 'role': event['role'],
           'q_target': preset['target_positions'][:6],
           'target_xyz_m': target[:3, 3].tolist(),
           'reached_xyz_m': reached[:3, 3].tolist(),
           'idle_xyz_m': settled[:3, 3].tolist(),
           'reach_error_mm': float(np.linalg.norm(reached[:3, 3] - target[:3, 3]) * 1000),
           'idle_minus_target_mm': ((settled[:3, 3] - target[:3, 3]) * 1000).tolist(),
           'idle_joint_shift_rad': (np.array(event['after']['joints']) - preset['actual_positions'][:6]).tolist()}
    rows.append(row)
ROOT.joinpath('waypoint-measurements.json').write_text(json.dumps(rows, indent=2))
for index, row in enumerate(rows):
    print(index, row['role'], 'target', np.round(row['target_xyz_m'], 4), 'idle', np.round(row['idle_xyz_m'], 4),
          'idle-target mm', np.round(row['idle_minus_target_mm'], 1), 'reach error mm', round(row['reach_error_mm'], 3), flush=True)
