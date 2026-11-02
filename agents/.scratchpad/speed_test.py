"""Offline speed experiment checks; SDK calls are mocked by the imported suite."""
import math
import threading
from unittest.mock import Mock
import puppet_offline_test as baseline

p = baseline.puppet
assert p.LOOP_HZ == 50 and p.TARGET_HORIZON_SECONDS == .06
for side in ('left', 'right'):
    for factor in (1, 2, 3):
        owner = p.LeftPair(threading.Event(), Mock(), side=side)
        owner.drivers = {owner.leader: baseline.fake_driver(), owner.follower: baseline.fake_driver()}
        owner.set_state(mode='ready')
        owner.request('arm', 'speed-test', 1, speed_multiplier=factor)
        owner.activate(owner.generation, p.time.monotonic())
        expected = [min(.5*factor, 1)]*3 + [min(1.5*factor, 1)]*3 + [.06*factor]
        assert owner.speeds == expected
        assert owner.snapshot()['speed_multiplier'] == factor
        assert owner.halt()
        assert owner.drivers[owner.follower].get_modes() == [p.arm.Mode.idle]*7
for factor in (0, 3.01, math.inf, math.nan, True):
    try:
        p.follower_speeds([10]*7, factor)
    except ValueError:
        pass  # Expected invalid input rejection.
    else:
        raise AssertionError(f'Accepted {factor}')
for factor in (1, 2, 3):
    speeds = p.follower_speeds([10]*7, factor)
    target, _ = p.limited_target([0]*7, [1]*7, [(-2, 2)]*7, speeds, .02)
    assert target == [v*.02 for v in speeds]
print('PASS: both pair activations at 1/2/3x, controller caps, invalid factors, proportional target steps, original 50Hz/60ms and lifecycle suite')

from server import PuppetRequest
from pydantic import ValidationError
for factor in (1, 2, 3):
    assert PuppetRequest(action='arm', client='speed-api-test', sequence=1, speed_multiplier=factor).speed_multiplier == factor
for factor in (0, 4, float('nan'), float('inf'), True, '3'):
    try:
        PuppetRequest(action='arm', client='speed-api-test', sequence=1, speed_multiplier=factor)
    except ValidationError:
        pass  # Expected malformed request rejection.
    else:
        raise AssertionError(f'API accepted {factor}')
print('PASS: actual API model accepts numeric1/2/3 and rejects out-of-range/nonfinite/bool/string')
