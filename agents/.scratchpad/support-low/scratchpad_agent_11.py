"""Command. Save offline 10 mm base-X approach proposal; no control writes."""
import json,sys,urllib.request
from pathlib import Path
import numpy as np
sys.path.insert(0,'agents/.scratchpad/assembly-geometry')
from ik import solve_pose,forward
state=json.load(urllib.request.urlopen('http://127.0.0.1/api/status'))
a=state['arms']['follower_left'];q=np.array(a['joints']);_,desired=forward(q)
if state['presets']['arms']['follower_left']['mode']!='holding' or a['error']:
    raise RuntimeError('Expected healthy measured held pose')
desired[0,3]+=.010
desired[1,3]-=.010
solution=solve_pose(desired,q,[[v['min'],v['max']] for v in a['limits']],.5,.001,.01)
path=[]
for fraction in np.linspace(0,1,21):
    joints=q+(np.array(solution['joints'])-q)*fraction;points,pose=forward(joints)
    path.append(dict(fraction=float(fraction),joints=joints.tolist(),xyz_m=pose[:3,3].tolist(),rotation=pose[:3,:3].tolist(),link_points_m=np.asarray(points).tolist()))
proposal=dict(proposal_only=True,role='follower_left',target=solution['joints']+[.039],duration_s=4,hold_at_end=True,allow_gripper_contact=False,source_now=state['now'],source_joints=q.tolist(),desired_pose=desired.tolist(),ik=solution,max_joint_change_rad=float(np.max(np.abs(np.array(solution['joints'])-q))),path=path,clearance='Unverified; root inspects cameras before motion')
Path('agents/.scratchpad/support-low/approach10-y10.json').write_text(json.dumps(proposal,indent=2))
print(json.dumps(dict(position_residual_m=solution['position_error_m'],angle_residual_rad=solution['angle_error_rad'],max_delta_rad=proposal['max_joint_change_rad'],path_xyz_min_m=np.min([p['xyz_m'] for p in path],axis=0).tolist(),path_xyz_max_m=np.max([p['xyz_m'] for p in path],axis=0).tolist()),indent=2))
