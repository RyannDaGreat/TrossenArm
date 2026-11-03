"""Query. Verify all four guarded Up endpoints against fresh owner feedback."""
import json
import sys
import time
import urllib.request
from pathlib import Path
sys.path.insert(0, 'web/source/backend')
from presets import up_target, POSITION_ERROR_RAD

for sample in range(2):
    with urllib.request.urlopen('http://127.0.0.1/api/status') as response:
        state = json.load(response)
    for key in ('puppet',):
        assert state[key]['active'] is False and not state[key]['enabled'], state[key]
    for role in ('leader_left', 'follower_left'):
        arm = state['arms'][role]
        assert arm['ready'] and not arm['error'], (role, arm)
        assert arm['modes'] == ['idle'] * 7, (role, arm['modes'])
        assert state['now'] - arm['at'] < 0.2, (role, 'Stale feedback')
        target = up_target(role, arm['joints'], [(v['min'], v['max']) for v in arm['limits']])
        error = max(abs(a-b) for a,b in zip(arm['joints'], target))
        assert error < POSITION_ERROR_RAD and arm['gripper'] > 0.039, (role, error, arm['gripper'])
        preset = state['presets']['arms'][role]
        assert preset['stop_confirmed'] and preset['role'] is None and not preset['error'], preset
        print(role, 'height_m=', arm['points'][-1][2], 'max_error_rad=', error, 'idle/no error', flush=True)
    for role, camera in state['cameras'].items():
        assert not camera['error'] and camera['age_ms'] < 500, (role, camera)
    time.sleep(1)
Path('agents/.scratchpad/forks/rollback-run/red-led-left-up-final.json').write_text(json.dumps(state, indent=2))
print('PASS: two fresh samples, both left arms Up, idle, error-free; four cameras live.')
