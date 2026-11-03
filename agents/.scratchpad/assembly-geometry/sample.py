"""Command. Extract measured FK poses and full-resolution top images offline."""
import sys
from pathlib import Path
import json
import cv2
import numpy as np
import scipy

sys.path.insert(0, str(Path('web/source/backend').resolve()))
from geometry import forward

out = Path('agents/.scratchpad/assembly-geometry')
data = np.load('agents/.scratchpad/session-analysis/2026-11-02_2f817958/motor/arrays.npz')
print('scipy', scipy.__version__)
samples = []
cap = cv2.VideoCapture('data/recordings/2026-11-02_19-00-04_-0500_2f817958/camera_top.mp4')
for t in [0, 30, 60, 90, 120, 150, 180, 210, 300, 400, 500, 650, 673, 680]:
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, frame = cap.read()
    assert ok, t
    assert cv2.imwrite(str(out / f'top-{t}.jpg'), frame)
    sample = {'t': t}
    for side in ['left', 'right']:
        role = 'follower_' + side
        i = np.argmin(abs(data[role + '_t'] - t))
        q = data[role + '_q'][i]
        _, tool = forward(q[:6])
        sample[role] = {'sample_t': float(data[role + '_t'][i]), 'q': q.tolist(), 'tool': tool.tolist()}
    samples.append(sample)
cap.release()
(out / 'samples.json').write_text(json.dumps(samples, indent=2))
for s in samples:
    print(s['t'], {role: np.round(np.array(s[role]['tool'])[:3,3],4).tolist() for role in ['follower_left','follower_right']})
