"""Run from Git root with uv run --locked --extra robot agents/.scratchpad/hold_session.py.

Read agents/.scratchpad/autonomous-assembly/hold-session.json:
{"role":"follower_left","target":[0,1,1,0,0,0,0.02],"duration_s":3,
 "review_timeout_s":60,"base":"http://127.0.0.1"}
The example is syntax only; it does not define a cleared physical path.
While holding, save status and four camera views in hold-<time_ns>/stage-N/.
To continue, atomically write hold-next.json with action="next", target,
duration_s and optional allow_gripper_contact. To finish, write {"action":"stop"}.
Each inbox file is consumed once; there are no automatic next moves. A review
that exceeds review_timeout_s fails and sends Stop. Heartbeats stay at 0.1s.
"""
import asyncio
import json
import math
from pathlib import Path
import time
import uuid

import httpx

ROOT = Path('agents/.scratchpad/autonomous-assembly')
HEARTBEAT_SECONDS = 0.1
POLL_SECONDS = 0.1
HTTP_TIMEOUT_SECONDS = 3
MOVE_SETTLE_TIMEOUT_SECONDS = 5
STOP_TIMEOUT_SECONDS = 3
CAMERAS = ('top', 'bottom', 'right', 'left')


def log(event, **data):
    """Command. Append timestamped assembly chronology and print the same entry."""
    entry = dict(time_ns=time.time_ns(), event=event, **data)
    with (ROOT/'chronology.jsonl').open('a') as stream:
        stream.write(json.dumps(entry)+'\n')
    print(json.dumps(entry), flush=True)


class Session:
    """One ordered client with a heartbeat independent of image downloads."""
    def __init__(self, http, role):
        """Command. Allocate session token, sequence and serialization lock."""
        self.http, self.role = http, role
        self.client, self.sequence = 'assembly-hold-'+uuid.uuid4().hex, 0
        self.lock = asyncio.Lock()

    async def command(self, action, **options):
        """Command. Submit ordered intent; return decoded API state or raise."""
        async with self.lock:
            self.sequence += 1
            response = await self.http.post('/api/presets', json=dict(
                action=action, role=self.role, client=self.client,
                sequence=self.sequence, **options))
            response.raise_for_status()
            return response.json()

    async def status(self):
        """Query. Return fresh owner status, raising on transport/API failure."""
        response = await self.http.get('/api/status')
        response.raise_for_status()
        return response.json()

    async def heartbeat(self):
        """Command. Renew intent every 0.1s; propagate any failure to session owner."""
        while True:
            await self.command('hold')
            await asyncio.sleep(HEARTBEAT_SECONDS)

    async def capture(self, folder, state):
        """Command. Save holding telemetry and four fresh JPEG responses for review."""
        folder.mkdir()
        (folder/'status-before.json').write_text(json.dumps(state, indent=2))
        for camera in CAMERAS:
            response = await self.http.get(f'/api/camera/{camera}/snapshot.jpg')
            response.raise_for_status()
            (folder/(camera+'.jpg')).write_bytes(response.content)
        after = await self.status()
        (folder/'status-after.json').write_text(json.dumps(after, indent=2))
        (ROOT/'hold-status.json').write_text(json.dumps(dict(folder=str(folder), state=after), indent=2))

    async def stages(self, initial, output, review_timeout_s):
        """Command. Move once, then await explicit reviewed file intent at each hold."""
        move, stage = initial, 0
        while True:
            move_deadline = time.monotonic()+move['duration_s']+MOVE_SETTLE_TIMEOUT_SECONDS
            while True:
                state = await self.status()
                preset = state['presets']['arms'][self.role]
                if preset['error'] or preset['mode'] not in ('queued', 'moving', 'holding'):
                    raise RuntimeError(f'Waypoint failed: {preset}')
                if preset['mode'] == 'holding':
                    break
                if time.monotonic() >= move_deadline:
                    raise TimeoutError('Waypoint did not reach holding before deadline')
                await asyncio.sleep(POLL_SECONDS)
            review_deadline = time.monotonic()+review_timeout_s
            folder = output/f'stage-{stage}'
            await self.capture(folder, state)
            log('holding', role=self.role, preset=preset, snapshot=str(folder))
            inbox = ROOT/'hold-next.json'
            while not inbox.exists():
                if time.monotonic() >= review_deadline:
                    raise TimeoutError(f'Review hold exceeded {review_timeout_s}s')
                await asyncio.sleep(POLL_SECONDS)
            if time.monotonic() >= review_deadline:
                raise TimeoutError(f'Review hold exceeded {review_timeout_s}s')
            consumed = folder/'next.json'
            inbox.rename(consumed)
            intent = json.loads(consumed.read_text())
            action = intent.pop('action')
            if action == 'stop' and not intent:
                return
            if action != 'next':
                raise ValueError('Handoff action must be next or stop')
            # The owner enforces seven finite targets, fresh bounds/speeds and same-client holding.
            move = dict(preset='waypoint', hold_at_end=True, **intent)
            if move['hold_at_end'] is not True or move['preset'] != 'waypoint':
                raise ValueError('Review session requires held waypoints')
            log('start', role=self.role, action='next', request=move)
            await self.command('next', **move)
            stage += 1


async def run():
    """Command. Run a reviewed session; Stop and verify idle on every exit path."""
    config = json.loads((ROOT/'hold-session.json').read_text())
    role = config.pop('role')
    base = config.pop('base', 'http://127.0.0.1')
    review_timeout_s = config.pop('review_timeout_s', 60)
    if role not in ('follower_left', 'follower_right') or not math.isfinite(review_timeout_s) or review_timeout_s <= 0:
        raise ValueError('Choose a follower and positive review timeout')
    if (ROOT/'hold-next.json').exists():
        raise ValueError('Remove stale hold-next.json before starting')
    move = dict(preset='waypoint', hold_at_end=True, **config)
    if move['hold_at_end'] is not True or move['preset'] != 'waypoint':
        raise ValueError('Review session requires held waypoints')
    output = ROOT/('hold-'+str(time.time_ns()))
    output.mkdir()
    async with httpx.AsyncClient(base_url=base, headers={'Origin':base}, timeout=HTTP_TIMEOUT_SECONDS) as http:
        session = Session(http, role)
        before = await session.status()
        recording = await http.get('/api/recording/status')
        recording.raise_for_status()
        record = recording.json()
        if not record['active'] or record.get('errors'):
            raise RuntimeError('Start a healthy recording before movement')
        if before['arms'][role]['error'] or not before['arms'][role]['ready']:
            raise RuntimeError('Selected follower is not ready')
        log('start', role=role, request=move, recording=record['session_id'], before=before['arms'][role])
        tasks = []
        try:
            await session.command('start', **move)
            tasks = [asyncio.create_task(session.heartbeat()),
                     asyncio.create_task(session.stages(move, output, review_timeout_s))]
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        finally:
            for task in tasks:
                task.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)  # Results below report every non-cancellation failure.
                for task in tasks:
                    if not task.cancelled() and task.exception() is not None:
                        log('session_error', role=role, error=repr(task.exception()))
            await session.command('stop')
            deadline = time.monotonic()+STOP_TIMEOUT_SECONDS
            while True:
                state = await session.status()
                preset = state['presets']['arms'][role]
                if preset['stop_confirmed'] and preset['role'] is None:
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError(f'Stop not confirmed: {preset}')
                await asyncio.sleep(POLL_SECONDS)
            log('end', role=role, preset=preset, after=state['arms'][role])
            (output/'end-status.json').write_text(json.dumps(state, indent=2))


if __name__ == '__main__':
    asyncio.run(run())
