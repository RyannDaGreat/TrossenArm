"""Command. Raise the arms with the guarded Up preset, one at a time, through the running dashboard."""
import json
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1"
CLIENT = f"claude-up-{time.time_ns()}"
ROLES = ("leader_left", "follower_left", "follower_right", "leader_right")
MOVE_TIMEOUT_SECONDS = 12
HEARTBEAT_SECONDS = 0.1
MAX_FEEDBACK_AGE_SECONDS = 0.3
sequence = 0


def status():
    """Query. Fetch live dashboard state."""
    with urllib.request.urlopen(BASE + "/api/status", timeout=2) as response:
        return json.load(response)


def post(action, role):
    """Command. Send one ordered preset action; HTTP errors propagate."""
    global sequence
    sequence += 1
    body = json.dumps(dict(action=action, client=CLIENT, sequence=sequence, role=role)).encode()
    headers = {"Origin": BASE, "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request(BASE + "/api/presets", body, headers), timeout=2) as response:
        return json.load(response)


def raise_arm(role):
    """Command. Run one Up move, holding the heartbeat; raise on any reported problem."""
    state = status()
    arm = state["arms"][role]
    assert arm["ready"] and not arm["error"] and arm["modes"] == ["idle"] * 7, arm
    assert state["now"] - arm["at"] < MAX_FEEDBACK_AGE_SECONDS, "Stale feedback"
    print("START", role, flush=True)
    post("start", role)
    deadline = time.monotonic() + MOVE_TIMEOUT_SECONDS
    try:
        while time.monotonic() < deadline:
            time.sleep(HEARTBEAT_SECONDS)
            preset = status()["presets"]["arms"][role]
            if preset["role"] is None:
                assert not preset["error"] and preset["result"] == "reached", (role, preset)
                print("REACHED", role, flush=True)
                return
            try:
                post("hold", role)
            except urllib.error.HTTPError as error:
                # Expected race: the move can finish between the status read and this heartbeat.
                detail = json.load(error)["detail"]
                if error.code != 409 or detail != "No running preset":
                    raise RuntimeError(detail) from error
                print("Finishing:", detail, flush=True)
        raise RuntimeError(f"{role} timed out")
    finally:
        if status()["presets"]["arms"][role]["role"] is not None:
            post("stop", role)


for role in ROLES:
    raise_arm(role)
    time.sleep(1)  # Let braking settle before the next arm moves.
