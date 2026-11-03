import sys,json,urllib.request
from pathlib import Path
import numpy as np
sys.path.insert(0,'agents/.scratchpad/assembly-geometry')
from ik import solve_pose,forward
s=json.load(urllib.request.urlopen('http://127.0.0.1/api/status'));a=s['arms']['follower_left'];q=np.array(a['joints'])
_,t=forward([0,1,1,-.1,0,1.1]);t[:3,3]=[.4405,-.0815,.347]
r=solve_pose(t,q,[[x['min'],x['max']] for x in a['limits']],1.2,.001,.01); print(r)
for f in np.linspace(0,1,11):
    _,p=forward(q+(np.array(r['joints'])-q)*f);print(round(f,1),p[:3,3].tolist())
Path('agents/.scratchpad/autonomous-assembly/next-move.json').write_text(json.dumps({'role':'follower_left','target':r['joints']+[.039],'duration_s':6,'allow_gripper_contact':False}))
