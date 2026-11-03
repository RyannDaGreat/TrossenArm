"""Command. Read live held pose, measure drift, and save an offline retreat proposal."""
import json
import sys
import urllib.request
from pathlib import Path
import numpy as np
sys.path.insert(0, 'agents/.scratchpad/assembly-geometry')
from ik import solve_pose, forward
from scipy.spatial.transform import Rotation
root = Path('agents/.scratchpad/support-low')
before = json.loads(Path('agents/.scratchpad/autonomous-assembly/hold-1793668122183221000/stage-1/status-after.json').read_text())
state = json.load(urllib.request.urlopen('http://127.0.0.1/api/status'))
role = 'follower_left'
a, old = state['arms'][role], before['arms'][role]
preset = state['presets']['arms'][role]
q = np.array(a['joints'])
target_q = np.array(preset['target_positions'][:6])
_, current = forward(q)
_, target_pose = forward(target_q)
previous = np.array(old['tool'])
report = dict(elapsed_s=state['now']-before['now'], mode=preset['mode'], error=a['error'], modes=a['modes'],
              joint_drift_rad=(q-np.array(old['joints'])).tolist(), max_joint_target_error_rad=float(np.max(np.abs(q-target_q))),
              tool_drift_m=(current[:3,3]-previous[:3,3]).tolist(), tool_target_error_m=float(np.linalg.norm(current[:3,3]-target_pose[:3,3])),
              orientation_drift_rad=float(Rotation.from_matrix(previous[:3,:3].T@current[:3,:3]).magnitude()))
print(json.dumps(report, indent=2))
if preset['mode'] != 'holding' or a['error']:
    raise RuntimeError('Expected healthy live hold before proposing retreat')
desired = current.copy()
retreat_distance_m = .060
desired[0,3] -= retreat_distance_m
desired[2,3] += .040
solution = solve_pose(desired,q,[[x['min'],x['max']] for x in a['limits']], .5, .001, .01)
path = []
for fraction in np.linspace(0,1,11):
    _, pose = forward(q+(np.array(solution['joints'])-q)*fraction)
    path.append(dict(fraction=float(fraction),xyz_m=pose[:3,3].tolist()))
proposal = dict(proposal_only=True, frame='follower_left base frame: retreat along base -X, preserve measured tool orientation',
                role=role,target=solution['joints']+[.039], duration_s=6,allow_gripper_contact=False,
                hold_at_end=True,retreat_distance_m=retreat_distance_m,source_now=state['now'],
                source_xyz_m=current[:3,3].tolist(),desired_xyz_m=desired[:3,3].tolist(),ik=solution,path=path,
                drift=report,clearance='Unverified; root must inspect fresh camera views before any intent')
(root/'clearance.json').write_text(json.dumps(proposal, indent=2))
print(json.dumps(proposal,indent=2))
