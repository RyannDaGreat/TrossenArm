"""Command. Inspect wrist roll during saved dual-grip intervals."""
from pathlib import Path
import numpy as np
p=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/motor');d=np.load(p/'arrays.npz')
for sec in range(180,371,5):
 row=[sec]
 for side in ['left','right']:
  ft=d['follower_'+side+'_t'];fq=d['follower_'+side+'_q'];lt=d['leader_'+side+'_t'];lq=d['leader_'+side+'_q'];i=np.argmin(abs(ft-sec));k=np.argmin(abs(lt-sec)); row.extend([round(float(fq[i,5])*180/np.pi,1),round(float(fq[i,6])*1000,2),round(float(lq[k,6])*1000,2)])
 print(row)
