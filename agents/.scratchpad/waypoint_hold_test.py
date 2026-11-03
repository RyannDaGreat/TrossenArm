"""Mock-only waypoint hold and next contract tests."""
import asyncio
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parent))
from presets_offline_test import Tests as Fixtures
import presets
import server
import trossen_arm as arm

class HoldTests(Fixtures):
    """Command. Exercise hold lifecycle through memory-only fixtures."""
    def waypoint(self, action='start', **options):
        """Command. Submit ordered fixture waypoint with default held endpoint."""
        self.seq += 1
        self.p.request(action, 'test-browser', self.seq, 'follower_left', 'waypoint',
                       options.pop('target', [0.21, 0, 0, 0, 0, 0.3, 0.01]),
                       options.pop('duration_s', 1), **{'hold_at_end':True, **options})
    def holding(self):
        """Command. Complete a held waypoint with live heartbeat."""
        self.waypoint(); self.tick(); self.clock += 1; self.request('hold'); self.tick()
        self.assertEqual(self.p.snapshot()['mode'], 'holding')
    def test_hold_then_next_without_idle_or_reference_jump(self):
        """Command. Verify held endpoint and next target stay in position mode."""
        self.holding()
        self.assertTrue(self.p.snapshot()['active']); self.assertTrue(self.p.busy())
        self.d.writes.clear(); self.d.positions[0] += .001
        self.waypoint('next', target=[.22,0,0,0,0,.3,.01]); self.tick()
        self.assertEqual(self.p.snapshot()['mode'], 'moving')
        self.assertEqual(len(self.d.writes), 1)
        self.assertEqual(self.d.writes[0][0], 'set_all_positions')
        self.assertEqual(self.d.writes[0][1][1], 1)
    def test_default_is_idle(self):
        """Command. Preserve default waypoint idle endpoint."""
        self.waypoint(hold_at_end=False); self.tick(); self.clock+=1; self.request('hold'); self.tick()
        self.assertFalse(self.p.busy()); self.assertEqual(self.d.modes,[arm.Mode.idle]*7)
    def test_held_expiry_stop_shutdown(self):
        """Command. Verify all three release paths idle the owner."""
        for kind in ('expiry','stop','shutdown'):
            self.holding()
            if kind=='expiry': self.clock+=.51
            elif kind=='stop': self.request('stop')
            else: self.p.stop.set()
            self.tick(); self.assertFalse(self.p.busy()); self.assertEqual(self.d.modes,[arm.Mode.idle]*7)
            self.p.stop.clear()
    def test_next_rejected_while_moving_wrong_client_stale_expired(self):
        """Command. Reject next without current ordered same-client held intent."""
        with self.assertRaises(ValueError): self.waypoint('next')
        self.waypoint(); self.tick()
        with self.assertRaises(ValueError): self.waypoint('next')
        self.clock+=1; self.request('hold'); self.tick()
        with self.assertRaises(ValueError): self.p.request('next','other-client',99,'follower_left','waypoint',[.2]*7,1,False,True)
        with self.assertRaises(ValueError): self.p.request('next','test-browser',1,'follower_left','waypoint',[.2]*7,1,False,True)
        self.clock+=.51
        with self.assertRaises(ValueError): self.waypoint('next')
    def test_next_fresh_bounds_and_speed_validation(self):
        """Command. Reject unsafe next using current feedback and factory limits."""
        for target,duration in (([4,0,0,0,0,.3,.01],1),([.8,0,0,0,0,.3,.01],.01)):
            self.holding(); self.d.writes.clear()
            self.waypoint('next',target=target,duration_s=duration); self.tick()
            self.assertFalse(self.p.busy()); self.assertEqual(self.d.writes,[('set_all_modes',(arm.Mode.idle,))])
        self.holding();self.d.velocity[0]=.2;self.waypoint('next');self.tick()
        self.assertFalse(self.p.busy())
    def test_held_faults_modes_bounds_velocity_late_reads(self):
        """Command. Retain all owner guards during held review."""
        for kind in ('fault','modes','bounds','velocity','late','drift'):
            self.setUp(); self.holding()
            original=self.d.call
            def call(method,*args):
                """Command. Inject one explicit owner failure."""
                if kind=='fault' and method=='get_error_information': return 'fault'
                if kind=='late' and method=='get_all_positions': self.clock+=.2
                return original(method,*args)
            if kind=='modes': self.d.modes[0]=arm.Mode.idle
            if kind=='bounds': self.d.positions[0]=5
            if kind=='velocity': self.d.velocity[0]=2
            if kind=='drift': self.d.positions[1]+=.1
            self.p.tick('follower_left',call);self.assertFalse(self.p.busy())
    def test_contact_replaces_gripper_target_only(self):
        """Command. Hold actual opening after stationary closing shortfall."""
        self.waypoint(target=[.21,0,0,0,0,.3,0],allow_gripper_contact=True);self.tick()
        self.d.positions[6]=.005; self.clock+=2;self.request('hold');self.tick()
        self.assertEqual(self.p.snapshot()['result'],'gripper_stopped_short')
        self.assertEqual(self.p.snapshot()['mode'],'holding')
        self.assertEqual(self.p.target,[.21,0,0,0,0,.3,.005])
        self.assertEqual(self.d.writes[-1],('set_all_positions',(self.p.target,0.0,False)))
    def test_next_read_cancellation_blocks_write(self):
        """Command. Reject a next target if Stop arrives during fresh reads."""
        self.holding();self.waypoint('next');self.d.writes.clear()
        def cancel(method):
            """Command. Cancel when the owner reads positions."""
            if method=='get_all_positions': self.request('stop')
        self.d.hook=cancel;self.tick()
        self.assertEqual(self.d.writes,[('set_all_modes',(arm.Mode.idle,))])
    def test_next_rejects_newly_deviated_hold(self):
        """Command. Fresh next feedback must still satisfy the previous held endpoint."""
        self.holding(); self.d.positions[1]+=.1; self.d.writes.clear()
        self.waypoint('next'); self.tick()
        self.assertIn('endpoint tolerance',self.p.snapshot()['error'])
        self.assertEqual(self.d.writes,[('set_all_modes',(arm.Mode.idle,))])
    def test_next_during_held_read_keeps_owner(self):
        """Command. A next request during held reads queues without an idle transition."""
        self.holding(); self.d.writes.clear()
        def enqueue(method):
            """Command. Queue explicit next during the old held read."""
            if method=='get_all_positions':
                self.d.hook=None
                self.waypoint('next',target=[.22,0,0,0,0,.3,.01])
        self.d.hook=enqueue; self.tick()
        self.assertEqual(self.p.snapshot()['mode'],'queued')
        self.assertEqual(self.d.writes,[])
        self.tick();self.assertEqual(self.p.snapshot()['mode'],'moving')
        self.assertFalse(any(method=='set_all_modes' for method,args in self.d.writes))
    def test_hold_api(self):
        """Command. Validate next and strict hold flag without starting hardware."""
        async def check():
            """Command. Submit in-memory API requests."""
            transport=httpx.ASGITransport(app=server.app)
            with patch.object(server.hub,'presets',self.p):
                async with httpx.AsyncClient(transport=transport,base_url='http://fixture') as c:
                    body=dict(action='start',preset='waypoint',role='follower_left',client='test-browser',sequence=1,target=[.21,0,0,0,0,.3,.01],duration_s=1,hold_at_end=True)
                    headers={'Origin':'http://fixture'}
                    for bad in (dict(hold_at_end='true'),dict(preset='up'),dict(role='leader_left')):
                        self.assertEqual((await c.post('/api/presets',json={**body,**bad},headers=headers)).status_code,422)
                    self.assertEqual((await c.post('/api/presets',json=body,headers=headers)).status_code,200)
                    self.seq=1;self.tick();self.clock+=1;self.request('hold');self.tick()
                    body.update(action='next',sequence=self.seq+1)
                    self.assertEqual((await c.post('/api/presets',json=body,headers=headers)).status_code,200)
                    self.assertEqual(self.p.snapshot()['mode'],'queued')
                    self.assertEqual((await c.post('/api/presets',json={**body,'action':'hold','sequence':99},headers=headers)).status_code,422)
        asyncio.run(check())

if __name__=='__main__':
    suite=unittest.TestSuite(HoldTests(name) for name in unittest.defaultTestLoader.getTestCaseNames(HoldTests) if name in HoldTests.__dict__)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
