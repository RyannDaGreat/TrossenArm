"""Command. Fit a local settled Y/Z image response and test later samples."""
import json
from pathlib import Path
import numpy as np

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
rows = json.loads(ROOT.joinpath('yellow-track.json').read_text())
sample_times = [1793667154594023000, 1793667200761398000, 1793667212794612000]
samples = [next(row for row in rows if row['time_ns'] == stamp) for stamp in sample_times]
uv = np.array([row['centroid_uv_px'] for row in samples])
xyz = np.array([np.array(row['tool'])[:3, 3] for row in samples])
design = (xyz[1:, 1:] - xyz[0, 1:]) * 1000
response = uv[1:] - uv[0]
jacobian = np.linalg.solve(design, response).T
model = {'sample_times_ns': sample_times,
         'jacobian_uv_per_mm_yz': jacobian.tolist(),
         'anchor_xyz_m': xyz[-1].tolist(), 'anchor_uv_px': uv[-1].tolist(),
         'fit_residual_px': (design @ jacobian.T - response).tolist(),
         'fit_has_no_residual_degrees_of_freedom': True,
         'validity': 'Left camera, qroll about1.07rad, X about.415m, Y[-.082,-.071]m, Z[.327,.350]m; right object unchanged. X and orientation changes confounded. Local extrapolation requires held-out check.',
         'target_definition_uncertainty_px': 10,
         'holdouts': []}
for row in rows:
    if row['time_ns'] <= sample_times[-1] or set(row['modes']) != {'idle'}:
        continue
    position = np.array(row['tool'])[:3, 3]
    if np.linalg.norm(position - xyz[-1]) < .005:
        continue
    prediction = uv[-1] + jacobian @ ((position[1:] - xyz[-1, 1:]) * 1000)
    observed = np.array(row['centroid_uv_px'])
    model['holdouts'].append({'time_ns': row['time_ns'], 'xyz_m': position.tolist(),
                               'predicted_uv_px': prediction.tolist(), 'observed_uv_px': observed.tolist(),
                               'residual_uv_px': (observed - prediction).tolist()})
ROOT.joinpath('local-image-model.json').write_text(json.dumps(model, indent=2))
print(json.dumps(model, indent=2))
