"""Command. Run one reviewed follower waypoint through the existing HTTP owner."""
import json
import time
import urllib.request
import urllib.error
from pathlib import Path
ROOT=Path('agents/.scratchpad/autonomous-assembly')
BASE='http://127.0.0.1'
CLIENT='assembly-'+str(time.time_ns())
seq=0

def get(endpoint):
    """Query. Return JSON from the local owner; endpoint is an API path."""
    with urllib.request.urlopen(BASE+'/api/'+endpoint,timeout=3) as response:
        return json.load(response)

def post(endpoint, data):
    """Command. Submit JSON to the local owner and return its response."""
    request=urllib.request.Request(BASE+'/api/'+endpoint,data=json.dumps(data).encode(),headers={'Origin':BASE,'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=3) as response:
        return json.load(response)

def command(action, **kwargs):
    """Command. Send sequenced preset action, returning owner state."""
    global seq
    seq+=1
    return post('presets',dict(action=action,client=CLIENT,sequence=seq,role=role,**kwargs))

def log(event, **data):
    """Command. Append timestamped trial evidence and print it."""
    entry={'time_ns':time.time_ns(),'event':event,**data}
    with (ROOT/'chronology.jsonl').open('a') as file:
        file.write(json.dumps(entry)+'\n')
    print(json.dumps(entry),flush=True)

move=json.loads((ROOT/'next-move.json').read_text())
role=move.pop('role')
assert role in ('follower_left','follower_right')
before=get('status')
assert not before['puppet']['active'] and not before['puppet_right']['active']
assert all(a['ready'] and not a['error'] and a['modes']==['idle']*7 and before['now']-a['at']<.2 for a in before['arms'].values())
recording=get('recording/status')
assert recording['active'], 'Recording must be active before movement'
assert not recording.get('errors'),recording.get('errors')
log('start',role=role,request=move,recording=recording['session_id'],before=before['arms'][role])
command('start',preset='waypoint',**move)
try:
    deadline=time.monotonic()+move['duration_s']+5
    while time.monotonic()<deadline:
        time.sleep(.1)
        state=get('status')
        preset=state['presets']['arms'][role]
        if preset['role'] is None:
            assert not preset['error'],preset
            break
        try:
            command('hold')
        except urllib.error.HTTPError as error:
            detail=json.load(error).get('detail')
            state=get('status')
            if error.code!=409 or detail!='No running preset' or state['presets']['arms'][role]['error']:
                raise
            print('Completion heartbeat transition',detail,flush=True)
    else:
        raise RuntimeError('Waypoint timeout')
finally:
    if get('status')['presets']['arms'][role]['role'] is not None:
        command('stop')
time.sleep(.3)
state=get('status')
log('end',role=role,preset=state['presets']['arms'][role],after=state['arms'][role])
(ROOT/'last-status.json').write_text(json.dumps(state,indent=2))
for camera in ('top','bottom','right','left'):
    with urllib.request.urlopen(BASE+'/api/camera/'+camera+'/snapshot.jpg',timeout=3) as response:
        (ROOT/(camera+'-after.jpg')).write_bytes(response.read())
