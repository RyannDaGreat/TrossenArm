"""Command. Verify local IK against synthetic FK targets without hardware."""
import json
import numpy as np
from ik import forward, solve_pose

limits = np.array([[-np.pi,np.pi],[0,np.pi],[0,2.356],[-1.57,1.57],[-1.57,1.57],[-np.pi,np.pi]])
seed = np.array([.2,1.4,1.8,-.5,.2,.3])
_, target = forward(seed + [.02,-.02,.02,.01,-.01,.02])
result = solve_pose(target, seed, limits, .1, 1e-6, 1e-6)
print('Nonzero six-joint target:', json.dumps(result))
target[:3,3] += [10,0,0]
try:
    solve_pose(target, seed, limits, .1, 1e-6, 1e-6)
except ValueError as error:
    print('Expected unreachable rejection:', error)
else:
    raise AssertionError('Unreachable target was accepted')
