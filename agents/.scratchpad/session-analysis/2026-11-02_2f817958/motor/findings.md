# Saved motor telemetry analysis

Analyzed entire `data/recordings/2026-11-02_19-00-04_-0500_2f817958`, read only. Times below are seconds from session monotonic start. No live connection, motor command, or server change.

- Duration696.263s;43,281 robot samples: leader/follower left10829/10828, right10812/10812. Typical interval63.7–64.1ms;99th percentile76.6–76.9ms; largest98–108ms. This is published telemetry, not motor controller sampling or control-loop timing.
- Every recorded sample is ready=true,error=null. Modes never change: all seven leader joints external_effort, all seven follower joints position. No recorded fault/seizure/disengagement. Last6seconds approximately stationary, but modes still active. Saved recording alone cannot certify present robot state.
- session.json explicitly records BOTH pairs engaged at3×, unlimited, absolute seven-joint copying at start. No subsequent control-state snapshots/commands in records.jsonl; browser events are metadata/clock sync, not a full control audit. control_timing={} throughout. Do not claim proof3× unchanged over whole session.
- Current source `web/source/backend/puppet.py` uses50Hz loop,60ms target horizon, feedback-anchored target and min(dt,20ms) increments. Baseline0.5rad/s first3 joints,1.5rad/s wrist3,0.06m/s gripper;3× requests1.5/4.5rad/s and0.18m/s before factory caps. These are target-step settings, NOT measured speed guarantees. Saved session lacks exact effective factory speed caps and command trajectory history.

## Activity and contact candidates

Both pairs move through most of0–690s. Left has larger arm exploration in0–300s, gentler arm activity thereafter with repeated gripper actions; right continues broad arm activity especially330–630s. Both nearly still690–696s. Contact labels below are hypotheses requiring video association; aperture mismatch and effort alone cannot identify object/pick success.

Left: leader near closed while follower remains open and nearly still:84.82–106.47s≈11.44mm;144.16–174.93s≈6.43mm;206.65–265.77s≈6.95mm;274.98–331.95s≈12.23mm;347.69–368.16s≈6.09mm;415.98–443.00s≈11.34mm;584.45–629.37s≈11.23mm;641.68–672.98s≈11.17mm. Right:212.71–294.77s≈10.84mm;299.25–361.19s≈10.75mm. These long mismatches strongly differ from ordinary ~0.1s free-motion lag and are consistent with blocked closing/object contact.

Many plateaus show SDK gripper external_efforts≈−83.493N almost constant. Do NOT interpret as independently calibrated object force; controller effort limiting, compensation, or estimator saturation may contribute. Peak magnitudes left101.21N/right110.97N are SDK estimates, not validated contact-force measurements.

Potential object-release/change windows: left368.16–369.38s (6mm plateau ends, aperture reaches<3mm then>8mm),403.16–404.47s,550.54–552.62s,629.37–630.62s,672.98–674.72s; right550.40–551.71s,560.45–561.45s,610.86–612.63s,622.26–623.08s. A collapse below3mm followed by reopening is evidence of finger motion, not proof of release. Full event lists in detail.json.

## Tracking and wobble

Leader positions interpolated to follower host-capture timestamps. Delay estimates fit each moving joint over whole recording, grid5ms; actual sample interval≈64ms and device acquisition timestamps unavailable, so precision is limited and estimates include mechanical response/load.

Best-fit delay: base45ms both; shoulder70ms left/55ms right; elbow145ms left/235ms right; wrist pitch60/45ms; yaw60/60ms; roll140/95ms; gripper90/75ms. Contact corrupts a global gripper delay estimate.

Important large transient tracking errors:
- Left roll263.809s:1.409rad≈80.7°. Real delayed following, not angle-wrap artifact: leader moves from≈+3.15rad to−0.26rad262.8–264.9s; follower descends more slowly and catches by264.9s.
- Left elbow260.729s:0.409rad≈23.4°; right elbow293.002s:0.406rad≈23.3°. Right elbow leader2.12→0.91rad292.2–294.6s, follower trails and catches by294.6s.
- Right wrist pitch198.034s:0.475rad≈27.2°; source of deviation cannot be established from recordings alone.

Observed follower wrist-yaw excursions with nearly fixed leader:
- Left312.060–312.937s: leader−1.4418rad constant, follower−1.4548→−1.4033→−1.4277rad.≈0.0515rad(2.95°) excursion/reversal.
- Left550.043–550.992s: leader≈−0.055rad varies<0.0004rad; follower−0.033→−0.0963→−0.0608rad.≈0.0633rad(3.63°) excursion, near gripper collapse550.74s.
- Left622.018–622.944s: leader≈0.0465rad varies<0.0008rad; follower+0.0765→−0.0090→+0.0429rad.≈0.0855rad(4.90°) excursion with subsequent reversals. This supports visible wobble/transient motion that is not copied leader yaw. It does NOT establish software timing as the cause; loading/contact/controller dynamics remain possible.

Peak recorded follower velocities: left first6 joints[1.653,2.210,0.842,2.689,3.172,2.440]rad/s;right[1.946,1.692,1.038,2.220,2.132,2.821]rad/s. Gripper peaks0.08365/0.08699m/s. Measured base/shoulder peaks can exceed1.5rad/s target-step request rate; distinct quantities, no recorded fault. No exact factory caps in recording to certify threshold margin.

Final paired discrepancies≤0.000382rad per arm joint; gripper difference≈0.000086mm left/0.00676mm right. This is settled final agreement, not continuous accuracy.

Artifacts: summary.json whole-record statistics/activity30s bins;detail.json per-joint tracking/contact candidates/closure-reopen events;arrays.npz full loaded motor arrays;analyze.py/detail.py/probe.py/wobble.py reproducible offline analysis. No plots or hardware polling used.

## Threaded-bolt task correlation

Parent visual analysis identifies yellow threaded bolt and hex nut/head. Telemetry supports alternating holding, turning and regripping:
-255s left roll80.1°/grip6.95mm;right22.0°/10.84mm. Left turns to179.4°260s then−14.9°265s, both grip plateaus unchanged, right roll22.1°. Left opens19.93mm270s and regrips12.23mm275s;right holds10.84mm.
-Right briefly opens around295s (leader9.17mm), closes by299s≈10.75mm;left holds12.23mm.
-350–360s left holds roll≈−47°/grip6.09mm;right turns−28.9°350s→135.9°355s→172.8°360s while grip10.2–10.7mm. Right opens365s12.26mm;both open370s≈19.2/16.7mm.
These are consistent with alternating grip-turn-release-regrip for a screw task. Encoder sign alone cannot identify tightening versus loosening, prove relative thread rotation, or measure thread travel. Roll trajectories have reversals; do not characterize as a monotonic one-direction screw cycle. See roll_probe.py for5s samples180–370s.

Analysis issue: scratch script originally named threading.py shadowed Python standard-library threading, causing `AttributeError: partially initialized module 'zipfile' has no attribute 'ZipFile'`. Renamed roll_probe.py and reran successfully. No product files changed.
