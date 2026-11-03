# Follower-only nut-and-bolt assembly
Status: user canceled this assembly session because progress was too slow. No further assembly proposals or motions are authorized by this attempt. Root stopped the hold, is raising all four arms Up as newly requested, and will finalize recording. Those shutdown actions remain under root ownership until verified complete.

Historical objective: independently grasp compatible parts, align axes, engage threads, turn with verified advance, retain assembly and place it down. Assembly was not completed. Preserve chronology, recordings, pose-learning evidence and lessons, including successful measured position holds (L014). Ordinary contact is expected; reported faults, large unintended movement, lost grasp and absent progress are observations to investigate.

## Glossary
Waypoint: bounded seven-position target executed by existing exclusive motor owner. IK: numerical inverse kinematics using nominal arm geometry. Lesson index: searchable evidence and hypotheses in lessons/lessons.jsonl.

## Ranked trials
1. Inspect elevated follower approach, use small measured image-space corrections, descend to visible easiest part, close and test lift. Unknown table height requires visual incremental descent.
2. Hold bolt in one follower, acquire nut with other, align axes and turn in small steps. Use retained grasp during regrips. Historical human-assisted mating is not independent success.
3. If free-space alignment fails, use available corner support to stabilize bolt. Reinspect before moving support. Contact alone is not failure.
4. If no engagement or grasp, retract visibly, reorient and retry a different compatible pair. Do not infer threading from rotation alone.

Every operating trial is recorded; chronology.jsonl links moves, fresh images, actual endpoints and findings. Never claim calibration or complete seating without evidence. Source evidence: ../session-analysis/2026-11-02_2f817958/ and lessons/README.md. User permits pauses for analysis.

Current trial: the right follower holds a yellow nut, acquired without reported human assistance and retained across two observed lifts (nominal 4cm then 6cm; settled FK z −0.0159→0.0136→0.0639m). In finalized recording86a1909a, pose-learning/closure-1--2s.jpg (right frame21972,1793666443951395000ns) shows the lower neighboring nut's open threaded bore; pose-learning/closure-1-3s.jpg shows it turned edge-on between the jaws; pose-learning/closure-1-43s.jpg (frame23321,1793666488929485000ns) shows it lifted while the originally targeted open-bore nut and both yellow bolts remain on the table. The compatible second part is a bolt. Further retention evidence: first-retained-part.jpg, first-retained-status.json and chronology.jsonl. Gripper readback approximately0.00508m alone does not establish identity. Fresh pose and camera feedback remain necessary because transition to idle can change height and orientation. Acquisition history is preserved in lessonL013.

Pose learning: a dedicated agent maintains timestamped evidence and validated local predictions under pose-learning/. Separate nominal geometry, reached target, settled feedback and camera observations. Report prediction error and the tested region; do not infer link-length error from idle sag alone. Use this model to plan subsequent moves instead of discarding earlier observations.

## Source recording findings and working rules
The 696.263-second session 2026-11-02_19-00-04_-0500_2f817958 shows nut-and-bolt assembly practice. Separate parts at 325–335 seconds become engaged at 350–365 seconds, with human help at 343–346 seconds. Full seating and correct thread advance were not established. Fixed-camera images show free fall at 674.2 seconds and a bounce, not controlled placement; release intent is unknown. The 43,281 robot samples show no recorded fault or mode change. Large transient leader/follower differences and wrist motion with nearly stationary leaders remain unexplained. No microphone media was captured.

Evidence: ../session-analysis/2026-11-02_2f817958/motor/findings.md, independent/findings.md, visual/drop673.5.jpg and visual/assist340-366.jpg (visual paths relative to that session-analysis directory).

Working rules: verify retention by lifting and checking the part against a changing background; distinguish ordinary contact from lost grasp; identify both parts and their axes before mating; verify thread advance rather than counting wrist turns; retain one grasp during regrips; use settled feedback after every waypoint; do not compare coordinates from separate arm bases without registration; count human-assisted engagement separately from independent success; place the assembly onto a surface before opening. These are evidence-based trial rules, not proof of successful assembly.
