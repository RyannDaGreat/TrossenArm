"""Offline regression: delayed updates cannot amplify target steps; no hardware calls."""
import speed_test

p = speed_test.p
bounds = [(-2, 2)]*7
for factor in (1, 2, 3):
    speeds = p.follower_speeds([10]*7, factor)
    for sign in (-1, 1):
        desired = [sign]*7
        normal, _ = p.limited_target([0]*7, desired, bounds, speeds, 1/p.LOOP_HZ)
        for elapsed in (.04, .08, .1):
            delayed, _ = p.limited_target([0]*7, desired, bounds, speeds, elapsed)
            assert delayed == normal, (factor, sign, elapsed, normal, delayed)
        early, _ = p.limited_target([0]*7, desired, bounds, speeds, .01)
        assert early == [sign*v*.01 for v in speeds]
try:
    p.limited_target([0]*7, [1]*7, bounds, speeds, .100001)
except ValueError as error:
    assert str(error) == 'Missed control deadline'
else:
    raise AssertionError('Deadline guard failed')
print('PASS: delayed20/40/80/100ms steps equal across both directions, all7 joints, all3 factors; short step and missed deadline preserved')
