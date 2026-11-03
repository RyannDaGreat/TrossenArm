# Independent visual assessment

Offline evidence only. No hardware or server action. Side cameras sampled across the full 696-second session at 30-second intervals, with full-resolution checks at 150, 220, 420, 460, 500, 560, 600, 650, 680 and 695 seconds. These are wrist-mounted views; changing scene orientation is camera motion, not proof of object slip.

## Task identification

The yellow objects are a large threaded bolt and a separate hex nut. This is not a spool handoff. Strongest inferred objective: grasp the two parts, align the nut with the bolt tip, engage the threads, and turn one relative to the other to assemble them. Direction is supported by separate parts early and an engaged assembly later. Full tightening, disassembly after assembly, or a prescribed final location cannot be established from these snapshots alone.

- 60–330 s: left view shows bolt shank and fixed head; right view shows a hex nut with an open bore.
- 180–240 s: a human hand intervenes near the object. Do not score the whole recording as an autonomous run.
- 330–360 s: opposing gripper approaches the bolt; at 360 s the nut is coaxial over the threaded tip.
- 420 s: clearly visible joined-looking nut and bolt, one gripper on each hex end, threaded shank between them. Meaningful object contact occurs here; close approach is part of the task.
- 480–650 s: repeated reorientation/regrasp-looking changes while the object remains between the two grippers in sampled frames. At 600/650 s the bolt tip appears to occupy the outward nut bore; this supports thread engagement, but does not establish pitch-correct axial progress or complete seating.
- 680–695 s: both side cameras show empty jaws/scene, without the yellow assembly. Final success versus placement/drop requires the fixed-camera continuity check; disappearance alone is not proof of a drop.

## Candidate rulebook

1. Permit normal finger–object contact, nut–bolt contact, and close opposing-gripper operation required for assembly. Do not call all contact a failure.
2. Establish a stable grasp on each distinct part before mating; preserve a visible view of the bore and bolt tip while aligning.
3. Advance only after the nut and bolt axes appear aligned in more than one view. Image alignment is qualitative; the cameras are not metric calibration.
4. Hold the bolt head stable and turn the nut in short observed increments. Regrasp when useful, retaining support from at least one verified grasp.
5. Check actual axial advance per turn. Relative rotation without axial progress can mean slip, missed engagement, or cross-threading; pause and inspect rather than adding force blindly.
6. Separate task failure (missed grasp, lost part, no thread engagement, crossed/jammed thread, unintended release) from successful ordinary contact. Motor telemetry alone cannot establish external contact force or correct engagement.
7. Before release, show that the joined parts remain together while one gripper opens; verify a controlled placement if that is part of the intended goal.

## Observable success criteria and next attempt

Candidate success: both parts acquired, nut visibly starts on bolt, at least one observed turn produces axial advance, assembly stays connected under single-gripper support, and any release ends at a known visible location. Full nut seating is an additional criterion only if requested. Track interventions and drops separately.

Next attempt proposal only: start from visible separate parts; use a stable bolt-head grasp, align the nut bore, make a small starting turn, inspect axial progress, then repeat observed turn/regrasp steps. Record fixed and wrist views continuously. Do not reproduce recorded joint paths blindly because the starting state, object pose and physical clearance may differ.

## Speech evidence

Browser event files contain 715 clock-sync events, 2 metadata events and 2 stop events. Both metadata entries report `media_tracks: []`. No transcript, instruction event, microphone recording or spoken goal was found. Do not invent audio content.

## Initial speech draft review

Withdraw the spool/handoff draft. A supported replacement is: “The recording shows the two grippers handling a yellow nut and bolt. It looks like the goal is to line them up and screw them together. I am checking the thread engagement and the final release before proposing the next attempt.”

## Dense follow-up and blockers

Five-second paired side-camera samples saved as `dense-325-391.jpg` and `dense-590-681.jpg` refine the key sequence:

- 325–335 s: separate bolt and open nut. 340 s: nut approaches above bolt tip. 345 s: a human hand directly holds/steadies the shaft/nut area. 350–365 s: nut is fitted over the shaft. This is positive evidence for assembly direction, and direct human assistance at initial engagement; it does not prove robot-only thread starting.
- 590–670 s: joined parts remain held during repeated opposing-jaw contact and reorientation. 675 s: jaws are open/empty and the yellow object appears on the tabletop in the left frame. The fixed-camera sequence is needed to distinguish controlled deposit from an unintended release.

Perception blockers for autonomous replay: no calibrated common coordinate frame; wrist cameras rotate with motion; thread interface is often occluded by jaws; bolt pitch and object pose have not been measured; no direct thread-engagement or external-contact-force signal is established; final release intent is unknown; the demonstrated first engagement includes human assistance. These are missing observations/capabilities to resolve, not arbitrary bans on ordinary contact. A blind joint replay cannot compensate for them.
