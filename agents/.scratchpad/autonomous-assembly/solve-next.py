import json,sys,urllib.request,numpy as np
from pathlib import Path
sys.path.insert(0,'agents/.scratchpad/assembly-geometry')
from ik import solve_pose,forward
root=Path('agents/.scratchpad/autonomous-assembly')
s=json.load(urllib.request.urlopen('http://127.0.0.1/api/status'))['arms']['follower_right']
t=np.eye(4);t[:3,:3]=[[0,0,1],[0,1,0],[-1,0,0]];t[:3,3]=[.225,.095,.0]
r=solve_pose(t,s['joints'],[[v['min'],v['max']] for v in s['limits']],.3,.001,.01)
print(r)
(root/'next-move.json').write_text(json.dumps(dict(role='follower_right',target=r['joints']+[.039],duration_s=4,allow_gripper_contact=False)))
