"""Command. Inspect exceptional tracking episodes from saved arrays."""
from pathlib import Path
import numpy as np
p=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/motor'); d=np.load(p/'arrays.npz')
for side,lo,hi,j in [('left',258,266,5),('right',196,200,3),('left',367,370,4),('right',291,295,2)]:
 print('EXCEPTION',side,lo,hi,'joint',j)
 ft=d['follower_'+side+'_t'];fq=d['follower_'+side+'_q'];fv=d['follower_'+side+'_v'];lt=d['leader_'+side+'_t'];lq=d['leader_'+side+'_q'];
 for t in np.arange(lo,hi,.3):
  i=np.argmin(abs(ft-t)); k=np.argmin(abs(lt-t));print(round(float(ft[i]),3),'leader',round(float(lq[k,j]),4),'follower',round(float(fq[i,j]),4),'fvel',round(float(fv[i,j]),3))
for side in ['left','right']:
 ft=d['follower_'+side+'_t'];fq=d['follower_'+side+'_q'];lt=d['leader_'+side+'_t'];lq=d['leader_'+side+'_q']; candidates=[]
 for sec in range(1,690):
  fi=(ft>=sec)&(ft<sec+1);li=(lt>=sec)&(lt<sec+1)
  lr=np.ptp(lq[li,:6],axis=0);fr=np.ptp(fq[fi,:6],axis=0)
  for j in range(6):
   if lr[j]<.005 and fr[j]>.03:candidates.append((sec,j,float(lr[j]),float(fr[j])))
 print('STATIONARY_LEADER_FOLLOWER_TRANSIENTS',side,candidates)
