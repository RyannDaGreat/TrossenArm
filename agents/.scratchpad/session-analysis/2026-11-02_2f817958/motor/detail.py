"""Command. Compute offline pair tracking and gripper plateau evidence."""
import json
from pathlib import Path
import numpy as np
out=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/motor'); data=np.load(out/'arrays.npz'); result={}
for side in ['left','right']:
 ft=data['follower_'+side+'_t']; fq=data['follower_'+side+'_q']; fv=data['follower_'+side+'_v']; fe=data['follower_'+side+'_effort']; lt=data['leader_'+side+'_t']; lq=data['leader_'+side+'_q']; lv=data['leader_'+side+'_v']
 aligned=np.column_stack([np.interp(ft,lt,lq[:,j]) for j in range(7)]); error=fq-aligned
 perjoint=[]
 for j in range(7):
  moving=np.abs(np.interp(ft,lt,lv[:,j]))>(0.003 if j==6 else 0.1)
  delays=np.arange(0,.501,.005); scores=[np.mean((fq[moving,j]-np.interp(ft[moving]-delay,lt,lq[:,j]))**2) for delay in delays]
  perjoint.append({'joint':j,'motion_best_delay_s':float(delays[np.argmin(scores)]),'motion_rms_no_delay':float(np.sqrt(scores[0])),'motion_rms_best_delay':float(np.sqrt(min(scores))),'abs_error_p50_p95_max':np.percentile(abs(error[:,j]),[50,95,100]).tolist(),'max_error_time':float(ft[np.argmax(abs(error[:,j]))])})
 episodes=[]
 # Observable near-closed leader with larger follower aperture: contact candidate only.
 candidate=(aligned[:,6]<.001)&(fq[:,6]>.003)&(np.abs(fv[:,6])<.002)
 edges=np.diff(np.r_[False,candidate,False].astype(int)); begins=np.where(edges==1)[0]; ends=np.where(edges==-1)[0]
 for a,b in zip(begins,ends):
  if ft[b-1]-ft[a]>=.5:
   episodes.append({'start':float(ft[a]),'end':float(ft[b-1]),'aperture_mm':np.percentile(fq[a:b,6]*1000,[10,50,90]).tolist(),'external_N_median':float(np.median(fe[a:b,6]))})
 # Top closure events and reopening after closure, defined by 3mm and 8mm hysteresis.
 cycles=[]; closed=False
 for i in range(len(ft)):
  if not closed and fq[i,6]<.003: cycles.append({'closed_at':float(ft[i]),'q_mm':float(fq[i,6]*1000)});closed=True
  elif closed and fq[i,6]>.008: cycles[-1]['reopened_at']=float(ft[i]);closed=False
 result[side]={'tracking':perjoint,'possible_contact_plateaus':episodes,'closure_reopening_events':cycles,'final_positions_leader':lq[-1].tolist(),'final_positions_follower':fq[-1].tolist()}
(out/'detail.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
