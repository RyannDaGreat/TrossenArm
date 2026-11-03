"""Command. Preserve approach measurements and test the next correction without refitting."""
import json
from pathlib import Path
import numpy as np

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
rows = json.loads(ROOT.joinpath('yellow-track.json').read_text())
stamps = [1793667285068468000, 1793667359318444000, 1793667401434433000]
samples = [next(row for row in rows if row['time_ns'] == stamp) for stamp in stamps]
uv = np.array([row['centroid_uv_px'] for row in samples])
xyz_mm = np.array([np.array(row['tool'])[:3, 3] for row in samples]) * 1000
yz = np.array(json.loads(ROOT.joinpath('local-image-model.json').read_text())['jacobian_uv_per_mm_yz'])
step = xyz_mm[1] - xyz_mm[0]
x = ((uv[1] - uv[0]) - yz @ step[1:]) / step[0]
jacobian = np.column_stack((x, yz))
predicted = uv[1] + jacobian @ (xyz_mm[2] - xyz_mm[1])
result = {'sample_times_ns': stamps, 'xyz_mm': xyz_mm.tolist(), 'uv_px': uv.tolist(),
          'jacobian_uv_per_mm_xyz': jacobian.tolist(),
          'fit_scope': 'Original two settled Y/Z probes plus one X probe; no redundant fit samples.',
          'held_out_prediction_uv': predicted.tolist(), 'held_out_observed_uv': uv[2].tolist(),
          'held_out_residual_uv': (uv[2] - predicted).tolist(),
          'held_out_residual_norm_px': float(np.linalg.norm(uv[2] - predicted)),
          'uncertainty': 'Earlier Y/Z extrapolation residual26.05px; provisional grasp center355,310 uncalibrated.'}
ROOT.joinpath('approach-validation.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
