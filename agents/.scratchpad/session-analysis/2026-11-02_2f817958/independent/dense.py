"""Command. Extract dense offline wrist-camera engagement and release sheets."""
from pathlib import Path
import cv2
from PIL import Image,ImageDraw
root=Path('data/recordings/2026-11-02_19-00-04_-0500_2f817958')
out=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/independent')
for start,end in [(325,391),(590,681)]:
    times=list(range(start,end,5))
    sheet=Image.new('RGB',(1280,len(times)*260))
    draw=ImageDraw.Draw(sheet)
    for j,view in enumerate(['left','right']):
        cap=cv2.VideoCapture(str(root/f'camera_{view}.mp4'))
        for n,t in enumerate(times):
            cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
            ok,frame=cap.read()
            assert ok,(view,t)
            sheet.paste(Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((640,240)),(j*640,n*260+20))
            draw.text((j*640,n*260),f'{view} {t}s',fill='white')
        cap.release()
    sheet.save(out/f'dense-{start}-{end}.jpg')
    print('Created dense sheet',start,end)
