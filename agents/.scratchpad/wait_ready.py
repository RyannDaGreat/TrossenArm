"""Query. Wait until four arms are ready and four cameras deliver frames."""
import json, time, urllib.error, urllib.request
WAIT_SECONDS = 45
deadline = time.monotonic() + WAIT_SECONDS
while True:
    try:
        with urllib.request.urlopen("http://127.0.0.1/api/status", timeout=2) as response:
            state = json.load(response)
        if (len(state["arms"]) == 4 and all(a.get("ready") for a in state["arms"].values())
                and len(state["cameras"]) == 4 and all(c["frames"] for c in state["cameras"].values())):
            break
    except urllib.error.URLError as error:
        print("Waiting:", error, flush=True)
    if time.monotonic() > deadline:
        raise TimeoutError("Dashboard not ready")
    time.sleep(1)
for role, a in state["arms"].items():
    print(role, a["error"], a["modes"], [round(q, 4) for q in a["joints"]], flush=True)
