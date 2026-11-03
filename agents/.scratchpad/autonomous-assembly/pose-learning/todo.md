# Read-only pose learning

- [x] Preserve synchronized status and camera snapshots through the active trial.
- [x] Summarize commanded, reached, and settled FK with validated residuals.
- [x] Estimate a local image response for crosswise transfer, with tested region and uncertainty.
- [x] Assess stock camera geometry and identifiability of calibration.
- [x] Report measured findings to the motion owner and maintain incremental evidence.
- [x] Trace retained yellow part through acquisition and lift: nut; compatible second part is a bolt.

## Current measured evidence

- Trial canceled by user; logger66175 stopped cleanly with exit0. Stop sentinel `stop` remains. `capture.py` is read-only: 2-second status polls; snapshots on follower joint change ≥.008rad, gripper change ≥1mm, control-mode transition, or every30 seconds idle.
- Reached target FK errors ~.1–.3mm, but subsequent idle drop frequently50–110mm; same nominal pose can settle differently. Do not fit link lengths to idle sag.
- After left wrist roll about1.07rad: local settled XYZ→uv Jacobian, pixels/mm: `[[.72852,.63807,1.73272],[1.68394,-1.48736,.85635]]`. Tool+X mostly down/right; negativeZ left/up; negativeY left/down.
- Original two-probeYZ model missed a mixed correction by26.05px. After one X probe, held-out next correction predicted351.66,304.63 vs observed348.01,303.75 (3.75px). Files `local-image-model.json` and `approach-validation.json` preserve predictions before refits. RegionXYZ roughly[.414..436,−.099..−.071,.295..350]meters, fixed wrist roll, right-held yellow fixed; only one good latest held-out result, not global calibration.
- Pre-hold quantitative sample1793667401434433000: measuredXYZ[.435725,−.089694,.295415], yellowuv[348.01,303.75], area3186. Provisional grasp pixel355,310 remains uncalibrated.
- Constrained physical projection fit: stock mount+cx320cy240+fx=fy; first4views fit0.8–3.1px but3held-outs14.2–20.2px. Reject as precise calibration. Conditional fittedf362.26px/targetXYZ[.46478,−.07930,.27458] only a hypothesis, not established geometry. Nominal model suggests axial depth remains nonzero even with centered pixels.
- Tracker mistake: nearest-component approach selected small background nut after transient occlusion. Changed to largest component area1000–7000 in localROI, then visually checked. Transient no-candidate frames explicitly reported and excluded.
- Stock camera transform URDF is nominal. macOS RGB UVC records lack intrinsics/depth. ORB-SLAM3 requires camera calibration; monocular SLAM alone cannot establish metric scale or common robot-base registration. Primary references: https://github.com/UZ-SLAMLab/ORB_SLAM3/blob/master/README.md?plain=1 and https://docs.opencv.org/4.8.0/d9/d0c/group__calib3d.html . OpenCV hand-eye expects calibrated target-to-camera poses plus gripper-to-base poses; those target poses are not present here.

## Gripper closure evidence

- Left closure start1793667477882608000/end1793667482265147000 kept its six arm joints at measured start. ReachedXYZ differed from start by[−.021,+.077,−.182]mm; gripper.038998→.018006m without stopped-short contact flag. Left did not enclose yellow; right retained it.
- Reached→earlyidle shift[−2.690,−.247,−66.506]mm and10.06° orientation. Lateridle remains−64.88mmZ/9.64°. This invalidates the prior local image Jacobian. `gripper-transition.json` retains exact before/reached/earlyidle/lateridle values, and `gripper-transition-telemetry.json` retains530 nearby robot records.
- The logger originally triggered only on six arm joints, missing snapshots during a gripper-only closure. Added gripper and control-mode triggers, verified first new snapshot, and restarted only this read-only logger. Full original video/telemetry already retains closure.
- Analysis script initially assumed all chronology events have `time_ns`; a custom event did not. Corrected timestamp selection to `.get` for heterogeneous event types; rerun succeeded.

## Retained part and recording restart

- Current held silhouette alone hid the bore and shaft; classification was initially uncertain. After the motion owner finalized recording86a1909a, original acquisition frames established continuity: `closure-1--2s.jpg` (right frame21972,1793666443951395000ns) shows the lower yellow nut's open threaded bore; `closure-1-3s.jpg` shows it turned edge-on between jaws; `closure-1-43s.jpg` (frame23321,1793666488929485000ns) shows that same band lifted while the other open nut and both yellow bolts remain on table. Retained part is a nut, so the second assembly part must be a bolt. `identify_part.py` reproduces extraction from frame indices in records.jsonl.
- Active MP4 reads first failed with `moov atom not found`; no repair or stream extraction was needed. The normal decoder succeeded after authorized recording finalization.
- Logger72426 exited1 on expected `urllib.error.URLError: <urlopen error [Errno 61] Connection refused>` during the owner's backend restart. Confirmed exit before restarting one read-only logger66175; first new snapshot1793668117442851000. No motor or server action by this delegate.
- Persistent-hold stages3–5 formed a separate calibration region after restoring orientation: `hold-stage-alignment.json` records stage3→4 actualΔXYZ[19.856,−.198,−.108]mm and Δuv[15.837,23.189]px; stage4→5 actualΔXYZ[9.912,−9.746,.070]mm and Δuv[−4.642,35.746]px. Rotation changes <.055°. Inferred local Jxy approximately[[.80,1.29],[1.17,−2.48]]pixels/mm has no independent held-out validation. Stage5 target365.08,310.71; left enclosure was not confirmed.
- Stage6 +X5/−Z5mm prediction was sent before inspection: uv~360.4,312.3, combining fresh X with older unvalidated Z slope. User canceled before quantitative validation. Do not claim it passed. Last automatic snapshot1793668546605719000 captured subsequent idle release; it is not the held stage6 endpoint.
