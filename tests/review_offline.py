"""Only temporary synthetic fixtures. Never calls Monid or opens a public page."""
import copy,hashlib,json,sys,tempfile,zlib,struct,subprocess
from pathlib import Path
skill=Path(__file__).resolve().parents[1]/'parent-guide-pdf'
sys.path.insert(0,str(skill/'scripts'))
from intake import start
import book,monid_one
from captions import normalize

q='孩子三岁，帮我做份在家玩的资料'
a=start(q)
assert a['age']=='3 year old' and len(set(a['queries']))==3 and all('3 year old' in x for x in a['queries'])
print('三岁原句',a['queries'])
assert start('3–6月龄')['age']=='3-6 month old'
assert start('半岁')['age']=='6 month old'
assert start('3 years old')['age']=='3 year old'
assert start('宝宝来了')['route']=='clarify'
assert start('十岁')['age']=='10 year old'
assert start('宝宝3')['route']=='clarify'
assert start('三岁半')['route']=='normalize_age'
assert start(need='轮流游戏')['age']==''
assert all('轮流游戏' in x for x in start('4岁','轮流游戏')['queries'])
assert all('Demo Teacher' in x for x in start('4岁',creator='Demo Teacher')['queries'])
vid='mock0000000'
url=monid_one.URL+vid
for link in (url+'&list=abc','https://youtu.be/'+vid+'?t=2','https://youtube.com/shorts/'+vid):
    choice=start('3岁',creator='Demo Teacher',url=link)
    assert choice['url']==url and not choice['queries'] and choice['creator']=='Demo Teacher'
for link in ['https://example.invalid/'+vid,'https://youtube.com/playlist?list=x',url+'&v='+vid]:
    assert start(url=link)['route']=='clarify_source'
print('需求、年龄、创作者、指定视频、异常链接 OK')

def png(i):
    def chunk(k,v):
        return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',160,90,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress((b'\x00'+bytes([210,225,i])*160)*90))+chunk(b'IEND',b''))

def put(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8')

with tempfile.TemporaryDirectory(prefix='仅离线模拟 ') as tmp:
    root=Path(tmp)
    for f in skill.rglob('*.py'):compile(f.read_text(),str(f),'exec')
    for f in skill.rglob('*.md'):
        import re
        for target in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if '://' not in target:assert (f.parent/target).is_file(),target
    example=(skill/'references/files.md').read_text().split('```json')[1].split('```')[0]
    plan=json.loads(example.replace('false','true').replace('YYYY-MM-DD','2025-01-01').replace('约N万','约1万'))
    plan['title']='仅离线模拟';plan['age']='3岁'
    plan['sources']['v']['locator']=url
    plan['sources']['v']['title']='Synthetic demonstration'
    raw=root/'monid/captions.json'
    put(raw,dict(videoId=vid,language='en',text='synthetic',segments=[dict(text='synthetic',startMs=2000,durationMs=2000)]))
    put(root/'monid/cues.json',normalize(raw,vid))
    receipt=dict(videoId=vid,url=url,runId='mock-run',provider='sft',endpoint=monid_one.ENDPOINT,
      preflight=dict(price=monid_one.FREE),calls=1,result='verified',checkedAt='2025-01-01T00:00:00+00:00',
      completedAt='2025-01-01T00:00:03Z',status='COMPLETED',http=200,cost=monid_one.FREE['amount'],language='en',segments=1,
      sha256=hashlib.sha256(raw.read_bytes()).hexdigest())
    put(root/'monid/receipt.json',receipt)
    def fixture(name,i):
        path=root/'frames'/name
        path.mkdir(parents=True)
        data=png(i)
        (path/'frame.png').write_bytes(data)
        meta=dict(title='Synthetic demonstration - YouTube',method='public_player',videoId=vid,runId='mock-run',url=url,position=i,duration=10,
                  requested=i,captured='2025-01-01T00:00:05+00:00',sha256=hashlib.sha256(data).hexdigest())
        put(path/'capture.json',meta)
        return meta
    fixture('author',1)
    meta=fixture('action_a',2)
    fixture('action_b',3)
    card=plan['cards'][0]
    card['shots'].append({**card['shots'][0],'frame':'action_b'})
    fp=root/'plan.json';mp=root/'frames/action_a/capture.json'
    put(fp,plan)
    doc,n,log=book.compose(fp)
    assert n==4 and doc.count('<figure>')==3 and '00:00:02' in doc and 'mock-run' in log
    def reject(label):
        try:book.compose(fp)
        except (ValueError,KeyError,FileNotFoundError):print(label,'blocked')
        else:raise AssertionError(label)
    for key,v in [('title','wrong film'),('captured','2025-01-01T00:00:01+00:00'),('method','thumbnail'),('method','illustration'),('videoId','other'),('runId','old'),('position',99),('sha256','bad')]:
        put(mp,{**meta,key:v});reject(str(v))
    put(mp,meta)
    for obj,key,v in [(plan['creator'],'metric',''),(plan['creator'],'personal',False),
       (plan['sources']['v'],'demo_seen',False),(card,'shots',[]),(card,'safety_verified',False),
       (card['shots'][0],'visual_checked',False),(card['shots'][0],'frame','author'),
       (card['shots'][0],'frame','missing'),(card['evidence'][0],'indices',[20]),
       (plan['references']['a'],'independent',False),(card,'prepare','https://example.invalid/')]:
        prev=obj[key];obj[key]=v;put(fp,plan);reject(key);obj[key]=prev
    put(fp,plan)
    if '--chrome' in sys.argv:
        from player_fixture import test_player
        test_player(root)
        out=root/'synthetic'
        book.build(fp,out,'chrome')
        assert len(list(out.glob('card-*.png')))==4 and len(list(out.glob('page-*.png')))==4
        print('offline Chromium synthetic 4-page PDF + 4 cards + 4 previews OK')
print('No external calls, simulated data only')
