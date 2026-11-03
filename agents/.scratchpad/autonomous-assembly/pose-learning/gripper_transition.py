"""Command. Quantify the failed left gripper closure and subsequent idle sag."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path('web/source/backend').resolve()))
from geometry import forward

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
events = [json.loads(line) for line in ROOT.parent.joinpath('chronology.jsonl').read_text().splitlines()]
start = next(row for row in events if row.get('time_ns') == 1793667477882608000)
end = next(row for row in events if row.get('time_ns') == 1793667482265147000)
before = np.array(start['before']['tool'])
reached = forward(end['preset']['actual_positions'][:6])[1]
idle = np.array(end['after']['tool'])
later_status = json.loads(ROOT.joinpath('snapshots/1793667574057502000/status-after.json').read_text())
later = np.array(later_status['arms']['follower_left']['tool'])
result = {'start_time_ns': start['time_ns'], 'end_time_ns': end['time_ns'],
          'before_xyz_m': before[:3, 3].tolist(), 'reached_xyz_m': reached[:3, 3].tolist(),
          'early_idle_xyz_m': idle[:3, 3].tolist(), 'later_idle_xyz_m': later[:3, 3].tolist(),
          'reached_minus_before_mm': ((reached[:3, 3] - before[:3, 3]) * 1000).tolist(),
          'early_idle_minus_reached_mm': ((idle[:3, 3] - reached[:3, 3]) * 1000).tolist(),
          'later_idle_minus_reached_mm': ((later[:3, 3] - reached[:3, 3]) * 1000).tolist(),
          'early_idle_rotation_deg': float(np.degrees(Rotation.from_matrix(reached[:3, :3].T @ idle[:3, :3]).magnitude())),
          'later_idle_rotation_deg': float(np.degrees(Rotation.from_matrix(reached[:3, :3].T @ later[:3, :3]).magnitude())),
          'early_idle_joint_shift_rad': (np.array(end['after']['joints']) - end['preset']['actual_positions'][:6]).tolist(),
          'gripper_before_m': start['before']['gripper'], 'gripper_reached_m': end['preset']['actual_positions'][6],
          'gripper_stopped_short': end['preset']['gripper_stopped_short'],
          'interpretation': 'Arm held its starting pose at endpoint, then dropped on idle. Gripper reached18mm without stopped-short contact indication. Right retains object. Image centering did not imply left enclosure; large unmodeled orientation change invalidates previous local Jacobian.'}
ROOT.joinpath('gripper-transition.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))

recording = Path('data/recordings/2026-11-02_19-28-31_-0500_86a1909a/records.jsonl')
selected = []
with recording.open() as source:
    for line in source:
        row = json.loads(line)
        if start['time_ns'] - 1_000_000_000 <= row['server_time_ns'] <= end['time_ns'] + 3_000_000_000 and row['kind'] != 'camera':
            selected.append(row)
ROOT.joinpath('gripper-transition-telemetry.json').write_text(json.dumps(selected, indent=2))
print('Preserved telemetry rows:', len(selected), 'sources:', sorted({row['source'] for row in selected}))
