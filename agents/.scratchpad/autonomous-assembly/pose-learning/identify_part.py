"""Command. Extract original pre-grasp images to identify the retained part offline."""
import json
from datetime import datetime
from pathlib import Path
import cv2

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
events = [json.loads(line) for line in ROOT.parent.joinpath('chronology.jsonl').read_text().splitlines()]
closures = []
for event in events:
    if event.get('event') == 'start' and event['role'] == 'follower_right':
        request = event['request']
        print(datetime.fromtimestamp(event['time_ns'] / 1e9).isoformat(), request['target'][6], event['before']['gripper'])
        if request['target'][6] < event['before']['gripper'] - .005:
            closures.append(event)

recording = Path('data/recordings/2026-11-02_19-28-31_-0500_86a1909a')
frames = []
with recording.joinpath('records.jsonl').open() as source:
    for line in source:
        row = json.loads(line)
        if row['kind'] == 'camera' and row['source'] == 'right':
            frames.append(row)
capture = cv2.VideoCapture(str(recording / 'camera_right.mp4'))
for index, closure in enumerate(closures):
    for offset_s in [-2, 0, 3, 7, 23, 43]:
        requested = closure['time_ns'] + offset_s * 1_000_000_000
        sample = min(frames, key=lambda row: abs(row['server_time_ns'] - requested))
        capture.set(cv2.CAP_PROP_POS_FRAMES, sample['video_frame_index'])
        ok, frame = capture.read()
        if not ok:
            raise RuntimeError('Recorded frame unavailable: ' + str(sample))
        filename = ROOT / f'closure-{index}-{offset_s}s.jpg'
        if not cv2.imwrite(str(filename), frame):
            raise RuntimeError('Could not save ' + str(filename))
        print(filename, sample['video_frame_index'], sample['server_time_ns'])
capture.release()
