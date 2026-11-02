"""Offline ownership, queue, recording barrier and API tests; never opens hardware."""
import asyncio
import json
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace as N
from unittest.mock import Mock, patch
sys.path.insert(0, 'web/source/backend')
import httpx
import telemetry
from telemetry import SnapshotRecorder, TelemetryWorker, capture_snapshot
from raw_telemetry import JOINT_FIELDS, CARTESIAN_FIELDS
from geometry import forward

positions = [0.2, 0, 0, 0, 0, 0.3, 0.01]
_, tool = forward(positions[:6])
cart = list(tool[:3, 3]) + [0, 0, 0]
class Fake:
    """SDK fixture that fails if any method runs off the owner thread."""
    def __init__(self):
        """Command. Capture the calling thread and initialize realistic SDK fields."""
        self.owner = threading.get_ident()
        self.calls = []
        self.output = N(joint=N(all=N(**{key: positions[:] for key in JOINT_FIELDS})),
                        cartesian=N(**{key: cart[:] for key in CARTESIAN_FIELDS}))
    def __getattr__(self, key):
        """Query. Return a checked mock getter. Args: key: SDK method. Returns: callable."""
        def getter():
            """Command. Assert exclusive ownership and return one SDK fixture value."""
            assert threading.get_ident() == self.owner, key
            self.calls.append(key)
            return {'get_error_information':'No error', 'get_robot_output':self.output,
                    'get_modes':['idle']*7, 'get_joint_limits':[N(position_min=-3, position_max=3)]*7,
                    'get_driver_version':'1.8.8','get_controller_version':'fixture'}[key]
        return getter

root = Path('agents/.scratchpad/forks/rollback-run/sensor-recordings')
r = SnapshotRecorder(root)
w = TelemetryWorker(r, {})
t = threading.Thread(target=w.run);t.start()
r.start({})
driver=Fake(); cache={}; roles=['leader_left','follower_left','leader_right','follower_right']
start=time.monotonic(); durations=[]
for i in range(100):
    before=time.monotonic()
    for role in roles:
        w.check(role)
        s=capture_snapshot(role,driver,cache,{'loop_seq':i,'loop_interval_s':.01})
        w.submit(s);durations.append(s.read_ns/1e6)
    time.sleep(max(0, .01-(time.monotonic()-before)))
state=r.stop(); elapsed=time.monotonic()-start
assert state['written_records']==400 and state['dropped_records']==0,state
rows=[json.loads(line) for line in (root/state['session_id']/'records.jsonl').read_text().splitlines()]
assert rows[0]['data']['raw']['joint']['positions']==positions
assert rows[-1]['data']['capture_sequence']==100
assert len(w.arms)==4 and not w.faults
assert driver.calls.count('get_driver_version')==4,driver.calls
w.close();t.join(2);assert not t.is_alive()
print(f'PASS: 400 robot records in {elapsed:.3f}s; zero drops; exclusive SDK owner; cached versions; capture mean={sum(durations)/len(durations):.3f}ms max={max(durations):.3f}ms')

r=SnapshotRecorder(root);w=TelemetryWorker(r,{})
r.start({}); cache={}
with patch.object(telemetry,'QUEUE_CAPACITY',2):
    for i in range(5):w.submit(capture_snapshot('leader_left',driver,cache,{}))
t=threading.Thread(target=w.run);t.start()
state=r.stop();w.close();t.join(2)
assert state['written_records']==2 and state['dropped_records']==3,state
print('PASS: overflow exactly accounted (2 written + 3 dropped), recording stop drains accepted captures')

r=SnapshotRecorder(root);w=TelemetryWorker(r,{})
event=threading.Event(); entered=threading.Event(); real_process=w.process

def delayed(sample,session):
    """Command. Delay first processing to exercise the recording-stop barrier. Args: sample/session: captured inputs. Returns: None."""
    entered.set();assert event.wait(2);real_process(sample,session)
w.process=delayed
t=threading.Thread(target=w.run);t.start();r.start({})
w.submit(capture_snapshot('leader_left',driver,{},{}));assert entered.wait(1)
result=[]
stopper=threading.Thread(target=lambda:result.append(r.stop()));stopper.start()
time.sleep(.03);assert stopper.is_alive();event.set();stopper.join(2)
assert result[0]['written_records']==1,result
w.close();t.join(2)
print('PASS: stop waits for in-flight worker sample before finalizing session')

import server
# Processing failures reach the owner; a queued stale sample also faults loudly.
r=SnapshotRecorder(root);w=TelemetryWorker(r,{})
driver.output.cartesian.positions[0]+=1
t=threading.Thread(target=w.run);t.start()
w.submit(capture_snapshot('leader_left',driver,{},{}))
for _ in range(100):
    if w.faults:break
    time.sleep(.002)
try:w.check('leader_left')
except RuntimeError as error:assert 'FK/controller mismatch' in str(error)
else:raise AssertionError('FK mismatch did not return to owner')
w.close();t.join(2);driver.output.cartesian.positions[0]-=1
r=SnapshotRecorder(root);w=TelemetryWorker(r,{})
from dataclasses import replace
stale=replace(capture_snapshot('leader_left',driver,{},{}),at_ns=time.monotonic_ns()-1_000_000_000)
w.submit(stale)
try:w.check('leader_left')
except RuntimeError as error:assert 'deadline' in str(error)
else:raise AssertionError('Stale capture was accepted')
print('PASS: asynchronous FK mismatch and stale processing both propagate to the sole owner')

# Shutdown keeps the processing worker alive for the motor owner's final idle publication.
hub=server.Observatory();ready=threading.Event();errors=[]
def owner_shutdown():
    """Command. Simulate owner final readback after shutdown begins. Returns: None."""
    owned=Fake();ready.set();hub.stop.wait()
    try:hub.publish('leader_left',owned)
    except Exception as error:errors.append(error)
owner=threading.Thread(target=owner_shutdown)
hub.pair=N(owner_thread=owner,snapshot=lambda:{})
hub.right_pair=N(owner_thread=None)
hub.launch(hub.processing.run)
owner.start();assert ready.wait(1)
hub.close();assert not errors,errors
assert hub.arms['leader_left']['ready'],hub.arms
print('PASS: shutdown permits final owner publication, then drains and joins processing worker')
