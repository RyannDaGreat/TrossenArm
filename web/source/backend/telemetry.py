"""Immutable owner snapshots; bounded background telemetry processing, never SDK access."""
from collections import deque
from dataclasses import dataclass
import logging
import threading
import time

from geometry import forward
from raw_telemetry import JOINT_FIELDS, CARTESIAN_FIELDS, UNITS
from recording import Recorder

LOGGER = logging.getLogger('observatory.telemetry')
DISPLAY_INTERVAL_S = 1 / 20
PROCESSING_DEADLINE_S = 0.5
QUEUE_CAPACITY = 2000  # Five seconds of four-arm, 100 Hz capture; overflow is explicit.
FK_TOLERANCE_M = 0.005
CONTROL_FIELDS = ('target_hz', 'loop_hz', 'loop_overruns', 'loop_seq', 'loop_timestamp_ns', 'loop_interval_s', 'loop_read_s',
                  'loop_write_s', 'follower_target')


@dataclass(frozen=True)
class Snapshot:
    """Copied scalars/tuples only; no SDK object crosses the owner boundary."""
    role: str
    source_id: int
    ip: str
    sequence: int
    at_ns: int
    epoch_ns: int
    read_ns: int
    joint: tuple
    cartesian: tuple
    modes: tuple
    limits: tuple
    versions: tuple
    control: tuple


def capture_snapshot(role, driver, cache, control):
    """
    Command. Copy SDK output on the existing sole owner and update its per-role cache.

    Args: role: label; driver: owned SDK; cache: mutable metadata; control: copied pair state.
    Returns: Snapshot with joint arrays (7,) and Cartesian arrays (6,), e.g. XYZ and axis-angle.
    """
    before = time.monotonic_ns()
    entry = cache.get(role)
    if entry is None or entry['driver'] is not driver:
        entry = cache[role] = {'driver': driver, 'sequence': 0,
            'limits': tuple((x.position_min, x.position_max) for x in driver.get_joint_limits()[:6]),
            'versions': (driver.get_driver_version(), driver.get_controller_version())}
    error = driver.get_error_information()
    if error != 'No error':
        raise RuntimeError(error)
    output = driver.get_robot_output()
    joint = tuple(tuple(getattr(output.joint.all, field)) for field in JOINT_FIELDS)
    cartesian = tuple(tuple(getattr(output.cartesian, field)) for field in CARTESIAN_FIELDS)
    modes = tuple(str(mode).split('.')[-1] for mode in driver.get_modes())
    entry['sequence'] += 1
    at = time.monotonic_ns()
    values = tuple((key, tuple(value) if isinstance(value, list) else value)
                   for key in CONTROL_FIELDS if (value := control.get(key)) is not None)
    ips = {'leader_right': '192.168.1.2', 'leader_left': '192.168.1.3',
           'follower_right': '192.168.1.4', 'follower_left': '192.168.1.5'}
    return Snapshot(role, id(driver), ips[role], entry['sequence'], at, time.time_ns(), at-before,
                    joint, cartesian, modes, entry['limits'], entry['versions'], values)


class SnapshotRecorder(Recorder):
    """Recorder with a capture barrier, so stop drains all accepted robot samples."""

    def __init__(self, root):
        """Command. Initialize disk writer and optional capture worker. Args: root: output Path. Returns: None."""
        super().__init__(root)
        self.telemetry = None

    def start(self, snapshot):
        """Command. Start recording then enable capture admission. Args: snapshot: devices. Returns: status dict."""
        result = super().start(snapshot)
        if self.telemetry:
            with self.telemetry.condition:
                self.telemetry.recording = self.session
        return result

    def stop(self):
        """Command. Close robot admission, drain captured samples, then finalize disk output. Returns: status dict."""
        if self.telemetry:
            with self.telemetry.condition:
                self.telemetry.recording = None
                while self.telemetry.recorded_pending or self.telemetry.recording_busy:
                    self.telemetry.condition.wait(timeout=PROCESSING_DEADLINE_S)
                    if not self.telemetry.running:
                        raise RuntimeError('Telemetry worker stopped before recording drained')
        return super().stop()


class TelemetryWorker:
    """One bounded FIFO worker; raw records at capture rate, FK/display at 20 Hz per arm."""

    def __init__(self, recorder, arms):
        """Command. Initialize queue and status, without starting threads. Args: recorder, arms: shared output owners. Returns: None."""
        self.recorder, self.arms = recorder, arms
        recorder.telemetry = self
        self.condition = threading.Condition()
        self.pending = deque()
        self.faults = {}
        self.display_at = {}
        self.recording = None
        self.recorded_pending = 0
        self.recording_busy = False
        self.running = False
        self.closed = False
        self.last_progress = time.monotonic()
        self.dropped = 0

    def check(self, role, source_id=None):
        """Query. Raise processing faults on the motor owner. Args: role: arm label; source_id: current connection identity or None. Returns: None on health."""
        with self.condition:
            fault = self.faults.get(role)
            if fault and (source_id is None or fault[0] == source_id):
                raise RuntimeError(fault[1])
            if self.pending and time.monotonic()-self.pending[0][0].at_ns / 1e9 > PROCESSING_DEADLINE_S:
                raise RuntimeError('Telemetry processing missed 0.5 second deadline')

    def drop(self, session):
        """Command. Count rejected snapshots, including recording loss. Args: session: captured recording or None. Returns: None."""
        self.dropped += 1
        if session is not None:
            with self.recorder.ingest_lock:
                session['dropped_records'] += 1
        if self.dropped == 1:
            LOGGER.error('Telemetry queue overflow/failure: samples lost; counters include recording loss')

    def submit(self, sample):
        """Command. Enqueue one immutable capture without computation or disk I/O. Args: sample: Snapshot. Returns: None."""
        with self.condition:
            if self.closed:
                raise RuntimeError('Telemetry worker is closed')
            if len(self.pending) == QUEUE_CAPACITY:
                self.drop(self.recording)
                return
            self.pending.append((sample, self.recording))
            self.recorded_pending += self.recording is not None
            self.condition.notify()

    def process(self, sample, session):
        """
        Command. Build raw payload, periodically check FK and update dashboard, enqueue recording.

        Args: sample: immutable Snapshot; session: recording admitted at capture time or None.
        Returns: None; FK origins (9,3) XYZ, tool transform (4,4), joint arrays (7,).
        """
        positions = sample.joint[JOINT_FIELDS.index('positions')]
        state = {'ip': sample.ip, 'ready': True, 'error': None, 'at': sample.at_ns / 1e9,
                 'joints': list(positions[:6]), 'gripper': positions[-1], 'modes': list(sample.modes),
                 'limits': [{'min': lo, 'max': hi} for lo, hi in sample.limits],
                 'capture_sequence': sample.sequence, 'captured_monotonic_ns': sample.at_ns,
                 'sdk_read_duration_ns': sample.read_ns, 'control_timing': dict(sample.control)}
        if state['at']-self.display_at.get(sample.role, 0) >= DISPLAY_INTERVAL_S:
            points, tool = forward(positions[:6])
            controller = sample.cartesian[CARTESIAN_FIELDS.index('positions')]
            difference = max(abs(a-b) for a, b in zip(tool[:3, 3], controller[:3]))
            if difference > FK_TOLERANCE_M:
                raise RuntimeError(f'FK/controller mismatch {difference:.4f} meters')
            self.arms[sample.role] = {**state, 'points': points.tolist(), 'tool': tool.tolist(),
                                      'fk_error_m': difference, 'telemetry_dropped_samples': self.dropped}
            self.display_at[sample.role] = state['at']
        if session is not None:
            if not session['active']:
                self.drop(session)
                return
            raw = {'joint': {key: list(value) for key, value in zip(JOINT_FIELDS, sample.joint)},
                   'cartesian': {key: list(value) for key, value in zip(CARTESIAN_FIELDS, sample.cartesian)},
                   'driver_version': sample.versions[0], 'controller_version': sample.versions[1]}
            self.recorder.submit('robot', sample.role, {**state, 'raw': raw, 'units': UNITS},
                                 {'server_time_ns': sample.epoch_ns, 'server_monotonic_ns': sample.at_ns})

    def run(self):
        """Command. Drain copied samples, report failures, and notify recording barriers. Returns: None at close."""
        with self.condition:
            self.running = True
        try:
            while True:
                with self.condition:
                    while not self.pending and not self.closed:
                        self.condition.wait()
                    if not self.pending:
                        return
                    sample, session = self.pending.popleft()
                    self.recording_busy = session is not None
                    self.recorded_pending -= session is not None
                try:
                    self.process(sample, session)
                except Exception as error:
                    LOGGER.exception('Telemetry processing failed for %s', sample.role)
                    with self.condition:
                        self.faults[sample.role] = (sample.source_id, str(error))
                        self.drop(session)
                        self.arms[sample.role] = {'ip': sample.ip, 'ready': False, 'error': str(error)}
                finally:
                    with self.condition:
                        self.last_progress = time.monotonic()
                        self.recording_busy = False
                        self.condition.notify_all()
        finally:
            with self.condition:
                self.running = False
                self.condition.notify_all()

    def close(self):
        """Command. Close admission and wake the worker to drain then exit. Returns: None."""
        with self.condition:
            self.closed = True
            self.condition.notify_all()
