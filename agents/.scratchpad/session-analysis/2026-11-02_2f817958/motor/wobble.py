"""Command. Inspect candidate wrist oscillations in saved telemetry."""
from pathlib import Path
import numpy as np
p=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/motor');d=np.load(p/'arrays.npz')
for sec in [312,354,550,622]:
 ft=d['follower_left_t'];fq=d['follower_left_q'];lt=d['leader_left_t'];lq=d['leader_left_q'];print('WINDOW',sec)
 for t,q in zip(ft,fq):
  if sec<=t<sec+1:print(round(float(t),3),round(float(np.interp(t,lt,lq[:,4])),4),round(float(q[4]),4))
