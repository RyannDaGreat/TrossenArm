"""Command. Summarize observed pose drift in each control-mode interval after restart."""
import json
from pathlib import Path
import numpy as np

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
RESTART_CAPTURE_NS = 1793668117442851000
records = [json.loads(line) for line in ROOT.joinpath('observations.jsonl').read_text().splitlines()]
records = [row for row in records if row['time_ns'] >= RESTART_CAPTURE_NS]
result = []
for role in ('follower_left', 'follower_right'):
    intervals = []
    for row in records:
        arm = row['arms'][role]
        if not intervals or arm['modes'] != intervals[-1][0]['arms'][role]['modes']:
            intervals.append([])
        intervals[-1].append(row)
    for interval in intervals:
        xyz = np.array([row['arms'][role]['xyz'] for row in interval])
        offset_mm = (xyz - xyz[0]) * 1000
        result.append({
            'role': role, 'modes': interval[0]['arms'][role]['modes'],
            'start_ns': interval[0]['time_ns'], 'end_ns': interval[-1]['time_ns'],
            'samples': len(interval), 'last_xyz': xyz[-1].tolist(),
            'max_offset_from_first_mm': float(np.linalg.norm(offset_mm, axis=1).max()),
            'final_offset_from_first_mm': offset_mm[-1].tolist(),
            'errors': [row['arms'][role]['error'] for row in interval if row['arms'][role]['error']],
            'note': 'Observed interval may contain deliberate waypoints; displacement is not automatically drift.',
        })
ROOT.joinpath('hold-stability.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
