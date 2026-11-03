"""Command. Extract offline side-camera evidence and summarize browser events."""
from pathlib import Path
from collections import Counter
import json
import cv2
from PIL import Image, ImageDraw
root=Path('data/recordings/2026-11-02_19-00-04_-0500_2f817958')
out=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/independent')
for view in ['left','right']:
    cap=cv2.VideoCapture(str(root/f'camera_{view}.mp4'))
    times=list(range(0,696,30))+[695]
    sheet=Image.new('RGB',(1280,260*((len(times)+3)//4)))
    d=ImageDraw.Draw(sheet)
    for n,t in enumerate(times):
        cap.set(cv2.CAP_PROP_POS_MSEC,1000*t)
        ok,frame=cap.read()
        assert ok,(view,t)
        x=(n%4)*320;y=(n//4)*260
        sheet.paste(Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((320,240)),(x,y+20))
        d.text((x,y),str(t),fill='white')
    sheet.save(out/f'{view}-whole.jpg')
    for t in [150,220,420,460,500,560,600,650,680,695]:
        cap.set(cv2.CAP_PROP_POS_MSEC,1000*t)
        ok,frame=cap.read()
        assert ok,(view,t)
        cv2.imwrite(str(out/f'{view}-{t}.jpg'),frame)
    cap.release()
counts=Counter()
nonclock=[]
for path in root.glob('clients/*/events.jsonl'):
    for line in path.open():
        for e in json.loads(line)['data']['events']:
            counts[e['type']]+=1
            if e['type'] not in ['clock_sync','xr_pose']:
                nonclock.append(e)
print(counts)
print(json.dumps(nonclock,indent=2))
print('Created side-camera sheets and snapshots')
