"""Offline waypoint validation using existing memory-only owners."""
import asyncio
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lifecycle_test import Tests, presets, server, arm


class Waypoints(Tests):
    """Mock-only follower waypoint regression cases."""
    def start(self, **options):
        """Command. Queue a small, bounded fixture waypoint. Returns: None."""
        self.seq += 1
        target = self.d.positions[:]
        target[0] += .1
        target[6] = .005
        self.p.request('start', 'test-browser', self.seq, options.pop('role', 'follower_left'), 'waypoint',
                       options.pop('target', target), options.pop('duration_s', 2), **options)
    def test_waypoint_reached(self):
        """Command. Verify duration, owner routing and explicit reached result."""
        self.start(); self.tick()
        self.assertEqual(self.d.writes[-1][1][1], 2)
        self.clock += 2; self.request('hold'); self.tick()
        self.assertEqual(self.p.snapshot()['result'], 'reached')
    def test_waypoint_validation(self):
        """Command. Reject leaders, malformed/nonfinite targets and durations without writes."""
        for options in [dict(role='leader_left'), dict(target=[0]*6), dict(target=[float('nan')]*7),
                        dict(duration_s=0), dict(duration_s=float('inf'))]:
            with self.assertRaises(ValueError): self.start(**options)
        self.assertEqual(self.d.writes, [])
    def test_waypoint_factory_and_speed_bounds(self):
        """Command. Reject out-of-bound targets and overly short motion before position writes."""
        for options in [dict(target=[4]+[0]*6), dict(duration_s=.01)]:
            self.start(**options); self.tick()
            self.assertTrue(self.p.snapshot()['error'])
        self.assertTrue(all(method == 'set_all_modes' and args == (arm.Mode.idle,) for method,args in self.d.writes))
    def test_waypoint_cancel(self):
        """Command. Keep heartbeat and cancellation mandatory."""
        self.start(); self.request('stop'); self.tick()
        self.assertFalse(self.p.busy())
        self.start(); self.clock += .6; self.tick()
        self.assertFalse(self.p.busy())
        self.assertTrue(all(method == 'set_all_modes' and args == (arm.Mode.idle,) for method,args in self.d.writes))
    def test_contact_requires_closing(self):
        """Command. Reject opening-contact opt-in without position writes."""
        self.start(target=self.d.positions[:6]+[.02], allow_gripper_contact=True); self.tick()
        self.assertIn('closing', self.p.snapshot()['error'])
    def test_contact_result_and_arm_endpoint(self):
        """Command. Distinguish stopped-short gripper from reached and preserve arm endpoint checks."""
        for allowed, arm_error, expected in [(True,0,'gripper_stopped_short'), (False,0,'target_not_reached'), (True,.1,'target_not_reached')]:
            self.d.positions[6] = .03
            self.start(allow_gripper_contact=allowed); self.tick()
            self.d.positions[6] = .02
            self.d.positions[1] += arm_error
            self.clock += 3; self.request('hold'); self.tick()
            state = self.p.snapshot()
            self.assertEqual(state['result'], expected)
            self.assertEqual(state['actual_positions'][6], .02)
            self.assertEqual(state['error'] is None, expected == 'gripper_stopped_short')
    def test_waypoint_schema(self):
        """Command. Validate strict same-origin API and follower-only request routing."""
        async def check():
            """Command. Send ASGI requests without startup or hardware."""
            transport = httpx.ASGITransport(app=server.app)
            body = dict(action='start',preset='waypoint',role='follower_left',client='test-browser',sequence=1,target=self.d.positions,duration_s=2)
            headers={'Origin':'http://fixture'}
            with patch.object(server.hub,'presets',self.p):
                async with httpx.AsyncClient(transport=transport,base_url='http://fixture') as client:
                    self.assertEqual((await client.post('/api/presets',json=body)).status_code,403)
                    for change in [dict(role='leader_left'),dict(target=[0]*6),dict(target=['0']*7),dict(duration_s='2'),dict(allow_gripper_contact=1),dict(extra=1)]:
                        self.assertEqual((await client.post('/api/presets',json={**body,**change},headers=headers)).status_code,422)
                    self.assertEqual((await client.post('/api/presets',json=body,headers=headers)).status_code,200)
                    self.assertEqual(self.d.writes,[])
        asyncio.run(check())

if __name__ == '__main__':
    unittest.main(verbosity=2)
