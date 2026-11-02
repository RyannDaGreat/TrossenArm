# Trossen robot arms

Read `agents/todo.md` and, if present, `agents/manifest.md` and `agents/concerns.md` before planning or changing files.

This is a portable dump. Use paths relative to the Git root. Keep experiments, downloaded tools, and test results in `agents/.scratchpad/`; keep logs in `agents/.scratchpad/logs/`.

Current state: the right-follower gripper completed 12 small open–close cycles; the video was visually verified and revealed in Finder. Continue read-only babysitting until stopped; do not repeat motion or success notifications. For later motion requests, verify physical clearance and camera view first. Arm-joint motion is authorized for the planned, staged right-follower upright task and leader L-pose tasks. Keep a single motor-control owner, observe each stage, and do not run blind scanning sweeps. Other arms remain unchanged. Do not run vendor motion demos blindly. Follow the manifest's safety and speech requirements.

Python: use `uv run` only. Never use `pip install`, `uv pip install`, or another pip installation command. Keep `pyproject.toml` and `uv.lock` at the project root. Declare dependencies there or in PEP 723 script metadata. Keep project notes in `agents/manifest.md`, not in separate notes files. Keep generated environments and caches inside this dump, ignored by Git and reproducible.

Box labels supplied by the user:
- Leader right: `192.168.1.2`
- Follower right: `192.168.1.4`
- Leader left: `192.168.1.3`
- Follower left: `192.168.1.5`
## Preserve capability

Before adding anything I did not ask for, ask: does this make it less capable? If yes, do not add it. This is a trusted intranet application; I control every device on this network. Do not impose internet-facing assumptions or arbitrary limitations. Double-check restrictions I did not explicitly request and remove arbitrary ones. Apply this rule to every task.

