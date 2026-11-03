"""Query. Print reached right poses and tool axes from recorded chronology."""
import json
from pathlib import Path
for index,line in enumerate(Path('agents/.scratchpad/autonomous-assembly/chronology.jsonl').read_text().splitlines(),1):
    row=json.loads(line)
    if row.get('role')=='follower_right' and row['event']=='end':
        arm=row.get('after',{})
        print(index,row['time_ns'],row.get('preset',{}).get('target_positions'),arm.get('tool'))
