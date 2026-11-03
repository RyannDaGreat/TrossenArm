"""Command. Save two offline down-pointing IK proposals; never command hardware."""
import json,sys,urllib.request
from pathlib import Path
import numpy as np
sys.path.insert(0,'agents/.scratchpad/assembly-geometry')
from ik import solve_pose,forward
from scipy.spatial.transform import Rotation
state=json.load(urllib.request.urlopen('http://127.0.0.1/api/status'))
a=state['arms']['follower_left']; q=np.array(a['joints']); _,current=forward(q)
rows=[json.loads(x) for x in Path('agents/.scratchpad/autonomous-assembly/chronology.jsonl').read_text().splitlines()]
reference=next(x for x in rows if x.get('time_ns')==1793666120813315000)
_,reference_pose=forward(reference['preset']['target_positions'][:6])
report=dict(proposal_only=True,source_now=state['now'],source_joints=q.tolist(),source_xyz_m=current[:3,3].tolist(),orientation_reference=dict(chronology_time_ns=reference['time_ns'],reason='Right pre-pick downward approach orientation only; no right XYZ copied. Common model base Z is vertical; tool +X points downward.',rotation=reference_pose[:3,:3].tolist()),alternatives=[])
for rise in [0.,.050]:
    desired=current.copy(); desired[:3,:3]=reference_pose[:3,:3]; desired[2,3]+=rise
    option=dict(rise_m=rise,desired_xyz_m=desired[:3,3].tolist(),max_joint_change_rad=1.2)
    try:
        solution=solve_pose(desired,q,[[v['min'],v['max']] for v in a['limits']],1.2,.001,.01)
    except ValueError as error:
        option.update(reachable=False,error=str(error)); print(str(error))
    else:
        path=[]
        for fraction in np.linspace(0,1,21):
            joints=q+(np.array(solution['joints'])-q)*fraction; points,pose=forward(joints)
            path.append(dict(fraction=float(fraction),joints=joints.tolist(),xyz_m=pose[:3,3].tolist(),tool_x_axis=pose[:3,0].tolist(),link_points_m=np.asarray(points).tolist()))
        option.update(reachable=True,target=solution['joints']+[.039],ik=solution,path=path,max_actual_joint_change_rad=float(np.max(np.abs(np.array(solution['joints'])-q))),min_sampled_tool_z_m=min(p['xyz_m'][2] for p in path),max_sampled_tool_z_m=max(p['xyz_m'][2] for p in path))
    report['alternatives'].append(option)
Path('agents/.scratchpad/support-low/down.json').write_text(json.dumps(report,indent=2))
print(json.dumps({**report,'alternatives':[{k:v for k,v in o.items() if k!='path'} for o in report['alternatives']]},indent=2))
