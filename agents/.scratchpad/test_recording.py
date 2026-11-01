"""Offline recording roundtrip: no server import and no hardware access."""
import json
from pathlib import Path
import shutil
import sys
import time
import subprocess
import numpy as np
import cv2
import imageio_ffmpeg
sys.path.insert(0, 'web/source/backend')
from recording import Recorder, identifier
root=Path('agents/.scratchpad/recording-test')
if root.exists(): shutil.rmtree(root)
r=Recorder(root)
s=r.start({'cameras':{'top':{'serial':'test'}}})
sid=s['session_id']
for i in range(30):
    r.submit('camera','top',np.full((64,80,3),i*5,dtype=np.uint8))
    r.submit('robot','leader_left',{'position':[i/30]*7})
    time.sleep(.01)
r.events(sid,'test-browser',{'events':[{'kind':'metadata','name':'Test camera'}]})
state=r.stop()
assert not state['active'] and not state['stopping'] and not state['errors'],state
path=root/sid
rows=[json.loads(x) for x in (path/'records.jsonl').read_text().splitlines()]
assert len(rows)==60 and state['camera_frames']['top']==30,state
cap=cv2.VideoCapture(str(path/'camera_top.mp4'))
assert cap.isOpened() and int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==30
cap.release()
raw=(path/'camera_top.mp4').read_bytes()
r.media(sid,'test-browser','video/mp4',0,raw[:len(raw)//2])
r.media(sid,'test-browser','video/mp4',1,raw[len(raw)//2:])
assert r.finish(sid,'test-browser')['complete']
assert (path/'clients/test-browser/browser.mp4').stat().st_size>0
try:r.media(sid,'test-browser','video/mp4',2,b'bad')
except ValueError:pass
else:raise AssertionError('accepted finalized upload')
try:identifier('../escape')
except ValueError:pass
else:raise AssertionError('accepted traversal')
r.start({})
r.events(r.session['session_id'],'disconnected',{'kind':'metadata'})
r.stop()
r.start({})
r.stop()
print('PASS: 30 camera frames, 30 robot records, MP4 decode, ordered browser upload/transcode, path/finalization guards, disconnected browser recovery')

import threading
r.start({})
with r.lock:
    producer=threading.Thread(target=lambda: [r.submit('robot', 'leader_left', {'index': i}) for i in range(40)])
    producer.start()
    producer.join(timeout=1)
    assert not producer.is_alive(), 'producer blocked behind metadata disk lock'
state=r.stop()
assert state['dropped_records']==0 and state['written_records']==40,state
print('PASS: recording metadata lock does not block producers or drop samples')

# Exercise startup while simulated captures arrive; no lock-contention losses.
finished=threading.Event()
def capture_during_start():
    """Command. Submit fake telemetry until the startup test signals completion."""
    while not finished.is_set():
        r.submit('robot','leader_left',{'position':[0]*7})
        time.sleep(.001)
producer=threading.Thread(target=capture_during_start)
producer.start()
for _ in range(10):
    r.start({})
    time.sleep(.01)
    state=r.stop()
    assert state['dropped_records']==0,state
finished.set()
producer.join()
print('PASS: concurrent captures across ten session starts/stops have zero drops')
