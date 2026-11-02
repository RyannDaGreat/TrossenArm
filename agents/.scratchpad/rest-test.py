"""Offline checks for the captured Rest targets and shared guarded session."""
import importlib.util
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import presets_offline_test as base
presets = base.presets


class RestTests(base.Tests):
    """Command fixtures use memory-only SDK calls."""

    def test_capture_all_roles_and_complete(self):
        """Command. Match captured axes exactly and finish each Rest with confirmed idle."""
        capture = json.loads((HERE / 'rest-capture.json').read_text())
        for role in presets.ROLES:
            with self.subTest(role=role):
                expected = capture['arms'][role]['joints'] + [max(0, capture['arms'][role]['gripper'])]
                self.seq += 1
                self.p.request('start', 'test-browser', self.seq, role, 'rest')
                self.p.tick(role, self.d.call)
                self.assertEqual(self.p.target, expected)
                self.assertEqual(self.p.snapshot()['preset'], 'rest')
                with self.assertRaises(ValueError):
                    self.p.request('start', 'test-browser', self.seq + 1, role, 'up')
                self.clock += presets.DURATION_SECONDS
                self.seq += 1
                self.p.request('hold', 'test-browser', self.seq, role)
                self.p.tick(role, self.d.call)
                self.assertTrue(self.p.snapshot()['stop_confirmed'])
                self.assertIsNone(self.p.snapshot()['error'])

    def test_rest_rejects_bounds_and_unknown_names(self):
        """Command. Reject invalid target bounds and preset names before position writes."""
        with self.assertRaises(ValueError):
            self.p.request('start', 'test-browser', 1, 'follower_left', 'other')
        self.d.bounds[0] = (-0.5, 0.5)
        self.p.request('start', 'test-browser', 1, 'follower_left', 'rest')
        self.tick()
        self.assertIn('Rest pose does not fit', self.p.snapshot()['error'])
        self.assertFalse(any(name == 'set_all_positions' for name, args in self.d.writes))

    def test_group_routes_rest_and_excludes_up(self):
        """Command. Keep Up and Rest mutually exclusive within the selected arm channel."""
        group = presets.PresetGroup(threading.Event())
        group.pair = self.p.pair
        group.connected('follower_left')
        group.request('start', 'test-browser', 1, 'follower_left', 'rest')
        with self.assertRaises(ValueError):
            group.request('start', 'test-browser', 2, 'follower_left', 'up')
        group.tick('follower_left', self.d.call)
        self.assertEqual(group.sessions['follower_left'].target, presets.REST_POSITIONS['follower_left'])

    def test_rest_api(self):
        """Command. Validate API enum and forwarding without lifespan or real SDK owners."""
        import asyncio
        import httpx
        async def check():
            """Command. Send requests only to the in-memory ASGI transport."""
            with patch.object(base.server.hub.presets, 'request') as request:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=base.server.app), base_url='http://fixture') as client:
                    body = dict(action='start', role='leader_left', client='test-browser', sequence=1, preset='rest')
                    response = await client.post('/api/presets', json=body, headers={'Origin': 'http://fixture'})
                    self.assertEqual(response.status_code, 200)
                    request.assert_called_once_with('start', 'test-browser', 1, 'leader_left', 'rest')
                    response = await client.post('/api/presets', json={**body, 'preset': 'unknown'}, headers={'Origin': 'http://fixture'})
                    self.assertEqual(response.status_code, 422)
        asyncio.run(check())


if __name__ == '__main__':
    unittest.main(verbosity=2)
