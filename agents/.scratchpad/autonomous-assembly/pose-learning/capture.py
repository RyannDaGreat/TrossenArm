"""Command. Preserve timestamped read-only snapshots until explicitly stopped."""
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path('agents/.scratchpad/autonomous-assembly/pose-learning')
INTERVAL_S = 2
IDLE_INTERVAL_S = 30
JOINT_CHANGE_RAD = .008
GRIPPER_CHANGE_M = .001
BASE = 'http://127.0.0.1/api/'
ROOT.joinpath('snapshots').mkdir(exist_ok=True)
last_saved = 0
last_joints = None
last_grippers = None
last_modes = None
while not ROOT.joinpath('stop').exists():
    started = time.monotonic()
    stamp = time.time_ns()
    with urllib.request.urlopen(BASE + 'status', timeout=3) as response:
        initial_bytes = response.read()
    initial = json.loads(initial_bytes)
    joints = [value for role, arm in initial['arms'].items()
              if role.startswith('follower') for value in arm['joints']]
    grippers = [arm['gripper'] for role, arm in initial['arms'].items() if role.startswith('follower')]
    modes = [arm['modes'] for role, arm in initial['arms'].items() if role.startswith('follower')]
    changed = (last_joints is None
               or max(abs(a-b) for a, b in zip(joints, last_joints)) >= JOINT_CHANGE_RAD
               or max(abs(a-b) for a, b in zip(grippers, last_grippers)) >= GRIPPER_CHANGE_M
               or modes != last_modes)
    if not changed and started - last_saved < IDLE_INTERVAL_S:
        time.sleep(INTERVAL_S)
        continue
    folder = ROOT / 'snapshots' / str(stamp)
    folder.mkdir()
    timing = {}
    folder.joinpath('status-before.json').write_bytes(initial_bytes)
    timing['status-before.json'] = [stamp, time.time_ns()]
    for endpoint, filename in [*[
        ('camera/' + camera + '/snapshot.jpg', camera + '.jpg')
        for camera in ('left', 'right', 'top', 'bottom')], ('status', 'status-after.json')]:
        before = time.time_ns()
        with urllib.request.urlopen(BASE + endpoint, timeout=3) as response:
            folder.joinpath(filename).write_bytes(response.read())
        timing[filename] = [before, time.time_ns()]
    folder.joinpath('timing.json').write_text(json.dumps(timing))
    status = json.loads(folder.joinpath('status-after.json').read_text())
    result = {'time_ns': stamp, 'folder': str(folder), 'arms': {
        role: {'xyz': [row[3] for row in arm['tool'][:3]],
               'joints': arm['joints'], 'gripper': arm['gripper'], 'age_s': status['now'] - arm['at'],
               'modes': arm['modes'], 'error': arm['error']}
        for role, arm in status['arms'].items() if role.startswith('follower')}}
    with ROOT.joinpath('observations.jsonl').open('a') as stream:
        stream.write(json.dumps(result) + '\n')
    print(json.dumps(result), flush=True)
    last_saved, last_joints, last_grippers, last_modes = started, joints, grippers, modes
    time.sleep(max(0, INTERVAL_S - (time.monotonic() - started)))
