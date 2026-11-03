"""Command. Read saved recording and write offline telemetry statistics."""
import json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
root=Path('data/recordings/2026-11-02_19-00-04_-0500_2f817958')
out=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/motor')
session=json.loads((root/'session.json').read_text()); start=session['started']['server_monotonic_ns']
records=defaultdict(list); kinds=Counter(); examples={}
with (root/'records.jsonl').open() as f:
 for line in f:
  r=json.loads(line); kinds[r['kind']]+=1
  examples.setdefault(r['kind'],r)
  if r['kind']=='robot': records[r['source']].append(r)
summary={'duration_s':(session['stopped']['server_monotonic_ns']-start)/1e9,'kinds':dict(kinds),'other_examples':{k:v for k,v in examples.items() if k not in ['robot','camera']},'arms':{}}
arrays={}
for role,rs in records.items():
 ts=np.array([(r['server_monotonic_ns']-start)/1e9 for r in rs]); q=np.array([r['data']['raw']['joint']['positions'] for r in rs]); v=np.array([r['data']['raw']['joint']['velocities'] for r in rs]); e=np.array([r['data']['raw']['joint']['external_efforts'] for r in rs]); arrays[role]=(ts,q,v,e)
 transitions=[]; last=None
 for t,r in zip(ts,rs):
  d=r['data']; state=(d['ready'],d['error'],tuple(d['modes']))
  if state!=last: transitions.append({'t':float(t),'ready':state[0],'error':state[1],'modes':state[2]});last=state
 bins=[]
 for low in range(0,int(summary['duration_s'])+1,30):
  ix=(ts>=low)&(ts<low+30)
  if ix.any(): bins.append({'start':low,'max_arm_speed':np.max(np.abs(v[ix,:6])).item(),'gripper_range_mm':(np.ptp(q[ix,6])*1000).item(),'max_gripper_external_N':np.max(np.abs(e[ix,6])).item(),'arm_range_rad':np.max(np.ptp(q[ix,:6],axis=0)).item()})
 summary['arms'][role]={'samples':len(rs),'span':[ts[0],ts[-1]],'interval_ms_percentiles':np.percentile(np.diff(ts)*1000,[50,95,99,100]).tolist(),'transitions':transitions,'position_ranges':list(zip(q.min(0).tolist(),q.max(0).tolist())),'max_abs_velocity':np.max(np.abs(v),axis=0).tolist(),'max_velocity_times':ts[np.argmax(np.abs(v),axis=0)].tolist(),'gripper_external_range_N':[e[:,6].min(),e[:,6].max()],'control_timing_examples':[r['data']['control_timing'] for r in rs if r['data']['control_timing']][:3],'activity_bins':bins}
np.savez(out/'arrays.npz',**{role+'_'+key:a for role,vals in arrays.items() for key,a in zip(['t','q','v','effort'],vals)})
(out/'summary.json').write_text(json.dumps(summary,indent=2)); print(json.dumps(summary,indent=2))
