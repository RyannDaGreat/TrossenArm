"""Arm presets driven only by existing SDK-owner threads."""
import math
import threading
import time

import trossen_arm as arm

DURATION_SECONDS = 8.0
HEARTBEAT_SECONDS = 0.5
READ_DEADLINE_SECONDS = 0.15
SETTLE_SECONDS = 1.0
POSITION_ERROR_RAD = 0.03
INITIAL_OFFSET_RAD = 0.002
STATIONARY_SPEED_RAD_S = 0.05
GRIPPER_ERROR_M = 0.002
GRIPPER_STATIONARY_M_S = 0.001
SMOOTH_SPEED_FACTOR = 2.0  # Conservative bound above quintic smoothstep's 1.875 peak.
ROLES = ("follower_left", "follower_right", "leader_left", "leader_right")


def tall_target(current, bounds):
    """
    Pure function. Derive the tall WXAI pose, keeping base yaw and normalizing both wrist axes.

    Args: current: six radians; bounds: six (minimum, maximum) radian pairs.
    Returns: Six finite angles within unchanged nominal controller bounds.
    Examples:
        >>> q = tall_target([0.2, 0, 0, 0, 0, 0.3], [(-3.14, 3.14)]*2 + [(-2.35, 2.356194496)] + [(-3.14, 3.14)]*3)
        >>> [round(v, 3) for v in q]
        [0.2, 1.305, 2.356, 0.519, 0.0, 0.0]
    """
    if len(current) != 6 or len(bounds) != 6 or not all(math.isfinite(v) for v in current):
        raise ValueError("Expected six finite angles and six joint bounds")
    if not all(math.isfinite(lo) and math.isfinite(hi) and lo < hi for lo, hi in bounds):
        raise ValueError("Invalid joint bounds")
    elbow = bounds[2][1]
    upper, forearm = 0.264, math.hypot(0.245, 0.06)  # Official WXAI DH link lengths, meters.
    angle = elbow + math.atan2(0.06, 0.245)
    shoulder = math.atan2(upper - forearm*math.cos(angle), forearm*math.sin(angle))
    target = [current[0], shoulder, elbow, shoulder+math.pi/2-elbow, 0.0, 0.0]
    if not all(lo <= value <= hi for value, (lo, hi) in zip(target, bounds)):
        raise ValueError("Tall pose does not fit the current factory limits")
    return target


# Previously visually aligned follower headings; leaders share encoder angles for copying.
UP_BASE_RADIANS = {"left": math.radians(91.2), "right": math.radians(-87.6)}


def up_target(role, current, bounds):
    """
    Pure function. Prepare a tall pose with the matching pair's standard base angle.

    Args: role: known arm role; current: six radians; bounds: six factory intervals.
    Returns: Six angles, including a common base target for each leader/follower pair.
    Examples:
        >>> bounds = [(-math.pi, math.pi)]*2 + [(0, 2.356194496)] + [(-math.pi, math.pi)]*3
        >>> a = up_target("leader_right", [0]*6, bounds)
        >>> b = up_target("follower_right", [-2, 0, 0, 0, 0, 0], bounds)
        >>> a == b, round(math.degrees(a[0]), 1)
        (True, -87.6)
    """
    if role not in ROLES:
        raise ValueError("Unknown arm role")
    target = tall_target(current, bounds)
    target[0] = UP_BASE_RADIANS[role.rsplit("_", 1)[1]]
    if not bounds[0][0] <= target[0] <= bounds[0][1]:
        raise ValueError("Up base heading does not fit the current factory limits")
    return target

# Operator-defined shutdown pose captured 2026-11-01; angles in radians, gripper in meters.
REST_POSITIONS = {
    "leader_right": [
        -1.2125200033187866,
        0.04940108209848404,
        0.010872052982449532,
        0.007057297509163618,
        -0.01926451548933983,
        -0.050164032727479935,
        0
    ],
    "leader_left": [
        1.1713206768035889,
        0.0020981156267225742,
        0.006294346414506435,
        0.027656977996230125,
        -0.12645913660526276,
        0.06771191209554672,
        0.00045562535524368286
    ],
    "follower_right": [
        -1.2129014730453491,
        0.04901960864663124,
        0.010490577667951584,
        0.007057297509163618,
        -0.01926451548933983,
        -0.05054550990462303,
        0
    ],
    "follower_left": [
        1.1709392070770264,
        0.0020981156267225742,
        0.006294346414506435,
        0.02727550081908703,
        -0.12645913660526276,
        0.06733043491840363,
        0.00045220181345939636
    ]
}


def rest_target(role, bounds):
    """
    Pure function. Validate the saved seven-axis Rest pose against current factory limits.

    Args: role: arm role; bounds: seven (minimum, maximum) intervals.
    Returns: Six radians and one gripper opening in meters.
    Examples:
        >>> q = rest_target("leader_right", [(-math.pi, math.pi)]*6 + [(0, 0.04)])
        >>> round(q[0], 6), q[6]
        (-1.21252, 0)
    """
    if role not in REST_POSITIONS:
        raise ValueError("Unknown arm role")
    target = REST_POSITIONS[role][:]
    if len(bounds) != 7 or not all(math.isfinite(lo) and math.isfinite(hi) and lo < hi and lo <= value <= hi
                                   for value, (lo, hi) in zip(target, bounds)):
        raise ValueError("Rest pose does not fit the current factory limits")
    return target


class Released(Exception):
    """Expected stop or loss of live browser intent."""


class Presets:
    """One shared intent lock; motor calls remain on each arm's existing owner."""

    def __init__(self, stop):
        """Command. Create disarmed intent and an exclusive lock without hardware access."""
        self.stop = stop
        self.lock = threading.RLock()
        self.pair = None
        self.pairs = {}
        self.available = set()
        self.client = None
        self.sequences = {}
        self.generation = 0
        self.deadline = 0.0
        self.started = None
        self.target = None
        self.state = dict(mode="ready", role=None, active=False, stop_confirmed=True,
                          error=None, remaining_s=0, heading="Align pair base angles; reset wrists and open gripper")

    def snapshot(self):
        """Query. Return visible state and connected arm roles."""
        with self.lock:
            return {**self.state, "available": sorted(self.available)}

    def busy(self, side=None):
        """Query. Report ownership, including an unresolved stop."""
        with self.lock:
            return self.state["role"] is not None and (side is None or self.state["role"].endswith("_"+side))

    def request(self, action, client, sequence, role=None, preset="up", target=None, duration_s=None, allow_gripper_contact=False, hold_at_end=False):
        """
        Command. Queue exclusive browser intent, never hardware calls.

        Args: action: start/next/hold/stop; client: token; sequence: increasing number; role: arm; preset: up/rest/waypoint;
            target: seven positions (six radians, gripper meters); duration_s: waypoint seconds;
            allow_gripper_contact: accept stationary closing shortfall, without claiming verified contact; hold_at_end: retain position mode until next/stop/expiry.
        Returns: None; start reserves motion until confirmed idle, including during cancellation.
        """
        with self.lock:
            if sequence <= self.sequences.get(client, -1):
                raise ValueError("Stale control request rejected")
            if self.client not in (None, client):
                raise ValueError("Another browser owns the preset")
            if action in ("start", "next"):
                if preset not in ("up", "rest", "waypoint"):
                    raise ValueError("Unknown preset")
                if preset == "waypoint":
                    if role not in ("follower_left", "follower_right"):
                        raise ValueError("Waypoints are follower-only")
                    if target is None or len(target) != 7 or not all(type(v) in (int, float) and math.isfinite(v) for v in target):
                        raise ValueError("Waypoint requires seven finite positions")
                    if type(duration_s) not in (int, float) or not math.isfinite(duration_s) or duration_s <= 0:
                        raise ValueError("Waypoint requires a finite positive duration")
                    if type(hold_at_end) is not bool:
                        raise ValueError("Waypoint hold permission must be boolean")
                    if type(allow_gripper_contact) is not bool:
                        raise ValueError("Gripper contact permission must be boolean")
                elif target is not None or duration_s is not None or allow_gripper_contact or hold_at_end:
                    raise ValueError("Waypoint options require the waypoint preset")
                if role not in ROLES:
                    raise ValueError("Unknown arm role")
                pair = self.pairs.get(role.rsplit("_", 1)[-1], self.pair).snapshot()
                continuing = action == "next"
                if continuing and (preset != "waypoint" or self.state["mode"] != "holding"
                                   or self.client != client or self.state["role"] != role
                                   or time.monotonic() >= self.deadline):
                    raise ValueError("Next requires this client’s live held waypoint")
                if (self.busy() and not continuing) or pair["enabled"] or pair["stop_pending"] or pair["active"] is not False:
                    raise ValueError("Stop the current control mode before starting a preset")
                if role not in self.available or (pair["mode"] != "ready"):
                    raise ValueError("Arm is not ready")
                self.client = client
                self.generation += 1
                self.started = None
                self.continuing = continuing
                self.hold_at_end = hold_at_end
                self.requested_target = list(target) if target is not None else None
                self.duration = duration_s if preset == "waypoint" else DURATION_SECONDS
                self.allow_gripper_contact = allow_gripper_contact
                self.state.update(mode="queued", role=role, active=continuing, stop_confirmed=False,
                                  error=None, remaining_s=self.duration, preset=preset,
                                  result=None, actual_positions=None, gripper_stopped_short=False,
                                  target_positions=self.requested_target, duration_s=self.duration, hold_at_end=hold_at_end)
                self.deadline = time.monotonic()+HEARTBEAT_SECONDS
            elif action == "hold":
                if not self.busy() or self.state["mode"] not in ("queued", "moving", "holding"):
                    raise ValueError("No running preset")
                self.deadline = time.monotonic()+HEARTBEAT_SECONDS
            elif action == "stop":
                if self.busy():
                    self.deadline = 0
                    self.generation += 1
                    if self.state["mode"] != "stop_unconfirmed":
                        self.state.update(mode="stopping", active=None)
            else:
                raise ValueError("Unknown preset action")
            self.sequences[client] = sequence

    def connected(self, role):
        """Command. Mark a configured arm available. Args: role: owner role. Returns: None."""
        if role in ROLES:
            with self.lock:
                self.available.add(role)

    def unavailable(self, role, error):
        """Command. Retire a failed owner; never claim its stop succeeded. Args: role, error: failure. Returns: None."""
        with self.lock:
            self.available.discard(role)
            if self.state["role"] == role:
                detail = self.state["error"] if self.state["mode"] == "stop_unconfirmed" else None
                self.state.update(mode="stop_unconfirmed", active=None, stop_confirmed=False, error=detail or str(error))

    def require_intent(self, generation, tick_started):
        """Query. Reject cancellation or late reads before each write. Args: generation, tick_started: tokens. Returns: None or raises."""
        with self.lock:
            if self.stop.is_set() or generation != self.generation or time.monotonic() >= self.deadline:
                raise Released("Stopped or browser heartbeat expired")
        if time.monotonic()-tick_started > READ_DEADLINE_SECONDS:
            raise ValueError("Preset reads exceeded the control deadline")

    def halt(self, role, sdk, error=None):
        """Command. Stop through the owning thread and confirm idle. Args: role, sdk: owner; error: reason. Returns: None."""
        with self.lock:
            if self.state["role"] != role:
                return
            self.state.update(mode="stopping", active=None, stop_confirmed=False)
        sdk("set_all_modes", arm.Mode.idle)
        if list(sdk("get_modes")) != [arm.Mode.idle]*7:
            raise RuntimeError("Preset idle readback not confirmed")
        self.confirm_halted(role, error)

    def confirm_halted(self, role, error=None):
        """Command. Release ownership after the owner verified idle. Args: role, error: stop result. Returns: None."""
        with self.lock:
            if self.state["role"] != role:
                return
            self.state.update(mode="ready", role=None, active=False, stop_confirmed=True,
                              error=error, remaining_s=0)
            self.client, self.started = None, None

    def tick(self, role, sdk):
        """
        Command. Advance one preset using only its existing SDK owner; never create a driver.

        Args: role: owner role; sdk: callable(method, *args), which retires failed drivers.
        Returns: None; queues one bounded interpolation and monitors its completion.
        """
        with self.lock:
            if self.state["role"] != role or self.state["mode"] == "stop_unconfirmed":
                return
            generation = self.generation
        now = time.monotonic()
        try:
            self.require_intent(generation, now)
            if sdk("get_error_information") != "No error":
                raise ValueError("Controller reports an error; no automatic reset")
            positions = list(sdk("get_all_positions"))
            velocity = list(sdk("get_all_velocities"))
            if len(positions) != 7 or len(velocity) != 7 or not all(math.isfinite(v) for v in positions+velocity):
                raise ValueError("Invalid preset feedback")
            modes = list(sdk("get_modes"))
            with self.lock:
                self.require_intent(generation, now)
                started, mode = self.started, self.state["mode"]
            if started is None:
                expected_mode = arm.Mode.position if self.continuing else arm.Mode.idle
                if modes != [expected_mode]*7 or max(map(abs, velocity)) > STATIONARY_SPEED_RAD_S:
                    raise ValueError("Preset needs expected modes and a stationary arm")
                if self.continuing and not all(abs(a-b) <= tolerance for a, b, tolerance in
                                               zip(positions, self.target, [POSITION_ERROR_RAD]*6+[GRIPPER_ERROR_M])):
                    raise ValueError("Held waypoint moved outside endpoint tolerance")
                limits = sdk("get_joint_limits")
                bounds = [(limit.position_min, limit.position_max) for limit in limits]
                self.feedback_bounds = [(limit.position_min-limit.position_tolerance,
                                         limit.position_max+limit.position_tolerance) for limit in limits]
                reference = [max(lo, min(q, hi)) for q, (lo, hi) in zip(positions, bounds)]
                if len(reference) != 7 or max(abs(a-b) for a, b in zip(reference, positions)) > INITIAL_OFFSET_RAD:
                    raise ValueError("Arm outside nominal bounds; supervised alignment required")
                self.target = (self.requested_target if self.state["preset"] == "waypoint" else
                               rest_target(role, bounds) if self.state["preset"] == "rest"
                               else up_target(role, reference[:6], bounds[:6]) + [bounds[6][1]])
                if not all(math.isfinite(lo) and math.isfinite(hi) and lo < hi and lo <= q <= hi
                           for q, (lo, hi) in zip(self.target, bounds)):
                    raise ValueError("Waypoint target exceeds nominal factory bounds")
                if self.state["preset"] == "waypoint":
                    speeds = [limit.velocity_max for limit in limits]
                    if not all(math.isfinite(speed) and speed > 0 for speed in speeds):
                        raise ValueError("Invalid factory velocity limits")
                    minimum = max(SMOOTH_SPEED_FACTOR*abs(q-start)/speed for q, start, speed in zip(self.target, reference, speeds))
                    if self.duration < minimum:
                        raise ValueError(f"Waypoint duration must be at least {minimum:.6f} seconds")
                    if self.allow_gripper_contact and self.target[6] >= reference[6]:
                        raise ValueError("Gripper contact requires a bounded closing target")
                self.initial_gripper = reference[6]
                with self.lock:
                    self.state["target_positions"] = self.target[:]
                self.velocity_bounds = [limit.velocity_max + limit.velocity_tolerance for limit in limits]
                self.require_intent(generation, now)
                if not self.continuing:
                    sdk("set_all_modes", arm.Mode.position)
                    self.require_intent(generation, now)
                    sdk("set_all_positions", reference, 0.0, False)
                self.require_intent(generation, now)
                sdk("set_all_positions", self.target, self.duration, False)
                self.started = time.monotonic()
                with self.lock:
                    # A stop received during the SDK write remains latched by deadline/generation.
                    if self.generation == generation:
                        self.state.update(mode="moving", active=True)
            else:
                if modes != [arm.Mode.position]*7:
                    raise ValueError("Unexpected preset joint modes")
                if not all(lo <= q <= hi for q, (lo, hi) in zip(positions, self.feedback_bounds)):
                    raise ValueError("Preset feedback exceeded factory tolerance")
                if any(abs(value) > bound for value, bound in zip(velocity, self.velocity_bounds)):
                    raise ValueError("Preset velocity exceeded controller configured tolerance")
                if mode == "holding":
                    if not all(abs(a-b) <= tolerance for a, b, tolerance in
                               zip(positions, self.target, [POSITION_ERROR_RAD]*6+[GRIPPER_ERROR_M])):
                        raise ValueError("Held waypoint moved outside endpoint tolerance")
                    with self.lock:
                        self.state["actual_positions"] = positions
                    return
                elapsed = time.monotonic()-started
                with self.lock:
                    self.state["remaining_s"] = max(0, self.duration-elapsed)
                if elapsed >= self.duration:
                    reached = all(abs(a-b) <= tolerance for a, b, tolerance in zip(positions, self.target, [POSITION_ERROR_RAD]*6+[GRIPPER_ERROR_M]))
                    stopped_short = (self.allow_gripper_contact and elapsed >= self.duration+SETTLE_SECONDS
                                     and all(abs(a-b) <= POSITION_ERROR_RAD for a, b in zip(positions[:6], self.target[:6]))
                                     and self.target[6]+GRIPPER_ERROR_M < positions[6] < self.initial_gripper
                                     and abs(velocity[6]) <= GRIPPER_STATIONARY_M_S)
                    if reached or elapsed >= self.duration+SETTLE_SECONDS:
                        with self.lock:
                            self.state.update(result="reached" if reached else "gripper_stopped_short" if stopped_short else "target_not_reached",
                                              actual_positions=positions, gripper_stopped_short=bool(stopped_short))
                        if self.hold_at_end and (reached or stopped_short):
                            if stopped_short:
                                self.target = self.target[:6]+[positions[6]]
                                self.require_intent(generation, now)
                                sdk("set_all_positions", self.target, 0.0, False)
                            self.require_intent(generation, now)
                            with self.lock:
                                if self.generation == generation:
                                    self.state.update(mode="holding", active=True, remaining_s=0,
                                                      target_positions=self.target[:])
                        else:
                            self.halt(role, sdk, None if reached or stopped_short else "Preset did not reach its target")
        except Released as reason:
            with self.lock:
                # A newly queued next target supersedes the old held read, not its owner.
                if (generation != self.generation and self.state["mode"] == "queued"
                        and self.continuing and not self.stop.is_set()
                        and time.monotonic() < self.deadline):
                    return
            self.halt(role, sdk, str(reason))
        except ValueError as error:
            self.halt(role, sdk, str(error))


class PresetGroup:
    """Four independent preset sessions sharing the pair reservation lock."""

    def __init__(self, stop):
        """Command. Allocate intent only; existing threads retain SDK ownership."""
        self.stop, self.lock = stop, threading.RLock()
        self.pair, self.pairs = None, {}
        self.sessions = {role: Presets(stop) for role in ROLES}
        for session in self.sessions.values():
            session.lock = self.lock

    def snapshot(self):
        """Query. Return per-arm progress, stop confirmation, and availability."""
        with self.lock:
            states = {role: session.snapshot() for role, session in self.sessions.items()}
            return {"arms": states, "available": [role for role, state in states.items() if role in state["available"]]}

    def busy(self, side=None):
        """Query. Reserve only the selected pair, or report any reservation."""
        with self.lock:
            return any(session.busy(side) for session in self.sessions.values())

    def request(self, action, client, sequence, role=None, preset="up", target=None, duration_s=None, allow_gripper_contact=False, hold_at_end=False):
        """Command. Route ordered intent to an explicit arm; reject ambiguous old clients."""
        with self.lock:
            if role is None:
                owned = [name for name, session in self.sessions.items() if session.client == client and session.busy()]
                if len(owned) != 1:
                    raise ValueError("Choose which arm to control")
                role = owned[0]
            if role not in self.sessions:
                raise ValueError("Unknown arm role")
            session = self.sessions[role]
            session.pair, session.pairs = self.pair, self.pairs
            session.request(action, client, sequence, role, preset, target, duration_s, allow_gripper_contact, hold_at_end)

    def connected(self, role):
        """Command. Mark one arm connected without changing its neighbors."""
        self.sessions[role].connected(role)

    def unavailable(self, role, error):
        """Command. Retain uncertainty for the failed arm only."""
        self.sessions[role].unavailable(role, error)

    def confirm_halted(self, role, error=None):
        """Command. Release an arm only after its owner verifies idle."""
        self.sessions[role].confirm_halted(role, error)

    def halt(self, role, sdk, error=None):
        """Command. Stop through the existing owner of this arm."""
        self.sessions[role].halt(role, sdk, error)

    def tick(self, role, sdk):
        """Command. Advance only this arm's independent eight-second move."""
        self.sessions[role].tick(role, sdk)
