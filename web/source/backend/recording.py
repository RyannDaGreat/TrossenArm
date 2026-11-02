"""Raw session storage. Recording never owns hardware or issues robot commands."""
from datetime import datetime
import json
import logging
from pathlib import Path
import queue
import re
import subprocess
import threading
import time
from uuid import uuid4
from zoneinfo import ZoneInfo

import cv2
import imageio_ffmpeg
from fastapi import APIRouter, HTTPException, Request

LOGGER = logging.getLogger(__name__)
QUEUE_CAPACITY = 240  # Bound memory: about 1.2 seconds at 120 camera + 80 telemetry samples/s.
CAMERA_FPS = 30
MAX_UPLOAD_BYTES = 32 * 1024 * 1024


def identifier(value):
    """
    Pure function. Validate one filesystem-safe identity.

    Args: value (str): Session or browser identity.
    Returns: str, unchanged; invalid values raise ValueError.
    Examples:
        >>> identifier('browser-123')
        'browser-123'
    """
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', value):
        raise ValueError('Invalid recording identity')
    return value


def clocks():
    """Query. Return server epoch and monotonic nanoseconds for clock alignment."""
    return {'server_time_ns': time.time_ns(), 'server_monotonic_ns': time.monotonic_ns()}


class Recorder:
    """Bounded background disk writer with explicit loss and error reporting."""

    def __init__(self, root):
        """Command. Initialize recording state. Args: root (Path): session directory. Returns: None."""
        self.root = Path(root)
        self.lock = threading.RLock()
        self.ingest_lock = threading.Lock()
        self.session = None
        self.jobs = None
        self.worker = None

    def status(self):
        """Query. Return current session state plus a fresh synchronization clock."""
        with self.lock:
            return {**(self.session or {'active': False, 'stopping': False, 'session_id': None}), **clocks()}

    def save_manifest(self):
        """Command. Persist current session status atomically; caller holds the lock."""
        path = self.root / self.session['session_id'] / 'session.json'
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.session, indent=2))
        temporary.replace(path)

    def start(self, snapshot):
        """Command. Start background storage. Args: snapshot (dict): initial device state. Returns: status dict."""
        with self.lock:
            if self.worker and self.worker.is_alive():
                raise ValueError('Recording writer is still saving')
            if self.session and any(client.get('finalizing') for client in self.session['clients'].values()):
                raise ValueError('Browser media is still finalizing')
            if self.session and (self.session['active'] or self.session['stopping']):
                raise ValueError('A session is already recording or saving')
            if self.session:
                pending = [key for key, client in self.session['clients'].items() if not client['complete']]
                if pending:
                    self.session['errors'].append(f'Browser uploads incomplete when next session started: {pending}')
                    self.save_manifest()
            session_id = datetime.now(ZoneInfo('America/New_York')).strftime('%Y-%m-%d_%H-%M-%S_%z') + '_' + uuid4().hex[:8]
            path = self.root / session_id
            path.mkdir(parents=True)
            self.session = {'session_id': session_id, 'active': False, 'stopping': False,
                'folder': str(path), 'timezone': 'America/New_York', 'started': clocks(),
                'errors': [], 'dropped_records': 0, 'written_records': 0, 'clients': {}, 'camera_frames': {},
                'initial_state': snapshot, 'camera_codec': 'mp4v (lossy)', 'camera_timing': 'Host read completion; constant-rate MP4 with per-frame timestamp sidecar',
                'telemetry_timing': 'Existing owner publication rate, not controller internal sample rate'}
            self.jobs = queue.Queue(QUEUE_CAPACITY)
            self.save_manifest()
            self.worker = threading.Thread(target=self.write, args=(path,), daemon=True)
            self.worker.start()
            with self.ingest_lock:
                self.session['active'] = True
            self.save_manifest()
            return self.status()

    def submit(self, kind, source, payload, timestamp=None):
        """
        Command. Enqueue without disk I/O; short queue/state lock, with explicit overflow counts.

        Args: kind/source (str): record type/identity; payload: JSON or (H,W,3) uint8 BGR image,
            e.g. (480,640,3); timestamp (dict): host read clocks, optional.
        Returns: None; images retain their capture allocation until written.
        """
        # This lock only serializes queue/state updates; disk I/O uses self.lock.
        overflow = False
        with self.ingest_lock:
            if not self.session or not self.session['active']:
                return
            try:
                self.jobs.put_nowait((kind, source, timestamp or clocks(), payload))
            except queue.Full:
                self.session['dropped_records'] += 1
                overflow = self.session['dropped_records'] == 1
        if overflow:
            LOGGER.error('Recording queue overflow: samples are being lost')

    def write(self, path):
        """Command. Drain queued samples into JSONL/MP4; report disk/codec failures in status. Args: path: session folder. Returns: None."""
        writers, counts = {}, {}
        try:
            with (path / 'records.jsonl').open('w') as records:
                while True:
                    item = self.jobs.get()
                    if item is None:
                        break
                    kind, source, timestamp, payload = item
                    row = {'kind': kind, 'source': source, **timestamp}
                    if kind == 'camera':
                        if source not in writers:
                            height, width = payload.shape[:2]
                            writer = cv2.VideoWriter(str(path / f'camera_{source}.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), CAMERA_FPS, (width, height))
                            if not writer.isOpened():
                                raise RuntimeError(f'Cannot open MP4 encoder for {source}')
                            writers[source], counts[source] = writer, 0
                        writers[source].write(payload)
                        row['video_frame_index'] = counts[source]
                        counts[source] += 1
                    else:
                        row['data'] = payload
                    records.write(json.dumps(row, allow_nan=False) + '\n')
                    with self.lock:
                        self.session['written_records'] += 1
                        self.session['camera_frames'] = dict(counts)
        except Exception as error:
            LOGGER.exception('Recording writer failed')
            with self.lock:
                self.session['errors'].append(str(error))
                self.session['active'] = False
        finally:
            for writer in writers.values():
                writer.release()
            with self.lock:
                self.session['camera_frames'] = counts
                self.session['stopping'] = False
                self.save_manifest()

    def stop(self):
        """Command. Stop acceptance, drain queued camera/robot data, and finalize MP4. Returns: status dict."""
        with self.lock, self.ingest_lock:
            if not self.session:
                raise ValueError('No recording session')
            if not self.session['active']:
                return self.status()
            self.session['active'] = False
            self.session['stopping'] = True
            self.session['stopped'] = clocks()
        while self.worker.is_alive():
            try:
                self.jobs.put(None, timeout=0.1)
                break
            except queue.Full:
                continue  # Expected while the bounded writer drains.
        self.worker.join()
        return self.status()

    def client(self, session_id, client_id):
        """Command. Validate session and register client. Args: session_id/client_id: identities. Returns: (Path, dict)."""
        identifier(session_id)
        identifier(client_id)
        if not self.session or session_id != self.session['session_id']:
            raise ValueError('Session is no longer accepting browser uploads')
        state = self.session['clients'].setdefault(client_id, {'complete': False, 'chunks': 0, 'bytes': 0})
        path = self.root / session_id / 'clients' / client_id
        path.mkdir(parents=True, exist_ok=True)
        return path, state

    def events(self, session_id, client_id, events):
        """Command. Append raw browser metadata/poses. Args: identities and events: arbitrary JSON. Returns: accepted flag."""
        with self.lock:
            path, state = self.client(session_id, client_id)
            with (path / 'events.jsonl').open('a') as file:
                file.write(json.dumps({**clocks(), 'data': events}, allow_nan=False) + '\n')
            self.save_manifest()
            return {'accepted': True}

    def media(self, session_id, client_id, mime, sequence, body):
        """Command. Append ordered browser container chunks. Args: identities, MIME, sequence, body(bytes). Returns: client status."""
        with self.lock:
            path, state = self.client(session_id, client_id)
            if state['complete'] or state.get('finalizing') or sequence != state['chunks']:
                raise ValueError('Media finalized or out-of-order chunk')
            if state.get('mime', mime) != mime:
                raise ValueError('Media MIME changed during recording')
            state['mime'] = mime
            with (path / 'original.media').open('ab') as file:
                file.write(body)
            with (path / 'chunks.jsonl').open('a') as file:
                file.write(json.dumps({**clocks(), 'sequence': sequence, 'offset': state['bytes'], 'bytes': len(body), 'mime': mime}) + '\n')
            state['chunks'] += 1
            state['bytes'] += len(body)
            self.save_manifest()
            return dict(state)

    def finish(self, session_id, client_id):
        """Command. Convert received browser media to MP4, preserving original bytes. Args: identities. Returns: client status."""
        with self.lock:
            path, state = self.client(session_id, client_id)
            if state['complete']:
                return dict(state)
            if state.get('finalizing'):
                raise ValueError('Browser media is still finalizing')
            state['finalizing'] = True
            has_media = bool(state['bytes'])
        if has_media:
            command = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-i', str(path / 'original.media'),
                '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
                '-movflags', '+faststart', str(path / 'browser.mp4')]
            try:
                subprocess.run(command, check=True)
            except subprocess.CalledProcessError as error:
                with self.lock:
                    state['error'] = str(error)
                    state['finalizing'] = False
                    self.session['errors'].append(f'{client_id}: {error}')
                    self.save_manifest()
                raise
        with self.lock:
            state['complete'] = True
            state['finalizing'] = False
            self.save_manifest()
            return dict(state)


def recording_routes(recorder, snapshot):
    """Command. Build HTTP routes without hardware access. Args: recorder: Recorder; snapshot: state query. Returns: APIRouter."""
    router = APIRouter(prefix='/api/recording')

    async def same_origin(request):
        """Query. Reject cross-origin writes. Args: request: HTTP context. Returns: None or raises HTTP403."""
        if request.headers.get('origin') != str(request.base_url).rstrip('/'):
            raise HTTPException(403, 'Recording requires same-origin dashboard')

    @router.get('/status')
    async def status():
        """Query. Return recorder status dictionary."""
        return recorder.status()

    @router.get('/clock')
    async def clock():
        """Query. Return host epoch and monotonic nanoseconds."""
        return clocks()

    @router.post('/start')
    async def start(request: Request):
        """Command. Start session. Args: request: HTTP context. Returns: session status."""
        await same_origin(request)
        try:
            return recorder.start(snapshot())
        except ValueError as error:
            raise HTTPException(409, str(error)) from error

    @router.post('/stop')
    async def stop(request: Request):
        """Command. Stop session. Args: request: HTTP context. Returns: session status."""
        import asyncio
        await same_origin(request)
        try:
            return await asyncio.to_thread(recorder.stop)
        except ValueError as error:
            raise HTTPException(409, str(error)) from error

    @router.post('/{session_id}/clients/{client_id}/{action}')
    async def upload(session_id: str, client_id: str, action: str, request: Request):
        """Command. Store browser events/media or finalize. Args: identities, action, request. Returns: upload status."""
        import asyncio
        await same_origin(request)
        try:
            if action == 'events':
                return await asyncio.to_thread(recorder.events, session_id, client_id, await request.json())
            if action == 'finish':
                return await asyncio.to_thread(recorder.finish, session_id, client_id)
            if action != 'media':
                raise HTTPException(404, 'Unknown recording action')
            body = await request.body()
            if len(body) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, 'Media chunk exceeds 32 MiB')
            result = await asyncio.to_thread(recorder.media, session_id, client_id,
                request.query_params.get('mime', 'video/webm'), int(request.query_params.get('sequence', '0')), body)
            if request.query_params.get('final') == 'true':
                result = await asyncio.to_thread(recorder.finish, session_id, client_id)
            return result
        except ValueError as error:
            raise HTTPException(409, str(error)) from error

    return router
