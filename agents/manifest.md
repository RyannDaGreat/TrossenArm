## Verified installation: all four Up poses face north

The operator visually confirmed all four arms face north after the updated Up moves. The arms are mounted consistently for this mapping; do not treat leader mount registration as unknown in this installation. Both left arms use base +91.2°, both right arms use −87.6°. Up must set these angles, reset wrist yaw and tool roll to zero, open the gripper, and raise the arm. North remains the duck’s beak direction toward the rear wall. This is operator-confirmed visual alignment, not a precision survey. Reassess only if the mounting arrangement changes.

All four completed their eight-second trajectories and subsequently reported seven idle modes, no errors. Post-move wrist images agree with the previously registered north wall: `agents/.scratchpad/base-up-left-after.jpg`, `agents/.scratchpad/base-up-right-after.jpg`. Motion record: `agents/.scratchpad/logs/base-up-all.log`.

# Goal and current state

North turn execution: stock wrist-camera geometry and north-wall junction estimates place local north at approximately +91.2° left and −87.6° right. Use these approximate bearings for one continuous eight-second base turn per follower, preserve current shoulder/elbow/pitch, and bring tool roll to zero so both wrists share the same orientation. This is visual compass alignment, not precision calibration. Inspect fresh pre/post camera images and encoder/error readbacks; unchanged factory bounds and single hardware owner apply. Evidence and assumptions: `agents/.scratchpad/cardinal-findings.md`, pinned stock URDF and wall-line analysis in `agents/.scratchpad/cardinal-assets/`.

Control and observe four Trossen WXAI arms from this portable Git project. Keep robot identity, hardware ownership, current geometry, and measured camera performance explicit. Never infer collision clearance or metric room coordinates from uncalibrated camera images.

**Current result:** both followers reached the locally derived maximum-height pose within existing nominal joint limits, about 0.85345 m above their own bases. Left used four observed 8/3-second stages; right completed one continuous eight-second move. Both ended idle/no error. Post-idle heights were left0.85278 m and right0.85302 m. Earlier bent poses did not meet the user's intended height and are historical evidence only. Both bases now face approximate duck north (+91.2° left, −87.6° right); both tool rolls are zero. Post-turn wrist images show the north wall level. This is visual alignment, not precision calibration. The two-view recorder is `agents/.scratchpad/record_two_views.py`; `scratchpad.py` is the disposable offline height study.

Do not auto-enable following. The viewer owns four cameras and all robot telemetry drivers; stop it before standalone motor scripts and confirm the previous owner has exited. Never issue competing driver commands. AX88179A/en8 is configured and verified at 192.168.1.100/24.

**Verified:** four live camera feeds, live encoder-driven geometry for all four arms, right-follower small/full gripper cycles, and a staged sky-facing right-follower pose. The dashboard was tested with Puppeteer, visually inspected, opened in the browser, and announced through both channels. A 20-second browser test measured approximately 30 drawn frames/second for each camera; exact results are in `agents/.scratchpad/web-verification.json`. This is not a long-duration soak or exposure-to-screen latency certification.

**Pending:** left-pair puppeteering is implemented and the user's physical trial moved the follower, but it stopped on the software measured-velocity guard; this is not yet a reliable completed trial. The final 60 ms target-interpolation adjustment and detailed speed diagnostics are offline-tested only, not live-tested. Do not restart it automatically. Both leaders copied the raised follower joint poses on 2026-10-29, with verified feedback and final idle/no error. A static four-view environment inventory exists; no 360-degree arm sweep or calibrated room map exists. Full-stroke video replay still needs its own final VLM/Finder delivery check.

# Glossary

- Dump: self-contained, movable Git project, with no dependency on its absolute location.
- Leader: finger-handle arm used as operator input. Follower: corresponding output arm.
- SDK: vendor device-control interface. UVC: standard USB camera interface.
- Nominal bounds: minimum/maximum positions accepted as motor targets. Feedback tolerance: additional measured-position allowance around those bounds before the controller reports a fault; it does not extend the permitted targets.
- VLM: the assistant's visual inspection of real captured images/video frames.
- Idle: vendor braking state, not electrical power off or guaranteed exact position hold.
- FK: forward kinematics; joint angles transformed into link/tool geometry.
- DH: Denavit–Hartenberg convention used by the manufacturer's geometry table.
- Base frame: one robot's local coordinate system. World registration: calibrated placement of different bases/cameras in one coordinate system; not implemented.
- Relative teleoperation: preserve the starting follower pose and mirror changes in leader joints rather than immediately copying unmatched absolute angles.
- Deadman: a control that must stay actively held/refreshed; releasing it or losing heartbeat stops powered following.
- Autopilot: make routine decisions without unnecessary blocking. Bulldog: persist without bypassing safety. Babysitting: monitor ongoing work until stopped. Ponytail: smallest complete, checked implementation.
- Glossary: definitions of project-specific terms.

# Offline reference — start here

Read this index and search the listed local source before using the internet. Keep newly learned behavior, source version, and local evidence in this manifest; keep mistakes and superseded interpretations in `agents/concerns.md`. Use the internet for facts missing from the local material or for a deliberate version check. Paths below are relative to the Git root. The vendor checkout is `agents/.scratchpad/trossen_arm/`, verified tag `v1.8.8`, revision `084ef0a74d3e6b71d640ac9907e4b48e04efcdcf`; its recreation command is in Reproducibility and verification.

| Question | Local source and entry point |
| --- | --- |
| What is a command bound versus a feedback tolerance? | `agents/.scratchpad/trossen_arm/docs/getting_started/configuration.rst`, Joint Limits, lines 418–427; `agents/.scratchpad/trossen_arm/include/libtrossen_arm/trossen_arm_type.hpp`, `JointLimit`, lines 136–152 |
| What units, duration, and modes does the SDK accept? | `agents/.scratchpad/trossen_arm/include/libtrossen_arm/trossen_arm.hpp`, `set_arm_positions` around line 129, `set_joint_modes` around line 601, `set_arm_modes` around line 637 |
| What are this connected arm's actual limits and pose? | `agents/.scratchpad/prepare_upright.py`; recorded left-follower check: `agents/.scratchpad/logs/left-preflight-20261029.log`. Requires exclusive SDK ownership; never run alongside the viewer. |
| How are changed USB ports and camera identities handled? | `web/source/backend/robot_camera.py`: `mac_usb_serials`, `discover`, `select_camera`; `web/source/backend/server.py`: `SERIAL_ROLES`, `assign_roles`; `agents/.scratchpad/usb_identity_probe.py` for raw local USB identity records |
| How do I inspect cameras or record without rediscovering the approach? | Running viewer: `/api/status` and `/api/camera/{role}/snapshot.jpg`. Standalone scripts: `agents/.scratchpad/preview_cameras.py`, `camera_montage.py`, and `scratchpad.py` (two-view 640×480 recording; live gripper opt-in). The preview script's 1280×720 default failed on this Mac; use the verified 640×480 profile. |
| How are staged poses executed and checked? | `agents/.scratchpad/raise_arm.py`, `upright_offline_test.py`; per-arm plans, approvals, snapshots, and measured status under `agents/.scratchpad/<role>-motion/` |
| Where are geometry and fault behavior documented? | `agents/.scratchpad/trossen_arm/docs/specifications.rst`, `docs/troubleshooting.rst`; implementation: `web/source/backend/geometry.py` |
| How do I verify the existing UI without touching motors? | `agents/.scratchpad/verify_web.mjs`; saved `web-verification.json` and `web-viewer.png`. `verify_controls.mjs` mocks all control POSTs. |

## Joint-limit facts needed for the current lift

The local v1.8.8 configuration document distinguishes **command clipping** from **feedback fault checks**. Position commands are clipped to `min(max(command, position_min), position_max)`. Measured position is checked against `position_min - position_tolerance` and `position_max + position_tolerance`. Header units are radians for arm position/tolerance and radians per second for arm velocity. A feedback reading outside nominal bounds alone is insufficient to diagnose a limit fault; inspect the configured tolerance and controller error. Tolerance is not permission to send targets outside nominal bounds or proof of collision clearance.

Actual left-follower readback at 2026-10-29 20:56:42 (`left-preflight-20261029.log`):

| Quantity | Measured/configured value |
| --- | --- |
| Wrist yaw / nominal maximum | 1.6397726536 / 1.5707963705 rad; excess 0.0689762831 rad, about 3.95° |
| Position tolerance, joints 0–2 | 0.200000003 rad |
| Position tolerance, wrist joints 3–5 | 0.400000006 rad |
| Velocity maximum, joints 0–2 | 6.283185482 rad/s |
| Velocity maximum, wrist joints 3–5 | 9.424777985 rad/s |

This wrist reading is inside the existing feedback allowance. The authorized lift uses a two-second initial target explicitly clamped to nominal bounds, then four quarter-waypoints toward `[starting yaw, π/2, 1.7, π−1.7, 0, starting roll]`. `TROSSEN_STAGE_SECONDS` selects the stage duration, bounded to 8/3 through 8 seconds; gripper stays idle, each stage is observed, and errors trigger cleanup. No factory limit or tolerance is widened. These recorded numbers are evidence for this readback, not defaults to assume for another arm or after reconfiguration. They also do not alter the separate, stricter puppeteering trial guards.

# Requirements and workflow

All actual human inputs belong in `agents/transcript.md`, near-verbatim with obvious dictation artifacts/stutters removed, no semantic reinterpretation, and unclear words marked. Keep editorial notes outside quotations. The transcript is the record of user ideas; this manifest also includes explicitly identified implementation decisions.

- Portable dump. One scoped instruction file, `AGENTS.md`; current work in `agents/todo.md`; current design here; append-only mistakes/results in `agents/concerns.md`. No redundant notes file.
- Experiments and evidence stay under `agents/.scratchpad/`. The user explicitly requested promotion of the web app into `web/`.
- Root `pyproject.toml` and `uv.lock`; **Python and dependencies through `uv run` only. Never any pip-install command.** Keep generated environments/caches inside the dump, ignored and recreated after moving it.
- Orthogonal commits using `[P]` prefix; no push unless requested. User made initial commit `9b25ae3`.
- This session requests a timely finite hardware demonstration. Historical session modes do not auto-enable following or repeated motion.
- No unnecessary intermediate speech. Answer direct status questions. Report verified outcomes and genuine terminal blockers, not setup milestones as completed tasks.
- Current speech instruction: chat first, then speak one or two English sentences through `https://ntfy.sh/shine_rut` only after completing the task. Say Yankee Doodle after verified raised arms. No intermediate speech or old-topic delivery.
- Concise functions, explicit CQS classification and examples, documented image/tensor shapes, meaningful error reports. No silent runtime fallback. Use einx for applicable tensor operations. All CSS component sizes/colors use root custom properties.
- No absolute project paths stored in code. Derive the Git/project root at runtime. Windows/Linux camera adapters are mock-tested; only this Mac has real hardware verification.

# Network and identity

| User label | IP | MAC |
| --- | --- | --- |
| Leader right | 192.168.1.2 | 04:e9:e5:1a:5f:78 |
| Follower right | 192.168.1.4 | 04:e9:e5:1a:5e:5f |
| Leader left | 192.168.1.3 | 04:e9:e5:18:11:da |
| Follower left | 192.168.1.5 | 04:e9:e5:1a:5e:8b |

Controllers report `wxai_v0`, firmware `1.8.4`; use driver `trossen-arm==1.8.8` (matching minor version), Python 3.12. The vendor core is a precompiled binary, not audited implementation source. Do not upgrade firmware merely to match a newer package.

Current setup: AX88179A network service on `en8`, manual `192.168.1.100/24`, no router. Wi-Fi and VPN remain unchanged. Discover service/interface identity before configuring a new host. The current right-follower route/ping check succeeded after `networksetup -setmanual AX88179A 192.168.1.100 255.255.255.0`.

Reachability and a label do not alone certify physical identity, mounting, or clearance. The user reports a visual safety check and has separately authorized gripper, upright follower, leader, and left-pair puppeteering work. Scope those permissions to the requested tasks, not arbitrary scans.

# Camera library and roles

Canonical library: `web/source/backend/robot_camera.py`; scratchpad import shim preserves earlier experiments.

| Role | Stable serial |
| --- | --- |
| Left wrist | 418643070450 |
| Right wrist | 418643070460 |
| Top | 418643070452 |
| Bottom | Not reported on this Mac's USB2 path |

All four are Intel RealSense D405, VID/PID `8086:0b5b`. Camera USB and robot Ethernet are separate connections.

- macOS: enumerate native UVC devices with `cv2-enumerate-cameras`. Join current AVFoundation UID location to current USB-registry location and serial; never save an OS camera index. Missing serial is explicit `None`. Ignore child service records lacking physical-device identity rather than confusing them with USB devices.
- Windows/Linux: explicit RealSense SDK path, select model/serial. No hidden fallback from SDK failure. Mac uses UVC by design because its SDK device-access probe failed.
- Match the three known serials to roles. The unique remaining fourth D405 is bottom. Missing/extra/ambiguous cameras fail loudly. On this Mac its observed UID was `0x11100080860b5b`; that is session-only, rediscovered at startup, never a portable key.
- `open_camera(serial=None, uid=None, width=1280, height=720, fps=30)` owns capture lifetime. A serial and UID must not both be supplied. `read_bgr(camera, width, height)` returns `(H,W,3)` uint8 BGR; `read_rgb(camera)` returns default `(720,1280,3)` uint8 RGB. The web backend uses 640×480 to accommodate USB2 bandwidth and four simultaneous feeds.
- Four-view montage: `agents/.scratchpad/four-camera-montage.png`, displayed and visually inspected. Images establish views, not a calibrated 360° map.

# Web observatory

The only visible entries directly under `web/` are `run-the-server.sh` and `source/`. The script resolves the repo root, builds the frontend with the lockfile, then starts the single Python backend on all interfaces at port 80. Change port with `TROSSEN_WEB_PORT` when required; choose a port far from existing listeners.

- `web/source/backend/server.py`: FastAPI lifecycle, camera capture/encoding, read-only arm telemetry, status JSON, JPEG snapshots, bounded WebSocket streams.
- `web/source/backend/geometry.py`: official classic-DH FK, output `(9,3)` XYZ frame origins and `(4,4)` tool transform. Uses einx matrix products. Tool forward is +X; stock leader/follower tool offset is 0.156062 m along flange +X.
- `web/source/frontend/`: Svelte/Vite, Three.js geometry, Futura system font with explicit sans-serif fallback, Swiss-style grid/typography/colors.
- Each camera has one capture thread, one encoder thread, one replaceable raw slot, and one replaceable JPEG slot. No accumulating frame FIFO. Encode once per frame, not per viewer.
- `/ws/camera/{role}` sends network-order uint64 sequence + float64 server read-return time + JPEG bytes. Browser acknowledges only after bitmap decode and canvas draw. One unacknowledged frame per viewer; timeout disconnects stalled viewers. JPEG WebSocket compression is disabled.
- `/api/status` exposes measured capture FPS, frame age, encoding time, post-read-to-draw ACK age, and arm state. `/api/camera/{role}/snapshot.jpg` returns the newest actual JPEG or explicit unavailability. No prerecorded substitution.
- Arm owners configure the correct leader/follower preset and publish joints/modes/tool geometry at 20 Hz. Startup and ordinary reconnect do not clear errors; the explicit Clear error action uses the supported configure reset flag after the old owner exits. FK XYZ must agree with controller XYZ within 5 mm. Geometry layout is **schematic in four separate base frames**, not a measured room arrangement. Idle/braked status is visible. A same-origin, intranet `/api/puppet` endpoint queues intent to the single left-pair owner; HTTP handlers never call the SDK. Right-arm owners publish telemetry and execute explicitly requested named presets.
- Browser tests: `agents/.scratchpad/verify_web.mjs`; results `agents/.scratchpad/web-verification.json`; screenshot `agents/.scratchpad/web-viewer.png`. Four feeds measured about 30 fps each over 20 seconds, five canvases rendered, all four FK checks passed, and no JS errors remained. Exact 30.000 fps minimum and exposure-to-screen latency are not certified. The ACK figure includes round trip after read return, not sensor exposure delay.

# Verified robot experiments

## Right-follower gripper

Small mode completed 12 open–close cycles. Original video `agents/.scratchpad/gripper-motion-20261028-210146.mp4` (2383 frames, 79.433 s); zoom replay `agents/.scratchpad/right-gripper-12-cycles-zoom.mp4` was VLM-checked, revealed in Finder, and announced. Telemetry log: `agents/.scratchpad/logs/gripper-twelve-cycles.log`.

Full mode completed four full cycles using factory targets near 0 and 0.04 m, eight seconds per half-cycle (64 seconds cycling). All eight telemetry endpoints passed; seven modes ended idle with no error. Recording: `agents/.scratchpad/gripper-full-stroke-20261028-212658.mp4` (2137 frames, 1280×720 H.264/yuv420p). Public-domain Yankee Doodle was posted only after measured movement. Final VLM/Finder replay delivery for this separate full-stroke file remains a TODO.

Control invariants in `gripper_test.py`/`record_gripper.py`: explicit live opt-in; camera-ready gate; correct `.4` follower preset; initial seven idle modes/no errors; preserve all six arm limits; 20 N gripper command cap, original 0.25 m/s velocity bound and feedback tolerances; never auto-increase force or widen position bounds. Neither cap is a certified human-contact safety rating. Initial out-of-bound feedback is accepted only within both factory tolerance and 1 mm. Endpoint tolerance is 1 mm; small mode requires ≥1 mm directional travel per 2 mm command; full mode requires ≥90% expected directional travel. Six arm joints remain idle and drift ≤0.005 rad. Always return idle/cleanup, surfacing cleanup failures too. Do not reuse the known-fault recovery flag for unknown faults.

## Right follower upright

Four staged waypoints completed under one persistent driver, with fresh top/bottom images inspected between stages. Plan preserves base yaw/tool roll, targets shoulder π/2, elbow 1.7 rad, wrist pitch π−1.7, wrist yaw 0. This is a verified derived pose, not a generic safe vendor recipe.

Final measured joints: `[-0.1302738935,1.5707255602,1.6996643543,1.4417868853,-0.0001907378,-0.6258106232]`; tool XYZ `[0.2530921779,-0.0331235099,0.7112664751]` m; forward `[0.0000948267,0.0001799440,0.9999999793]`. Final modes idle/no error. VLM confirmed sky-facing gripper, and an original success verse was spoken. Subsequent idle drift is observable; idle is not an exact position hold.

Scripts: `prepare_upright.py` (configuration/readback + offline model checks), `raise_arm.py` (single-owner staged motion), `upright_offline_test.py`. Runtime plans/approval/status and stage images stay ignored in the scratchpad. Stop requests and approval timeouts brake/clean up. Generalized runtime plan selects correct role/preset; never use a follower preset on a leader.

## Leaders

Both `.2` and `.3` return joint readings. Manufacturer-supported position mode and gravity-compensated external-effort mode are documented. Reference home/L candidate is `[0,π/2,π/2,0,0,0]`; preserve base yaw/tool roll when deliberately reducing unnecessary rotation. This is not proof of swept-volume safety.

Both leaders completed follower-pose copies on 2026-10-29. Right leader initial wrist yaw −1.8816 rad was inside the factory feedback allowance (nominal minimum −π/2, tolerance0.4 rad); all commanded targets stayed inside nominal bounds. Both completed one eight-second main trajectory and returned seven idle modes with No error. Human hands must leave handles before powered motion.

# Left-pair teleoperation — implemented; live trial incomplete

User wants leader-left `.3` to control follower-left `.5`. Vendor `demos/python/teleoperation.py` supports this but its example IPs differ, it automatically moves both arms home/sleep, and it copies absolute joints with force feedback. **Do not run that example unchanged.** Current poses are unmatched; direct copying can cause a large follower jump.

Implementation plan: preserve sole SDK ownership inside the web backend, use a dedicated left-pair owner rather than competing processes, start from latched relative joint references, rate/position-limit output, and avoid force-feedback amplification. Require an explicit held control and heartbeat to keep following active; loss of heartbeat/browser closure returns idle without an automatic home/sleep move. A bounded session and visible status must distinguish ready, active, limited, stopped, and faulted. The user explicitly requests robot controls in a themed modal, with toggle switches rather than checkboxes, and basic puppet enable/disable. The user rejected hold-to-follow because it occupies a hand needed on the leader. Use a latched on/off puppet toggle with a 0.5-second browser heartbeat timeout, 60-second session cap, 50 Hz pair loop, 0.25 rad/s command-rate limit, and ±0.25 rad initial-reference excursion cap. These are conservative assistant-selected trial bounds, not manufacturer-certified safety limits. Keep both grippers idle for the first arm-only trial; show this prominently. Initial follower corrections up to 0.002 rad at factory bounds must be disclosed and confirmed in the modal; larger mismatches block activation. Require an operator-clearance acknowledgement each time the modal is opened. Check tracking error, measured velocity, modes, controller faults, and timing; never auto-resume a faulted driver. Browser motor endpoints accept same-origin intranet clients. A software heartbeat cannot guarantee stopping if the process or SDK blocks; require a reachable physical stop and explain this limitation. No automatic home/sleep/reset button until a calibrated safe path exists. At a software/factory position boundary, clamp only the affected joint inside unchanged bounds and display saturation; do not classify tiny encoder jitter at a boundary as an SDK fault. Continue enforcing command-rate, excursion, tracking, velocity, deadline, and mode guards. Toggle off, closing the modal, browser focus loss, heartbeat expiry, or session expiry stops and disables following. An acknowledgement is required before enabling. Research confirms the vendor supports this host-side loop; live human puppeteering remains unverified until tested.

The user also requests optional real robot models with a wireframe/model toggle, retaining the UI theme. Research found https://github.com/TrossenRobotics/trossen_arm_description at revision `1f36d47d104ad9370eb9a30ac255f682c42449c5`. Expanded URDFs: `urdf/generated/wxai/wxai_follower.urdf`, `wxai_leader_left.urdf`, and `wxai_leader_right.urdf` in that directory. Meshes are STL under `meshes/wxai/`; arm meshes use meters with identity visual origins, while `meshes/peripherals/d405.stl` needs the URDF's 0.001 scale and visual transform. Root license is BSD-3-Clause (Trossen 2025); camera description also carries Intel 2023/Apache-2.0 notices. Preserve notices. Use URDF link transforms, not DH-origin points alone, for mesh orientation. The researcher numerically compared the URDF and existing DH geometry over 100 synthetic poses. No model assets or model toggle have been installed yet, and none are registered to this room.

`puppet.py` now latches stop requests until the owner confirms idle, preserves per-client intent sequence numbers, checks cancellation/deadlines before each write, retires SDK instances that raise, stops the healthy follower before leader teardown, and reports `active=None`/`stop_unconfirmed` when braking cannot be established. Faults require deliberate restart; there is no automatic resume. The modal toggle frees both hands while sending heartbeats; closing/blur/off stops it. Boundary saturation clamps the affected joint and displays its requested/limited angle and whether the bound is from the controller or the ±0.25 rad trial window. Hardware limits are not widened. Measured follower speed remains guarded at 0.75 rad/s; final code reports joint and actual speed and interpolates targets over 0.06 seconds instead of instantaneous steps. The latter was added after the last physical speed-guard stop and has not been live-validated.

Offline controller tests cover mapping/boundary jitter, stop/rearm races, cancellation during activation, delayed reads, peer stopping order, failure status, heartbeat expiry, and cleanup. API tests reject foreign/missing Origin and invalid commands. Puppeteer tests intercept every control POST, so they validate the modal/toggle/heartbeat/stop UI without moving hardware. Latest stream measurements remained about 30 fps per camera. Human trial evidence is in `agents/.scratchpad/logs/puppet-trial-monitor.log`; do not describe the guard-stopped trial as fully successful.

# Environment inventory and safety limits

Stored four-camera images show a crowded tabletop, two follower assemblies, rails/uprights, loose cables, tools/small parts, equipment, nearby wall/chair/fabric panel, and people in some side views. Blind regions include behind housings, outside frame edges, under the table, and behind foreground jaws. No full 360° coverage, metric depth, collision meshes, extrinsics, or verified leader-base placement exists. Do not use an unverified sweeping arm to discover obstacles. A future scan needs current physical clearance, calibrated geometry, cable management, bounded joints, and one motion owner.

Driver faults may brake arms and close grippers; cleanup/destruction changes modes. Never continue using cached feedback after a driver daemon failure. Keep error clearing off unless an independently understood fault has an explicit recovery plan. Manufacturer limits are not contact-safe ratings. Do not disable safeguards because a task is slow.

# Reproducibility and verification

Root `pyproject.toml`/`uv.lock` define Python 3.12, camera/web/math dependencies, and optional `robot` extra (`trossen-arm==1.8.8`). Frontend package/lock files remain inside `web/source/frontend/`. No system installs were required. Ignore vendor checkout, environments, caches, node_modules, built dist, logs, runtime state, and camera media; track intentional code, locks, and documentation.

Run from repo root:

```sh
export UV_CACHE_DIR=agents/.scratchpad/uv-cache
export UV_PYTHON_INSTALL_DIR=agents/.scratchpad/uv-python
uv run --extra robot --locked agents/.scratchpad/gripper_test.py
uv run --extra robot --locked agents/.scratchpad/camera_offline_test.py
uv run --extra robot --locked -m doctest -v web/source/backend/geometry.py
./web/run-the-server.sh
```

Offline tests never imply Windows/Linux hardware validation or physical collision checking. Live tests must not run concurrently with the server owner. Puppeteer tests use a scratchpad script and an explicitly supplied local Chrome executable; do not hardcode its machine path into the portable project.

Official repository: https://github.com/TrossenRobotics/trossen_arm ; ignored local checkout tag `v1.8.8`, revision `084ef0a74d3e6b71d640ac9907e4b48e04efcdcf`. Recreate with `git clone --depth 1 --branch v1.8.8 https://github.com/TrossenRobotics/trossen_arm.git agents/.scratchpad/trossen_arm`. Versioned docs: https://docs.trossenrobotics.com/trossen_arm/v1.8/ . Key sources: `docs/specifications.rst` (DH), `docs/getting_started/configuration.rst` (limits/compensation), `docs/troubleshooting.rst` (faults), headers (API), and teleoperation/gravity-compensation demos. Historical failed approaches and corrections belong in concerns, not stale instructions here.

# Semantic Bindings

None.

# Current-session demonstration details

The current left-follower request and verified limit interpretation are defined near the top in Goal and current state and Offline reference. Do not widen limits, clear faults, or activate beyond factory feedback tolerance. Keep one driver owner and inspect stage images.

Use explicit 640x480 capture for recordings and staged snapshots on this Mac. Reuse the existing guarded gripper exercise when gripper motion is requested; no intermediate speech and no unknown-fault clearing. Motion scope follows the current user request; both follower lifts and subsequent leader copies are complete. Prefix every user-facing message and eventual speech with Marvin.

## Verified outcome on 2026-10-29

All four cameras delivered live 640x480 video at approximately 30 fps on the new Mac. Browser test passed; four robots reported ready/idle. Two right-follower gripper cycles were measured and visually checked, saved in agents/.scratchpad/gripper-right-20261029-205125.mp4 and gripper-top-20261029-205125.mp4 (574 frames each). Four observed right-follower lift stages completed: final tool XYZ [0.233651,-0.103001,0.711266] m, forward [0.000645,0.000341,0.9999997], final seven idle modes and no error. Stage images and status are in agents/.scratchpad/follower_right-motion/.

The left follower then completed all four 2.6666667-second stages with unchanged limits. Final measured joints were [0.7932783961,1.5543221235,1.7000458241,1.4417868853,-0.00171663996,0.00133516442]; tool XYZ [0.1717265173,0.1749072955,0.7151307443] m and forward [-0.0129481,-0.0107067,0.9998588468]. All seven joints finished idle with No error. The top image visually confirmed both followers raised. Evidence: agents/.scratchpad/follower_left-motion/upright-status.json, upright-stage-{0..4}-{top,bottom}.png, and agents/.scratchpad/logs/upright-left-20261029.log. Restore the web viewer as the single hardware owner after standalone motion exits. No automatic following.

After braking, measured idle drift reduced left tool height to 0.67395046 m (forward Z 0.9904169) and right height to 0.6919077 m (forward Z 0.997793). Both remained raised, idle, and error-free; stage endpoint coordinates are not an exact held pose. The viewer was restarted with all four feeds near 30 fps and opened at a fresh browser URL.

## Tallest upward follower target

Local DH geometry gives z = 0.1035 + a sin(s) + b sin(A-s) + 0.06775 + 0.02895 + 0.156062 when the final links/tool are vertical, where a=0.264 m, b=hypot(0.245,0.06) m, A=e+atan2(0.06,0.245), s=shoulder and e=elbow. For fixed e, maximize with s=atan2(a-b cos(A), b sin(A)). Over the configured elbow range [0, 3π/4], maximum height increases with e, so use the unchanged nominal elbow maximum; wrist pitch is s+π/2-e and wrist yaw is zero. Preserve base yaw/tool roll. Expected target is shoulder1.3045514, elbow2.3561945, wrist pitch0.5191532 rad; tool height0.8534476 m and horizontal radius0.020 m. This is the kinematic height maximum for this model and configuration, not permission to bypass clearance checks or change limits. Use distinct <role>-tall-motion runtime folders to preserve earlier pose evidence. Verify actual feedback and final views; idle may drift.

The user objects to repeated pauses and confirms the workspace is empty. For the already model-checked tall-pose transition, allow one continuous eight-second joint-space move, with initial/final camera inspection and the existing 20 Hz controller/error/stop checks. This avoids artificial stops at quarter-waypoints without widening limits or increasing motor limits. `TROSSEN_CONTINUOUS=1` in preparation selects fractions=[1.0]; runtime duration remains explicitly bounded. Unknown base-yaw registration is a separate issue and must not delay completing height changes at unchanged yaw.

## Duck-defined cardinal directions

North is the duck's beak direction, toward the wall/rear crossbar and top of the fixed-camera image. East is image-right/right-follower side; south is toward the fixed cameras/front table edge; west is image-left/left-follower side. Vertical up is separate. Verified from left-tall stage0 top/bottom images: orange beak at image top and duck's back facing bottom camera. Qualitative image directions are not a metric room calibration. Earlier arms had opposing inward lateral components; exact NE/NW labels are not verified because height affects projection. Verified Up base headings are +91.2° for both left arms and −87.6° for both right arms; q0=0 is not north. At tall pose, tool radial offset is only20 mm, and elbow lies on the opposite side; proposed facing convention is positive radial direction toward north. Wider fixed-camera coverage was requested because tall arms are now partly outside both fixed views. All four arms completed the updated base-aligned Up move; the operator visually confirmed all four face north. Details/evidence: agents/.scratchpad/cardinal-findings.md.

## Arm-up preset controls

The operator wants a Swiss-style Robot controls panel with illustrated Left arm up and Right arm up actions alongside puppet mode. Use a clear grid, restrained colors, strong type hierarchy, concise labels and simple SVG arm diagrams. Record later design preferences here as they emerge. The presets raise any selected arm toward the validated tall pose in one eight-second interpolation, set its side’s verified north base angle, reset both wrist axes, and open the gripper. Wrist yaw becomes zero for a vertical tool. A preset and puppet mode cannot own the same arm concurrently; disjoint arms may move independently. Browser intent is ordered, expires after 0.5 seconds without heartbeat, and stops on blur, close or Stop. Only the existing SDK-owner thread writes motors. Limits stay unchanged; faults never auto-clear; uncertain stops remain explicit. Hardware behavior still requires a supervised live validation after offline tests.

Implementation: `web/source/backend/presets.py` owns ordered preset intent; `LeftPair` and right-arm telemetry call it on their existing motor-owner threads. A shared reentrant lock makes puppet/preset reservations atomic. The pure tall-target function uses the actual elbow maximum and local WXAI DH dimensions; tests reproduce 0.853447555 m tool height. The modal has illustrated leader and follower cards in a collapsible section, a separate puppet row and a sticky Stop button. Offline checks: `agents/.scratchpad/presets_offline_test.py` (14 mocked tests plus geometry doctest) and `agents/.scratchpad/verify_presets.mjs` (isolated static fixture; every control POST intercepted). Build with the existing frontend npm script. No added dependencies.

## Leader copies of tall followers

Both leaders copied their matching follower six-joint poses on 2026-10-29; grippers stayed idle. Maximum endpoint joint error was below0.001rad. Tool heights were0.852276m left and0.852356m right, relative to each base. Both final states: seven idle modes, No error. The operator confirmed this installation mounts each leader/follower pair consistently: the shared side-specific Up base angle faces north on both. Evidence: `agents/.scratchpad/leader_left-copy-motion/`, `agents/.scratchpad/leader_right-copy-motion/`, and `agents/.scratchpad/logs/leader-left-copy-20261029.log` / `leader-right-copy-20261029.log`.

## Standing leader-clearance assumption and reference photographs

The user states that the leader movement paths will basically always be clear: the leaders project outward into open room space. For the current installation, treat ordinary requested leader motions as cleared by the operator; do not repeatedly ask for clearance or require fixed-camera re-aiming merely because leaders are outside those camera views. Reassess if the installation changes or current evidence shows a person or obstacle entering the intended path. Retain factory joint limits, fault checks and exclusive motor ownership.

User-supplied photos were reviewed and copied without alteration:
- [Oblique rig view](reference-images/rig-oblique-leaders-outside-frame.jpeg): leaders project outside the front frame; raised followers are behind them.
- [Front clearance view](reference-images/rig-front-leader-clearance.jpeg): shows both leader mounts and surrounding open space.
- [Opposite oblique view](reference-images/rig-opposite-oblique.jpeg): confirms the rig arrangement from the other side.
- [Controller labels](reference-images/controller-role-ip-labels.jpeg): leader right192.168.1.2, follower right192.168.1.4, leader left192.168.1.3, follower left192.168.1.5.

Source filenames: IMG_2088.jpeg through IMG_2091.jpeg in that order. These photos document the installation before the leader copies, not the completed leader pose. Nearby frame members and cables remain part of the installation; the images are not a calibrated collision model.

## Four-arm preset accordion

Position presets live in a native collapsible details/summary section, initially collapsed, with explicit left/right follower and left/right leader up buttons. All four use the same tall-target computation, preserving base yaw/tool roll. Leader buttons raise the selected leader, rather than copying a possibly lowered follower. Existing per-arm SDK owners execute each request; the left pair routes the selected role through its guarded SDK method. Shared reservation excludes puppet and other presets, with unchanged heartbeat, cancellation, fault and idle confirmation rules. Validate role routing and shutdown with mocked drivers and intercept all browser control requests during UI tests; no physical motion is needed to implement this change.

## Absolute puppet update
User requests all six angles plus gripper, bounded catch-up, upright aligned engagement, and Up resets wrist yaw/roll to zero and opens grippers for all four roles. Set the side-specific north base heading. Use existing SDK owners and all-joint SDK methods documented in offline vendor teleoperation.py; gripper uses meters. Keep heartbeat, deadlines, factory faults and stop confirmation. No automatic engagement.

Absolute update verification: mocked seven-channel catch-up including delayed feedback and all upright/wrist/gripper/base rejection cases passed; fourteen preset tests, API regressions, build and intercepted browser tests passed. Per-tick follower-feedback anchoring prevents queued error from accumulating. Application target-step limits are0.5rad/s arm,0.02m/s gripper, capped by actual factory velocity bounds; remaining controller position/velocity/fault and heartbeat/deadline guards unchanged. Upright and base alignment tolerance0.06rad; open-gripper tolerance0.002m. Up preserves base yaw, sets wrist yaw and roll0, opens to actual factory maximum, and confirms all7idle on completion. Physically ran left leader/follower Up: grippers0.0400299/0.0400131m, wrist axes approximately0, no errors. Hardware hand-driven seven-axis follow trial awaits operator; never claim mock tests as that trial. Evidence agents/.scratchpad/absolute-up-result.json and logs/absolute-up-20261029.log.

User requests optional unlimited puppet sessions via animated monochrome stopwatch next to toggle. Keep heartbeat/Stop; expiry opt-out per engagement, resets next arm. User dislikes button lockouts: stationary precondition must be recoverable, never latch hardware fault or block Up. Observed live seven-axis copy passed: each axis moved, gripper excursion39.96mm leader/39.26mm follower; one settled sample max arm error0.000382rad, gripper0.0000133m.

Completed real operator-driven absolute copying observation: all six arm joints and gripper moved; no errors in30second sample. At1793324820.577269, all six errors≤0.000382rad (0.022deg), gripper error0.0000133m (0.0133mm). This is one settled sample, not continuous precision guarantee. Evidence agents/.scratchpad/absolute-observation.json. User subsequently hit moving-start error that incorrectly latched fault and disabled Up. Changed it to recoverable StartNotReady; mocked owner verifies ready/idle and rearm afterwards. No hardware fault bypass. Stopwatch widget web/source/frontend/src/widgets/Stopwatch/Stopwatch.svelte shows countdown and optional∞ via ordered unlimited action, resets each engagement, preserves heartbeat/Stop. Tests cover session expiry opt-out, heartbeat expiry, moving-start recovery, intercepted browser click and all14preset regressions. Restarted dashboard ready/noerror. User preference: avoid unnecessary button lockouts; prefer compact monochrome SVG controls.

Completion notification sent to phone topic rp and spoken shine_rut after chat, with human-readable-notification skill clarity review. Product/test commit e59c0b6. Server remains open; no automatic following enabled by assistant.

Right puppet requested: reuse identical seven-axis controller per side, one paired SDK owner each; remove separate right telemetry ownership. Side selection routes UI/API; shared preset lock excludes concurrent modes. Existing left endpoint defaults preserved.

Right puppet delivered: dashboard Arm pair selector routes left/right requests; right pair owns .2/.4 and publishes both telemetry streams, replacing independent right telemetry threads. Both sides share the seven-joint controller and stopwatch. Mock right-owner lifecycle, correct IPs, pair exclusion, API right dispatch, browser right selector/unlimited/Stop, left regressions and14preset tests passed. Both live pairs ready/noerror after restart. Right hand-driven copying has not been physically tested; left seven-axis trial remains valid.

Latest requested left Up: both completed through existing web preset owner, one eight-second trajectory each, wrist yaw/roll reset and grippers open (~0.04003/0.04001m). Heights0.853338/0.853364m; all7idle/noerror. Base headings preserved at approximately−0.2882/−0.2939rad. Fresh fixed-camera view checked before motion; standing leader clearance applies. Evidence agents/.scratchpad/logs/left-up-request-20261029.log. Spoken completion sent via shine_rut.

Robot control design: show separate illustrated Left and Right puppet cards at the same time, each with its own labelled switch and active stopwatch. Do not hide either behind a dropdown. Keep the four illustrated Up presets in the requested collapsible section. Only one mode may own movement; stop and heartbeat remain bound to the pair selected at start.

Both Position presets and Puppet mode use native collapsible sections with state chevrons; puppet starts expanded. Frontend edits use Vite development/HMR with API and camera WebSocket proxy to the existing hardware server; never restart hardware just for UI edits. When an activation is rejected, display the owner reason from current pair status instead of masking it with a subsequent heartbeat "not armed" error.

User requested all four arms upright again and completion speech "Yankee Doodle". Use existing HTTP preset owner sequentially, no server restart. Both puppet owners currently inactive with confirmed idle; fresh fixed view inspected and standing operator clearance applies to leaders.

Current request: allow simultaneous left/right puppet mode, and independent Up trajectories on all four arms with per-card progress. Retain one SDK owner per arm; reserve only overlapping arms (a puppet pair excludes Up on either member). Global Stop covers all locally owned channels, individual stops affect only their channel. Independent heartbeat, ordering, cancellation, and session timers. Keep all existing speed/fault guards. Stage frontend outside the running Vite source to avoid hot-reload interrupting operator motion; do not restart the hardware backend. Deployment requires a later idle handoff authorized by the user.

## Independent controls — staged, not deployed
Backend PresetGroup allocates one existing Presets state machine per arm under the shared lock. LeftPair reserves only its own side. Up on nonoverlapping arms and left/right puppet sessions can coexist; Up and puppet remain mutually exclusive for the same physical arm. All factory limits, speed checks, heartbeat deadlines, cancellation, and idle verification retained.

The new UI is staged at `agents/.scratchpad/independent-ui/frontend/src/Controls.svelte` and `agents/.scratchpad/independent-ui/frontend/src/style.css`. Do not copy these into the live Vite source during operator motion: HMR can dispose controls and trigger stop. Six immutable channel identities each have independent client token, sequence, cancellation generation, heartbeat and error state. Individual switches/Stop buttons cancel only their channel; global Stop/blur/close/pagehide stop all channels concurrently. Per-arm eight-second progress is elapsed trajectory time, not measured distance; the controller still verifies target arrival before releasing the arm. API snapshots expose `presets.arms[role]`.

Verified isolated frontend build and browser tests (all motor POSTs intercepted), four independent Up reservations, two concurrent actual owner loops with four mocked SDKs, independent stop/expiry, overlapping-arm rejection and cancellation during reads. Existing14 preset regressions, right lifecycle regressions and API guards pass. Actual simultaneous hardware motion has NOT been tested.

Deployment pending explicit idle handoff: user prohibited server restart. Backend process63401 still running since2026-10-29 21:57:26; observed left puppet active during final check. No controller restart or motor requests issued for this implementation. After user authorizes handoff, stop/verify all channels idle, stop/wait existing backend, copy both staged UI source files into web/source/frontend/src/, build, and start the sole backend owner; do not automatically enable motion. Vite remains127.0.0.1:43179 and backend28347. Check four live feeds and independent UI status after deployment.

Authorized handoff: user permits one restart after resetting all arms upright. Initial status found left owner already faulted on Missed control interval:0.115s, confirmed idle; left telemetry stale and presets unavailable. Right owner ready/idle. Stop old process and wait exit before standalone sequential Up using unchanged Presets state machine (speed/fault/heartbeat guards intact); verify upright before starting updated backend once. No concurrent SDK ownership or automatic fault clearing.

## Authorized deployment completed 2026-10-29 22:32
User authorized one restart after upright reset. Old backend63401 stopped and fully exited. Standalone handoff_up.py reused unchanged Presets speed/fault/heartbeat guards sequentially; all four reached tool-forward Z>0.99998 and height0.85336–0.85340m, wrists near zero, grippers about0.040m; every final mode idle/no controller error. No guard bypass. Evidence agents/.scratchpad/handoff-up-result.json and logs/handoff-up.log. Only then started updated backend44403 (22:32:28), one restart. Independent UI files copied into canonical frontend source and built. Browser uses Vite43179, proxying existing backend28347; no second restart. No automatic puppet activation.
Final live Vite verification passed: four640x480 feeds30.047–30.097 drawnFPS over20seconds, all four arms ready/idle, no JavaScript errors. Updated browser opened at http://127.0.0.1:43179/?session=independent-ready. Completion spoken via shine_rut including Yankee Doodle.

## Up base alignment
Up sets matching encoder headings for each pair: left +91.2 degrees, right -87.6 degrees, using the previously visually aligned follower headings. Leaders use the same encoder target for absolute puppeteering; this does not establish their world compass direction. Up retains tall geometry, resets both wrist axes and opens the gripper. All seven axes use the existing eight-second trajectory and unchanged factory bounds, speed checks, heartbeat, stop and ownership. Tests must prove differing initial base angles converge to the same per-pair target. Deployment requires the requested backend restart approval; no automatic motion on deployment.

Recovery: timing overruns stop and confirm idle but keep the owner available for explicit re-engagement. A failed owner can be reconnected explicitly only after its thread has fully exited/cleaned up; reconnect creates fresh drivers, verifies seven idle modes and no controller errors, and never clears hardware faults or starts motion. UI shows current backend error before stale request errors; local dismiss is distinct from reconnect. Bound diagnostics display only while following and preserve the actual correction.

## Raw recording sessions — 2026-11-01
User requests a fast working implementation within twenty minutes: start/stop in main UI with recording animation; every available raw robot sensor and camera reading; MP4 camera/browser video and audio; timestamp-keyed raw structured records (JSONL or Parquet), no transcription or processing. Store sessions in top-level data/recordings with unique America/New_York date names. Browser identity/name persists locally, with device metadata and synchronized media timestamps. Include headset VR poses and stereo views only where the browser exposes them, documenting unavailable capabilities accurately. Preserve sole motor owner and all motion safeguards; recording never starts motion. Forks implement backend, frontend, and inventory/capabilities in isolated scratch clones.

### Recording implementation and use
`web/source/backend/recording.py` owns bounded asynchronous recording; `raw_telemetry.py` copies all public SDK RobotOutput arrays. The existing sole hardware owner submits camera frames before JPEG encoding and robot samples at its publication cadence. `Recording.svelte`, `recording.js`, and `recording.css` implement start/stop, animated status, browser naming, explicit media permissions, clock sampling, and WebXR capture. Recording never issues motor commands. Start/stop buttons control shared recording; enable camera/microphone per browser. Keep participating pages open until uploads finish.

Each `data/recordings/YYYY-MM-DD_HH-MM-SS_offset_unique/` contains `session.json`, timestamped `records.jsonl`, `camera_{role}.mp4`, and `clients/{device-and-tab-id}/events.jsonl`, `chunks.jsonl`, `original.media`, and finalized `browser.mp4`. Dates use America/New_York. Camera MP4 is lossy mp4v at 30 fps with frame-index timestamp sidecars; browser originals are retained alongside H264/AAC MP4 conversion. Numeric telemetry is unchanged; no transcription or semantic processing. Host wall/monotonic clocks, browser monotonic/time-origin clocks, round-trip clock samples and media timecodes permit alignment; this is not hardware synchronization or exposure-time measurement. Queue overflow and incomplete uploads are explicit, not silent.

The public SDK exposes joint positions, velocities, accelerations, estimated efforts, external/compensation efforts, rotor/driver temperatures, Cartesian positions/velocities/accelerations/external wrench, and controller/driver versions. It does not expose voltage, motor current, or device acquisition timestamps. Current UVC capture yields color frames only, not depth/IR/intrinsics. Camera bottom uses rediscovered UID, other cameras have mapped serials. Live validation captured 241 frames for each camera and 131 records per robot in about eight seconds, with zero dropped records.

Apple Vision Pro uses Safari immersive-vr with head pose, rendered-eye transforms/projections, input rays and optional hand joints. Reference-space resets are logged. This requires trusted HTTPS on the headset; no physical headset validation has been performed. Physical stereo passthrough images require Apple's native entitled camera API and are not exposed by this browser recorder. Sources: https://webkit.org/blog/15865/webkit-features-in-safari-18-0/ and https://developer.apple.com/documentation/visionos/accessing-the-main-camera . User requests no speech until work is complete, then normal chat followed by a one- or two-sentence English message through the supplied ntfy endpoint.

Current transport: direct offline LAN HTTP at http://192.168.50.136/ . Launch with `TROSSEN_WEB_HOST=0.0.0.0 ./web/run-the-server.sh`, without TLS environment variables. User rejects external services and manual certificate installation. Keep optional TLS tooling available, but do not require certificate setup. HTTP supports server-side robot/camera recording and viewing. Remote browser media and immersive XR require a secure context and are unavailable on LAN HTTP. Hide unavailable capture controls; remove explanatory clutter from the recording panel.

Final verification separates browser support from device testing: desktop Chromium tested live capture over HTTPS, with all four physical cameras and robot telemetry; browser webcam/audio were synthetic test inputs. WebXR/Safari lifecycle tests use mocks. Actual Vision Pro capture has not been tested. The headset must trust the generated CA before using camera/microphone/WebXR; this installation is not performed automatically. Browser video originals are retained alongside derived MP4; fixed-camera MP4 is lossy, so “raw” means no semantic interpretation or transcription, not uncompressed video.

Final TLS deployment verified at 18:36 Eastern: sole backend PID29914, https://192.168.50.136:28347/ . Session `2026-11-01_18-35-24_-0500_d38aaf58` recorded 241 frames per physical camera, 119–120 complete records per arm, and finalized synthetic browser video/audio. Independent decode/schema checks passed; zero dropped records, recorder errors, or JavaScript errors. Recording stopped after test; live viewer remains running, following disabled. Product changes total +701 net lines. All implementation commits remain local, pending user review; no push.

Operator explicitly rejects certificate installation and external services. Use local HTTP; do not attempt further trust installation.

## Offline access and concise interface
Operator: “Using an external server is not an option”; “install certificates manually is not either”; “Want to remove word vomit from our interface, not add extraneous text.” Serve direct HTTP on LAN, without internet, tunnels or certificate installation. Keep only useful labels, controls, status and actionable failures. Hide secure-context-only capture controls on insecure LAN pages. Use the UUID package for identity generation because crypto.randomUUID is unavailable on such pages; both recording identity and motor-control session construction must initialize without secure-context APIs. Motion endpoints accept same-origin intranet clients.

Offline HTTP verification: normal Chromium on the LAN address, no certificate bypass and all external requests blocked, loaded four live cameras and all four robot sources. Recording session `2026-11-01_19-05-34_-0500_486ecf00` saved 106 frames per camera and 57–58 samples per robot, with no errors or dropped records; browser metadata finalized. Build passed. The unsupported remote capture controls and static explanatory paragraphs are removed; local secure-context browser capture remains available through localhost.
## Default HTTP port
User requests the default HTTP port. Set the launcher default to port 80 while retaining the environment override. Keep direct LAN HTTP and the sole hardware owner. Canonicalize the local motor-control origin comparison for a default port (browser Origin omits :80), accepting same-origin intranet clients over HTTP or HTTPS. Verify port availability, idle/no-error arms and no active recording before restart; verify live cameras, recording, and browser loading at http://192.168.50.136/ afterwards.

Port 80 deployment verified: http://192.168.50.136/ opened in default browser; initial deployment backend PID16702, following disabled. Both motor endpoint guards passed six offline origin cases each, with no hardware commands. Live no-internet Chromium test saved 106 frames per camera, zero dropped records/errors/external requests, four idle robot sources. Source commit b67ecde, not pushed. Evidence: agents/.scratchpad/port80-result.json.

## Headset identity and recording evidence
Operator reports Safari on Vision Pro appears as “MacIntel”, cannot see a VR button, and cannot tell what Start recording captures. They request a headset icon, a preview of actual headset footage if available, and removal of the Robot Controls decorative arrow. Never infer Vision Pro from MacIntel: offer a persistent explicit device-type selection, mark its provenance in recorded metadata, and preserve the raw platform field only as diagnostics. Keep a visible VR control with a concise disabled reason on HTTP; never imply that the overall recording indicator means headset capture. Show actual source counts/upload acknowledgement and actual XR frame counts separately. Preview only a real permitted browser video stream; passthrough is unavailable through the current HTTP/WebXR implementation. Preserve direct offline HTTP, no trust installation, no external services, no motor commands; the operator subsequently requested a backend restart to deploy intranet controls.

## Trusted intranet and compact recording status
Operator: “Next time you add something I don’t ask for, think to yourself, does it make it less capable? If the answer is yes, never do it.” They control every intranet device and request removal of arbitrary unrequested restrictions. AGENTS.md records this general rule. Both motor routes accept any client using the served dashboard origin, over HTTP or HTTPS. Keep the single motor owner and existing controller/fault/heartbeat/trajectory checks. Bind to all interfaces by default. Show a tiny recording indicator with elapsed footage and camera/source counts; minimize text. Operator requests deployment and restart within ten minutes, followed by chat then one or two spoken English sentences.

Recording status publishes camera_frames during capture after frames are encoded; the compact indicator can count actual saved camera streams and footage. Counts are copied under the existing metadata lock.

Intranet deployment verified 2026-11-01 19:24 Eastern at http://192.168.50.136/. Sole backend41840; four idle/no-error arms, four camera streams approximately30fps. Evidence agents/.scratchpad/intranet-result.json and headset-preview-check.mjs. Compact status includes elapsed time, number of encoded camera streams, summed camera-video seconds, records, uploaded browser megabytes when present, and locally observed XR frame count. XR frames are observations, not confirmation of disk persistence. Device types are explicit selections; raw platform remains metadata only. Preview uses the actual permitted MediaStream. No physical Vision Pro validation.


## October-stable and isolated telemetry experiment
Operator requests permanent October-stable tag for restored d75449d, then one-at-a-time experiments. First: offload sensor readings so they do not block controls; deploy, raise arms, speak within five minutes. Exact prior telemetry experiment moves copied sensor processing/FK/display/recording to a worker. SDK getters retain sole-owner serialization per vendor contract; no parallel driver access. Retain baseline puppet.py byte-for-byte (50 Hz plus work, 60 ms interpolation), presets, UI, dependencies and all motion checks. Apply only telemetry.py and server worker lifecycle/publication hunks from eef6cbc, excluding damping API. This is processing offload, not fully asynchronous SDK reads. Tag must never be moved.

Experiment deployed as 855e0c8: only server.py and telemetry.py change product behavior (+208 net backend lines). All original motion code byte-identical to October-stable. All four authorized Up operations completed; two fresh checks confirm idle/no errors, maximum target error 0.013959 rad within 0.03 rad, four cameras live. Software tests passed; following smoothness remains for operator comparison. This tests processing offload only, SDK read calls are not made asynchronous.

## Operator-approved safe telemetry baseline
Operator: “This works fine. Get to commit it and in the label put safe in the commit. This worked.” The deployed 855e0c8 telemetry experiment is approved after operator testing. Preserve October-stable unchanged.

## Isolated follower speed experiment
User requests up to three times current maximum speed, then all four Up and spoken readiness. Per-pair selector 1×/2×/3× is applied at next engagement; default3 for this experiment. Multiply baseline proximal0.5rad/s, wrist1.5rad/s, gripper0.06m/s by selected factor, capped at factory velocity_max. Keep50Hz loop,60ms horizon, feedback-anchored targets, telemetry worker and all guards unchanged. These are target-step caps, not a guarantee of threefold measured velocity or eliminated lag. No auto-following. Controls unavailable for speed edits during engagement/pending start; server snapshots report configured factor.

Speed experiment298e6a0 deployed with sole HTTP owner96948. Browser1×/2×/3× routing, API finite/bounds validation, both mock owners and original lifecycle passed. Actual dashboard bundle checked; both pairs default3. All four Up completed and two fresh endpoint checks passed: max error0.013959rad<0.03rad, idle/no errors, four live cameras. No physical following trial conducted by assistant; operator comparison remains. Safe checkpointd36abd4 and October-stable tag remain recoverable. Target caps do not promise actual3× physical motion.

## Bounded target steps after delayed updates
Operator requests: commit current state, make a simple fix with minimal product lines, then explain the fault and fix out loud in simple technical English. Checkpoint441f77e preserves the fault evidence. Cap the elapsed time used by limited_target at one nominal loop period (1/50s), retaining the separate100ms missed-deadline rejection. This prevents a delayed accepted update (up to100ms) multiplying the requested jump while interpolation remains60ms. Retain3× selection, factory limits, measured-feedback checks, owner and stop handling. This corrects a demonstrated target-step amplification; it does not establish the cause of the reported physical overspeed. No automatic fault clear or following. Offline regression must compare20/40/80/100ms steps on both signs and all7 joints at all3 factors; >100ms remains rejected. Physical validation remains pending.

## Explicit controller reset — current request
User: “Aight. Do it.” and “WE need a clear error button on the top.” Add a top-level Clear error button that displays the exact failed-pair error for confirmation, then calls the existing sole-owner reconnect with explicit clear_error=True. Ordinary startup/reconnect keep False. Installed v1.8.8 public configure(model,end_effector,ip,clear_error,timeout) is the supported interface (not a standalone public clear_error method). Reject reset while an owner is alive or preset/following active; never create overlapping drivers. Fresh owner verifies No error and seven idle modes. No automatic following or preset on reset. The user has authorized this instance of right-pair recovery; then finish the outstanding right Up request through bounded presets. Preserve limits, heartbeat and cancellation. Deploy the tested one-line delayed-step cap alongside this recovery change; do not reapply archived experiments.

Reset delivery: commit4022c5c is deployed with step-cap dce9d69. Right-pair explicit reset succeeded without power cycling. Both right Up moves completed; two fresh checks confirmed all four Up, seven idle modes, no errors, maximum joint error0.01396rad and heights0.85309–0.85327m. Following remains off. Current HTTP owner PID26095, log agents/.scratchpad/logs/clear-error-server.log; HTTPS proxy unchanged. Reset restores readiness; it does not prove the earlier following overspeed cause is fixed.

## Latest recording analysis request
User requests Sol subagents to analyze the latest full recording, identify the task at three minutes, give preliminary findings at five minutes and a synthesis at ten minutes. Save a named analysis under agents/.scratchpad/session-analysis/, with snapshots and evidence to inform a future task rulebook. At most three spoken notifications. No autonomous robot attempt until subsequent explicit go-ahead. Ordinary non-extreme contact is expected and needed; assess its observed effect rather than treating contact alone as failure. Analysis source: data/recordings/2026-11-02_19-00-04_-0500_2f817958. Provisional session name: Yellow nut-and-bolt assembly practice.

## Authorized follower-only assembly attempt
The user confirmed nut-and-bolt assembly and gave go-ahead. Compatible black nuts and bolts are now available with yellow parts; choose whichever pair is easiest and use/move the corner support as useful. Use only followers for manipulation, not leaders. Preserve existing exclusive SDK ownership and bounded trajectories, fault/speed/heartbeat/cancel checks. Need a follower-only waypoint intent through existing owners because current APIs expose only teleoperation and Up/Rest. First implement and test that small extension without hardware, then inspect fresh views and perform observed stages. Do not replay old trajectories blindly. Completion means visible thread engagement/advance and retained assembly; no claim of full seating without evidence.

### Autonomous assembly trial execution
User requests follower-only nut-and-bolt assembly with movement within ten minutes, one sentence of at most ten words before each move. Existing owner waypoint extension passed 35 offline tests. Deploy while recording and motion inactive, then start and verify recording before commands. Leaders remain untouched. Local geometry is uncalibrated: use inspected elevated approaches and incremental visual feedback, not blind recorded trajectories. Test-area manifest, chronology and indexed lessons record all outcomes including failures and assistance.

### Fine waypoint holding — implementation in progress
The autonomous transfer exposed repeated reached-to-idle downward motion, including about 67mm after a left gripper-only close. The close reached 18mm without a stopped-short result; left retention was not established. Preserve the right grasp. Add optional waypoint hold_at_end (default false) with existing position mode and heartbeat; only explicit same-client ordered next commands may advance from holding. Validate each target against fresh feedback, nominal bounds, velocity-derived duration and existing faults/cancellation/deadlines. Stop or heartbeat loss still enters idle. Up/Rest remain unchanged. A bounded review runner logs targets, reached/held feedback and all camera views; no autonomous queued sequence. Holding behavior needs offline verification and subsequent observed hardware validation before relying on it.

Pose learning is active under agents/.scratchpad/autonomous-assembly/pose-learning/. A local image response fit predicted one held-out correction within3.75px, but another extrapolation missed26px; fixed-mount focal calibration missed14–20px on held-out views. Use the local differential model only near measured poses. Pixel centering does not establish axial enclosure. Do not attribute idle settling to incorrect link lengths.

User canceled autonomous assembly because progress was too slow. Hold runner and pose logger stopped. All four Up verified against two fresh idle/no-error samples; cameras live. Recording 2026-11-02_20-08-37_-0500_2dad4370 stopped and robot/camera capture finalized with 0 dropped records. Assembly not completed; preserve evidence, no further trial authorized.

User requested all four saved Rest poses and a commit of current work within five minutes. Execute sequentially through existing owner with heartbeat and endpoint verification; preserve canceled assembly evidence.

Rest shutdown: stopped both active puppet pairs, then all four existing Rest presets reported reached and stopped/idle. Subsequent independent verification was blocked by all-four Telemetry stale (approximately25s old), so no fresh error-free claim. Last feedback fits saved Rest poses. No reset/reconnect attempted. Current work and trial evidence committed; derived viewer MP4 cache excluded.
