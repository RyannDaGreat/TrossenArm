"""Command. Append the reviewed nut-acquisition evidence to the trial lessons."""

import json
from pathlib import Path

lesson_path = Path('agents/.scratchpad/autonomous-assembly/lessons/lessons.jsonl')
assert not any(json.loads(line)['id'] == 'L013' for line in lesson_path.read_text().splitlines())
lesson = {
    'id': 'L013',
    'source_session': '2026-11-02_19-28-31_-0500_86a1909a',
    'tags': ['acquisition', 'nut', 'part-identity', 'continuity'],
    'observation': 'The first right closure at the higher pose missed. The second closure acquired the lower neighboring yellow nut: its open threaded bore is visible before closing, it turns edge-on between the jaws, and it remains there during lift while the originally targeted nut and both yellow bolts remain on the table. Later edge-on views initially hid its identity; finalized acquisition footage resolves that uncertainty.',
    'evidence': [
        {'path': 'agents/.scratchpad/autonomous-assembly/pose-learning/closure-1--2s.jpg', 'video_frame_index': 21972, 'time_ns': 1793666443951395000},
        {'path': 'agents/.scratchpad/autonomous-assembly/pose-learning/closure-1-3s.jpg', 'video_frame_index': 22122, 'time_ns': 1793666448952502000},
        {'path': 'agents/.scratchpad/autonomous-assembly/pose-learning/closure-1-43s.jpg', 'video_frame_index': 23321, 'time_ns': 1793666488929485000},
    ],
    'assisted_status': 'no assistance reported',
    'hypothesis': 'A visible yellow bolt is the compatible second part; compatible thread diameter and pitch still require confirmation during mating.',
    'confidence': 'high for nut identity and acquisition continuity',
    'next_test': 'Choose a visible bolt and preserve nut retention while acquiring it. Verify enclosure and lift with cameras rather than aperture alone.',
    'applicability': 'Identify edge-on retained parts from acquisition continuity; handoff of this nut alone does not complete nut-bolt assembly.',
}
with lesson_path.open('a') as stream:
    stream.write(json.dumps(lesson, ensure_ascii=False, separators=(',', ':')) + '\n')
print(json.dumps(lesson, ensure_ascii=False, indent=2))
