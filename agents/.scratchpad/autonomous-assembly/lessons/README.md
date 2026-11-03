# Assembly lessons

Searchable evidence from the complete 696-second recording, not an autonomous-success claim. Paths are relative to the Git root; times are seconds from session monotonic start. New trials must append observations, including misses and assistance. Keep hypotheses separate from observed facts.

## Index

| ID | Topic | Main finding |
|---|---|---|
| L001 | human-assistance, thread-start | A human hand directly steadies the mating area around 345 s; nut placement over the shaft follows. Robot-only thread starting is not demonstrated. |
| L002 | release, drop | Fixed-camera review confirms freefall near 674.2 s, airborne 674.3–674.6 s, then bounce; release intent unknown. |
| L003 | grasp, contact | Long leader-closed/follower-open aperture plateaus occur: left 84.82–106.47 s about 11.44 mm; 144.16–174.93 s about 6.43 mm; 206.65–265.77 s about 6.95 mm; 274.98–331.95 s about 12.23 mm. |
| L004 | regrip, rotation | Left roll changes about 80.1° at 255 s to 179.4° at 260 s then −14.9° at 265 s with grip plateaus unchanged; it opens near 270 s and regrips near 275 s. Right turns during 350–360 s, then opens near 365 s. |
| L005 | tracking, lag | Recorded transient errors include left roll 1.409 rad (80.7°) at 263.809 s and elbow errors about 0.409 rad left/0.406 rad right. Whole-session best-fit elbow delays are 145/235 ms; telemetry intervals are about 64 ms. |
| L006 | calibration, perception | The recording has no calibrated common camera/robot frame or calibrated table plane. Wrist views move with the arms; apparent scene rotation alone does not establish slip. |
| L007 | success-criteria, thread-engagement | Joined-looking parts are visible at 420 s; the bolt tip appears in the nut bore at 600/650 s. Samples support engagement, but do not establish pitch-correct axial advance or full seating. |
| L008 | force, contact | SDK gripper effort often plateaus near −83.493 N; reported peaks are 101.21/110.97 N. These are SDK estimates with no independent contact-force calibration. |
| L009 | wobble, tracking | Left follower yaw moves +0.0765→−0.0090→+0.0429 rad while leader yaw varies less than 0.0008 rad: about 4.90° excursion with reversals. |

| L010 | factory-bounds, gripper | 0.04 m rejected; 0.039 m reached with unchanged limits. |
| L011 | idle-transition, pose-shift | Reached target shifts about 6 cm at idle; use fresh settled feedback before approaching. |

| L012 | gripper, idle-transition, image-jacobian | Gripper-only endpoint moved 0.20 mm, then idle dropped about 66.5 mm and rotated 10.06°; refit image corrections after orientation changes. |
| L013 | acquisition, nut, part-identity | Original acquisition frames identify the retained lower yellow part as a nut; it turns edge-on in the jaws, then lifts while the other nut and both bolts remain on the table. |

| L014 | hold, position, drift | Settled left hold drift0.203mm over22.25s; first30s sample1.31mm differs from settled interval. |

## Search and add

Run from the Git root:

```sh
rg -n 'L001|human-assistance|thread-start' agents/.scratchpad/autonomous-assembly/lessons/lessons.jsonl
rg -n 'grasp|regrip|tracking|calibration|drop' agents/.scratchpad/autonomous-assembly/lessons/lessons.jsonl
```

One JSON object per line. IDs are stable: append the next unused L number, never renumber or reuse one. Each lesson records tags, factual observation, relative evidence paths and session time, assisted status, separate hypothesis, confidence, next test and applicability. Use null time when only session-wide evidence exists. `session-assisted` means the recording contains intervention; it does not attribute assistance to each specific event. `confirmed` identifies direct assistance relevant to the observation; `unknown` means event-level assistance is unresolved. Confidence applies to the observation, not the hypothesis.

Before marking success, require visible thread engagement and advance plus retained assembly. Full seating needs its own evidence. A telemetry aperture plateau, apparent coaxial alignment, or disappearance from wrist views alone is insufficient.

## Maintenance checklist

- [x] Seed recording-derived lessons and evidence.
- [x] Update L002 with reported dense fixed-camera freefall finding; release intent remains unknown.
- [ ] Append each new follower-only trial result as evidence arrives.
