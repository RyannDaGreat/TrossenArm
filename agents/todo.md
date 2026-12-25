| # | Item | Product LOC | Deadline | Status |
|---|---|---:|---|---|
| 7 | Headset identity and recording indicator | +18 | Completed19:24EST, within8minutes | 906dedf; live recording/preview/mobile passed; review pending |
| 8 | Intranet controls and arrow | −4 | Completed19:24EST | 1a21d16,1b32f0d; restarted, no push; review pending |

# REVIEW CHECKLIST — raw recording sessions
| # | Item | Product LOC | Deadline (Eastern) | Status |
|---|---|---|---|---|
| 1 | Backend recording and HTTPS | +398 backend/tools | 6:30 PM target | Integrated; live recording tested; zero-loss TLS retest passed; not pushed; review pending |
| 2 | Browser capture and controls | +239 frontend | 6:30 PM target | Integrated, build and two-browser tests passed; Safari/XR mocks passed; not pushed; review pending |
| 3 | Robot sensor inventory | +64 backend | 6:30 PM target | All public output fields recorded; SDK limits documented; not pushed; review pending |
| 4 | Deployment and handoff | 0 | 6:37 PM | Initial recording implementation verified at 6:36 PM; review pending |
| 5 | Offline HTTP and concise interface | 0 net frontend/config | This turn — completed 7:06 PM | 84360d4; LAN recording passed, zero external requests/drops/errors; not pushed; review pending |

- [x] Integrate recorder and run HTTP live test: four real cameras/four robot sources, browser synthetic media, zero dropped records.
- [x] Deploy HTTPS and validate certificates and media decoding.
- [x] Final loss check passed; chat/audio handoff prepared.

# TODO — current session

- [x] Replace bent poses with model-derived maximum upward reach within unchanged limits; both reached approximately 0.85345 m.
- [x] Complete left staged and right continuous eight-second lift, verify final idle/no error, restore dashboard.
- [x] Identify duck-based cardinal directions: north=wall/top of fixed image; east=right; south=camera/front; west=left.
- [x] Align both bases approximately north using stock camera geometry and north wall; zero both tool rolls. Both continuous turns completed, wrist images level, final idle/no error.
- [x] Integrate illustrated left/right arm-up presets and offline tests.
- [x] Restore updated browser and verify four live feeds at 29.996–30.096 drawn fps. UI motion path is offline-tested, not physically validated.

- [x] Make local vendor documentation and learned hardware-limit facts easy to find offline: manifest now has a near-top source index and verified command-bound/feedback-tolerance distinction.

- [x] Discover and verify all four cameras on the new computer: about 30 fps each, fresh images inspected.
- [x] Restore robot connectivity, start the web UI, verify it, and open the browser. Restarted after stages as the sole hardware owner; following disabled.
- [x] Record small gripper motion after checking the current views: two verified 2 mm cycles, wrist/top MP4s, all joints idle/no error afterward.
- [x] Raise right follower through four visually checked stages; skyward tool at 0.7113 m, final idle/no error.
- [x] Raise left follower at 8/3 seconds per stage (three times faster trajectory timing); all four stages verified, skyward tool at 0.7151 m, final idle/no error. Factory limits unchanged.
- [x] Verify recordings and right-follower pose; send Marvin's Yankee Doodle message via shine_rut (server accepted). Second arm explicitly reported as still idle.

# Previous laptop shutdown checkpoint

## Shutdown

- [x] Stop the web server, all camera/robot owners, and monitoring jobs; verify port 28347 has no listener.
- [x] Record current state, failures, and remaining work. No delegates remain running.
- [x] Final controller/API/FK offline checks passed; save source, motion experiments, and shutdown documentation as separate commits and verify the working tree.
- [ ] On the next session, reconnect and inspect hardware before explicitly starting the server. Never auto-enable following.

## Next priority: reliable left-pair puppeteering

- [x] Research vendor support and preserve one SDK owner for leader-left `.3` and follower-left `.5`.
- [x] Add themed control modal, workspace acknowledgement, hands-free on/off toggle, heartbeat/session guards, and Stop button.
- [x] Fix stop/rearm races, late-write checks, failed-driver reuse, peer stop ordering, and uncertain-stop reporting; pass mocked regressions and API tests.
- [x] Replace unexplained range faults with per-joint clamping and exact boundary diagnostics; retain factory limits.
- [x] Observe real user-driven follower movement, then a measured-velocity guard stop. Both left arms ended idle.
- [ ] Live-test the final 60 ms interpolated-target change and numeric speed diagnostics. This adjustment is NOT yet physically verified; do not widen the guard just to force completion.
- [x] Complete real user-driven seven-joint copying; see absolute-observation.json and current manifest results.

## Delivered

- [x] Portable Git dump, root pyproject/lock, uv-run-only environment, ignored caches/media/logs/generated builds.
- [x] Reach all four robots; current Ethernet is AX88179A/en8, 192.168.1.100/24.
- [x] Discover all four D405 cameras, inspect views, display montage, and provide a portable camera library.
- [x] Record and visually verify 12 small gripper cycles, reveal replay, speak and notify.
- [x] Record four full gripper cycles for about one minute; verify all telemetry endpoints and idle/no-error finish.
- [x] Raise right follower through four visually checked stages; verify sky-facing gripper and final idle state.
- [x] Build exact `web/run-the-server.sh` + `web/source/` layout, four live feeds near 30 fps each, and real joint/FK geometry for all arms.
- [x] Test dashboard and control UI with Puppeteer; open viewer and send speech plus phone notifications.
- [x] Complete read-only camera performance, scene inventory, kinematics, leader, teleoperation, model-asset, and controller-safety investigations.

## Remaining requested work

- [ ] Final VLM/Finder replay delivery for the separate full-stroke video `gripper-full-stroke-20261028-212658.mp4`.
- [x] Leader L-pose request superseded by completed tall follower-pose copies on both leaders.
- [ ] Optional actual robot-model rendering and wireframe/model toggle. Official asset research is complete; rendering is not implemented.
- [ ] Calibrated environment mapping or safe 360° scan. Only a static four-view inventory exists; no blind arm sweep.
- [ ] Long-duration streaming soak and real Windows/Linux camera verification.

## Current request — leader pose copies
- [x] Read current leader/follower joints and validate follower targets against leader nominal limits.
- [x] User explicitly confirmed leader movement paths clear and instructed motion; existing cameras do not show leaders.
- [x] Verify actual leader feedback tolerances, copy each follower pose with single control owner, and verify final idle/no error.
- [x] Save four operator reference photographs and standing leader-clearance assumption in the manifest.
- [x] Restore dashboard and report completion.
- [x] Restore/open dashboard after leader copies; verify four live cameras and four idle arms.

## Four-arm preset controls
- [x] Add leader-up controls using existing SDK owners.
- [x] Put all position presets in a collapsed accordion; verify browser and owner routing offline.

- [x] Absolute seven-joint following, upright alignment gate, normalized/open Up, offline and live verification.
- [x] Optional stopwatch unlimited mode and recoverable moving-start rejection; dashboard restarted ready.
- [x] Send final phone/audio completion.

- [x] Implement right-pair puppeteering, side selector, shared seven-joint/timer behavior; verify mocked owner/API/browser and real connections.
- [ ] Operator-driven right-pair copying trial (software and connections verified; no automatic following).

- [x] Replace puppet dropdown with two visible illustrated cards; verified both routes, stopwatch, stopping and mobile layout.
- [x] State chevrons on both sections; puppet initially expanded.
- [ ] Show actual right-pair engagement rejection instead of the secondary heartbeat error; verify via intercepted browser requests.
- [x] Vite43179 serves frontend and proxies cameras/API to backend28347.
- [x] Independent puppet pairs and per-arm Up controllers; concurrent mocked owner tests passed.
- [x] Independent UI sessions and per-arm progress; isolated browser validation passed; source staged outside live Vite tree.
- [x] User authorized one restart after upright reset; all four reset/verified, updated controller and canonical UI deployed.

- [ ] Restart server after operator power-cycled right arms; verify fresh connections without motion.
- [ ] Establish vendor and intended resting poses before implementing illustrated Rest controls; background investigation active.
- [x] Power-cycle recovery restart complete: PID62919, all four arms fresh/idle/noerror, four cameras fresh. Rest-pose definition remains under investigation.
- [x] Fix Up targets to align each pair's base encoder angles; fourteen preset tests and concurrent owner regressions passed.
- [ ] Deploy base-aligned Up after backend restart authorization; verify fresh ready state without automatic motion.

- [x] Execute updated Up on all four arms; verify idle/noerror and record operator confirmation that all four face north.
- [ ] Fix stale stop errors, recoverable timing stops, and explicit per-pair reconnect; test owner exclusivity and no automatic motion.

Session handoff: recovery code is saved and mock-tested; deploy/test next session. Rest controls await clarification of the intended pose. Services stopped at operator request.
## Direct offline HTTP and concise interface
- [x] Deploy HTTP without TLS; preserve sole motor owner and guards.
- [x] Remove recording-panel explanatory clutter and hide unsupported device capture controls.
- [x] Verify LAN page and recording start/stop, then open browser.

## Intranet deployment complete
- [x] Headset identity, preview and compact recording counters checked.
- [x] Intranet controls tested, server restarted and live recording checked.


## 38 — Isolated telemetry experiment
- [x] Tag d75449d October-stable.
- [x] Apply only telemetry processing worker, verify unchanged control code, test worker and lifecycle.
- [x] Restart, raise all four arms, verify endpoints; completion speech prepared.

## 39 — Follower speed experiment
- [x] Operator approved telemetry version as working; save a commit labelled safe.
- [x] Add independent 1×/2×/3× follower maximum speed choice, default 3× for this experiment, selected before engagement.
- [x] Verify caps and unchanged timing, deploy, raise all arms; spoken readiness prepared.
- [ ] Operator compare 1× versus 3× following; measured speed and smoothness not yet established.

## 40 — Right velocity fault after 3× trial
- [x] Inspect current status and vendor recovery interface without motion or fault clearing.
- [x] Ordinary reconnect failed; explicit controller reset subsequently succeeded.
- [ ] Diagnose actual velocity overshoot; 3× target-step cap is not a physical speed guarantee.

## 41 — Red controller LED and all arms Up
- [x] Vendor LED documentation: solid red means runtime error with brake-on; flashing red means startup error; green means healthy idle.
- [x] Ordinary reconnect failed; later explicit reset authorization recovered right pair and all four Up verified.
- [ ] Explain in chat and send requested short English speech.
- [x] Save pre-fix state441f77e, demonstrate delayed-step regression, apply one-line cap and pass offline tests.
- [x] Deploy speed-step cap dce9d69. Physical following comparison remains pending.
- [x] Right reconnect attempted without clearing errors; same controller fault persists, right Up unavailable.
- [x] Raise leader_left and follower_left; two fresh endpoint/idle/error checks pass.
- [x] Right pair recovered with explicitly authorized reset; both right Up moves completed and all four verified.

## 42 — Explicit error reset and top button
- [x] Implement and test top Clear error confirmation and explicit sole-owner reset; ordinary reconnect never clears errors.
- [x] Deploy, reset right pair as authorized, verify fresh idle/no-error feedback.
- [x] Complete outstanding right-arm Up; two fresh all-four endpoint/idle/no-error checks passed.

# Latest recording analysis — 2026-11-02 19:16 EST
- [ ] Identify task by three minutes; first spoken update.
- [ ] Review full video and motor data; five-minute findings.
- [ ] Save named ten-minute synthesis and candidate rulebook; final spoken readiness update.
- [ ] Wait for explicit go-ahead before any autonomous robot attempt.

# Authorized follower-only assembly
Session canceled by user because progress was too slow. Remaining assembly tasks below are canceled; preserve evidence and measured hold success. Root owns requested all-four Up and recording finalization.
- [ ] Save final analysis and rulebook.
- [x] Add/test follower-only bounded waypoint intent on existing owners.
- [ ] Inspect current objects and choose accessible pair.
- Canceled: pick, align, thread, and verify assembly with fresh views after each stage.

## Current autonomous attempt
- [x] User authorized follower-only motion; earlier wait-for-go superseded.
- [x] Review waypoint owner and pass 35 offline tests.
- [x] Seed searchable lessons and ranked test-area plan.
- [x] Deploy waypoint extension; start verified recording.
- Canceled: further visually guided grasp and nut-bolt assembly trials.
- [x] Right follower retained a yellow part through two observed lifts; original target nut remains on table.
- [x] Identify retained part as nut from original acquisition evidence (L013); subsequent mating attempt canceled.
- Canceled: further pose-learning during this assembly session; preserve recorded pose/view pairs and predictions.
- [x] Preserve pose/view pairs and fit local image response; held-out errors documented (3.75px local, 26px farther).
- [x] Implement and offline-test optional waypoint hold/next to avoid idle descent between fine actions: 11 hold, 35 waypoint, and 3 runner tests passed.
- [x] Load waypoint hold/next in the sole server and verify healthy recording under root ownership.
- [x] Add user-requested low-effort support agent for directed parallel assistance; notes and readiness review only.
- [x] Verify position holding physically; further assembly canceled by user.
- [x] Verify first held pose and held 25 mm retreat from fresh feedback: stage 0 drift below 0.15 mm over 38 s; stage 1 drift 0.203 mm over 22.25 s, no errors. Assembly remains incomplete.

- [x] User-requested four-arm Rest: all four presets reached; post-move telemetry became stale.
- [x] Save current implementation and trial evidence in local commit; no push.

## ChatGPT desktop app — 2026-12-24
- [x] Download official ChatGPT.dmg, verify notarization, install to /Applications (v1.2026.183).
- [x] Speak completion aloud.

# GUI launch and all-four Up — 2026-12-24
- [x] Start dashboard as sole hardware owner; verify four arms and cameras.
- [x] Inspect fresh views, then raise all four arms with the Up preset; verify idle/no error.
- [x] Open the web GUI and report its LAN address.
