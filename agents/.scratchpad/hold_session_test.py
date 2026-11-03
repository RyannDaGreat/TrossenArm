"""Memory-only runner tests; no sockets, drivers or service changes."""
import asyncio
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import httpx

spec=importlib.util.spec_from_file_location('hold_session',Path(__file__).with_name('hold_session.py'))
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

class RunnerTests(unittest.IsolatedAsyncioTestCase):
    """Command. Exercise runner heartbeat, file handoff, timeout and Stop."""
    async def exercise(self, timeout=2, follow=True, heartbeat_error=False):
        """Command. Run one isolated mock session; return its requests and error."""
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temporary:
            root=Path(temporary)
            (root/'hold-session.json').write_text(json.dumps(dict(role='follower_left',target=[0]*7,duration_s=.1,review_timeout_s=timeout)))
            calls=[]
            preset=dict(mode='ready',role=None,error=None,stop_confirmed=True)
            async def respond(request):
                """Command. Emulate HTTP API in memory, delaying camera reads."""
                if request.url.path=='/api/presets':
                    body=json.loads(request.content);calls.append(body)
                    if body['action'] in ('start','next'):
                        preset.update(mode='holding',role='follower_left',stop_confirmed=False)
                    elif body['action']=='stop': preset.update(mode='ready',role=None,stop_confirmed=True)
                    elif heartbeat_error: return httpx.Response(503,json={'detail':'fixture heartbeat failure'})
                    return httpx.Response(200,json={})
                if request.url.path=='/api/status':
                    return httpx.Response(200,json=dict(presets={'arms':{'follower_left':dict(preset)}},arms={'follower_left':dict(error=None,ready=True)}))
                if request.url.path=='/api/recording/status':
                    return httpx.Response(200,json=dict(active=True,session_id='fixture'))
                await asyncio.sleep(.035)
                return httpx.Response(200,content=b'fixture-image')
            async def handoff():
                """Command. Simulate review by writing explicit next, then Stop."""
                for stage in range(2):
                    while len(list(root.glob('hold-*/stage-*/status-after.json'))) <= stage:
                        await asyncio.sleep(.01)
                    data={'action':'next','target':[0]*7,'duration_s':.1} if stage==0 else {'action':'stop'}
                    (root/'hold-next.json').write_text(json.dumps(data))
            factory=httpx.AsyncClient
            def client(**options):
                """Command. Construct mock-only AsyncClient with no network transport."""
                return factory(transport=httpx.MockTransport(respond),**options)
            error=None
            worker=asyncio.create_task(handoff()) if follow else None
            with patch.object(runner,'ROOT',root),patch.object(runner.httpx,'AsyncClient',client):
                try: await runner.run()
                except (TimeoutError,httpx.HTTPStatusError) as expected: error=expected
                finally:
                    if worker:
                        worker.cancel()
                        await asyncio.gather(worker,return_exceptions=True)
            self.assertEqual(calls[-1]['action'],'stop')
            self.assertEqual([c['sequence'] for c in calls],list(range(1,len(calls)+1)))
            self.assertEqual(len(set(c['client'] for c in calls)),1)
            chronology=[json.loads(line) for line in (root/'chronology.jsonl').read_text().splitlines()]
            self.assertEqual(chronology[-1]['event'],'end')
            return calls,error
    async def test_explicit_handoff_heartbeats_and_stop(self):
        """Command. Continue only after file review while camera downloads preserve heartbeat."""
        calls,error=await self.exercise()
        self.assertIsNone(error)
        self.assertEqual([c['action'] for c in calls if c['action']!='hold'],['start','next','stop'])
        self.assertGreaterEqual(sum(c['action']=='hold' for c in calls),2)
    async def test_review_timeout_stops_without_next(self):
        """Command. Report timeout and Stop without any automatic next motion."""
        calls,error=await self.exercise(timeout=.2,follow=False)
        self.assertIsInstance(error,TimeoutError)
        self.assertFalse(any(c['action']=='next' for c in calls))
    async def test_heartbeat_failure_stops_and_propagates(self):
        """Command. Propagate heartbeat HTTP error and Stop the selected follower."""
        calls,error=await self.exercise(follow=False,heartbeat_error=True)
        self.assertIsInstance(error,httpx.HTTPStatusError)
        self.assertFalse(any(c['action']=='next' for c in calls))

if __name__=='__main__': unittest.main(verbosity=2)
