"""Synthetic only. All CLI access replaced with test doubles."""
import sys, json, tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'parent-guide-pdf/scripts'))
import monid_one as m, intake
assert intake.start('4岁')['route']=='find_public_video'
assert intake.start('','入园')['next']=='verify_identity_age_and_demo'
assert intake.start('')['route']=='clarify'
vid='mock0000000'
for mode in ['offline','priced','limit','404','empty','wrong','missingtime','unknown']:
    calls=[]
    def tool(*a):
        if a[0]=='runs': return {'items':[]}
        return dict(provider='sft',endpoint=m.ENDPOINT,price=m.FREE if mode!='priced' else {},metrics=dict(status='healthy'),input=dict(body=dict(required=['video'],properties=dict(video=dict(type='string')))),offer=dict(label='Free tier',limits='' if mode=='limit' else '50/hour, 200/day shared by the instagram, youtube, tiktok, x, reddit and linkedin tools; 300/day shared by every sft endpoint. Per workspace.'))
    def run(args,**kw):
        if args[1]=='whoami':return SimpleNamespace(returncode=int(mode=='offline'))
        assert args[1]=='run' and args[5]==m.ENDPOINT
        calls.append(1)
        seg=dict(text='synthetic',durationMs=100,startMs=0)
        if mode=='missingtime':del seg['startMs']
        d=dict(provider='sft',endpoint=m.ENDPOINT,runId='mock',status='COMPLETED',providerResponse=dict(httpStatus=404 if mode=='404' else 200),output=dict(videoId=vid if mode!='wrong' else 'test0000000',language='en',segments=[] if mode=='empty' else [seg],text='synthetic'))
        Path(args[-1]).write_text(json.dumps(d))
        return SimpleNamespace(returncode=0)
    with tempfile.TemporaryDirectory() as tmp,patch.object(m,'tool',tool),patch.object(m.subprocess,'run',run):
        folder=Path(tmp)/'mock'
        try:m.fetch(vid,folder)
        except (ValueError,KeyError):assert mode!='unknown'
        else:assert mode=='unknown'
        r=json.loads((folder/'receipt.json').read_text())
        assert len(calls)==r['calls']==int(mode not in ('offline','priced','limit'))
        assert (r['result']=='verified')==(mode=='unknown') and r['cost'] is None
        if mode=='unknown':
            f=folder/'captions.json'
            f.write_text('{}')
            try:m.verify(r,f)
            except ValueError:pass
            else:raise AssertionError('edited file accepted')
        print(mode,'OK')
