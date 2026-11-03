"""Command. Extract offline, timestamped contact sheets from stored camera files."""
from pathlib import Path
import cv2
from PIL import Image, ImageDraw
ROOT=Path('data/recordings/2026-11-02_19-00-04_-0500_2f817958')
OUT=Path('agents/.scratchpad/session-analysis/2026-11-02_2f817958/visual')
for start,end,step in [(400,530,5),(530,696,5),(0,170,10),(160,250,5)]:
    times=list(range(start,end,step))
    sheet=Image.new('RGB',(1280,510*((len(times)+1)//2)))
    draw=ImageDraw.Draw(sheet)
    for n,t in enumerate(times):
        for j,view in enumerate(['top','bottom']):
            cap=cv2.VideoCapture(str(ROOT/f'camera_{view}.mp4'))
            cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
            ok,frame=cap.read()
            cap.release()
            assert ok,(view,t)
            im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((320,240))
            x=(n%2)*640+j*320;y=(n//2)*510
            sheet.paste(im,(x,y+30))
            draw.text((x+5,y+5),f'{view} {t//60:02}:{t%60:02}',fill='white')
    sheet.save(OUT/f'paired-{start}-{end}.jpg')
    print('Created',start,end,len(times),'timestamps')
