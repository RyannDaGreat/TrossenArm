"""Command. Save offline transfer-pose proposal and sampled FK path, without control writes."""
import json,sys,urllib.request
from pathlib import Path
import numpy as np
sys.path.insert(0,'agents/.scratchpad/assembly-geometry')
from ik import solve_pose,forward
state=json.load(urllib.request.urlopen('http://127.0.0.1/api/status'))
a=state['arms']['follower_left'];q=np.array(a['joints'])
reference=json.loads(Path('agents/.scratchpad/autonomous-assembly/pre-restart-hold.json').read_text())
reference_q=reference['presets']['arms']['follower_left']['actual_positions'][:6]
_,desired=forward(reference_q);desired[:3,3]=[.405,-.083,.300]
solution=solve_pose(desired,q,[[v['min'],v['max']] for v in a['limits']],1.2,.001,.01)
path=[]
for fraction in np.linspace(0,1,21):
    joints=q+(np.array(solution['joints'])-q)*fraction;points,pose=forward(joints)
    path.append(dict(fraction=float(fraction),joints=joints.tolist(),xyz_m=pose[:3,3].tolist(),rotation=pose[:3,:3].tolist(),link_points_m=np.asarray(points).tolist()))
proposal=dict(proposal_only=True,role='follower_left',target=solution['joints']+[.039],duration_s=6,hold_at_end=True,allow_gripper_contact=False,source_now=state['now'],source_joints=q.tolist(),orientation_reference='agents/.scratchpad/autonomous-assembly/pre-restart-hold.json presets.arms.follower_left.actual_positions',orientation_reference_joints=reference_q,desired_pose=desired.tolist(),ik=solution,max_joint_change_rad=float(np.max(np.abs(np.array(solution['joints'])-q))),path=path,clearance='Unverified; root must inspect fresh views before any motion')
Path('agents/.scratchpad/support-low/transfer.json').write_text(json.dumps(proposal,indent=2))
print(json.dumps({k:v for k,v in proposal.items() if k!='path'},indent=2))
print('sampled XYZ extrema',np.min([p['xyz_m'] for p in path],axis=0),np.max([p['xyz_m'] for p in path],axis=0))
