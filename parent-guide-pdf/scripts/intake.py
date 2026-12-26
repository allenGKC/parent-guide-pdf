"""Offline discovery plan. Host extracts non-identifying needs and translates queries."""
import argparse,json,re
from urllib.parse import urlparse,parse_qs

def video_id(url):
    u=urlparse(url)
    if u.scheme not in ('https','http') or u.username or u.password:
        raise ValueError('需要公开 YouTube 地址')
    if u.hostname in ('youtu.be','www.youtu.be'):
        ids=[u.path.removeprefix('/')]
    elif u.hostname in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com'):
        if u.path=='/watch':
            ids=parse_qs(u.query).get('v',[])
        elif re.fullmatch('/(shorts|embed|live)/[^/]+',u.path):
            ids=[u.path.split('/')[-1]]
        else:ids=[]
    else:ids=[]
    if len(ids)!=1 or not re.fullmatch('[A-Za-z0-9_-]{11}',ids[0]):
        raise ValueError('请指定唯一公开视频，不能替换来源')
    return ids[0]

NUM='零〇一二两三四五六七八九十'
def number(s):
    if s.isdigit():return int(s)
    digits=dict(zip(NUM,[0,0,1,2,2,3,4,5,6,7,8,9,10]))
    if '十' in s:
        a,b=s.split('十')
        return digits.get(a,1)*10+digits.get(b,0)
    return digits[s]

def start(age='',need='',creator='',url=''):
    age,need,creator,url=[s.strip() for s in (age,need,creator,url)]
    if age.startswith(('http://','https://')) and not url:url,age=age,''
    if url:
        try:vid=video_id(url)
        except ValueError:return dict(route='clarify_source')
        return dict(route='check_given_video',videoId=vid,url='https://www.youtube.com/watch?v='+vid,
                    creator=creator,age=age,need=need,queries=[],next='verify_identity_age_and_demo')
    if age in ('半岁','半周岁'):age='6个月'
    english=re.fullmatch(r'(\d+)(?:[-–](\d+))?[- ]*(years?|months?|weeks?|days?)(?:[- ]old)?',age,re.I)
    if english:
        a,b,u=english.groups()
        age=a+('-'+b if b else '')+{'y':'岁','m':'个月','w':'周','d':'天'}[u.lower()[0]]
    unit='个月龄|个月|月龄|月|岁|周岁|周|天'
    num='[0-9'+NUM+']+'
    m=re.search(f'({num})(?:[–—~至到-]({num}))?({unit})',age.replace(' ',''))
    if not (age or need or creator):return dict(route='clarify')
    topics=['everyday play','parent child interaction','daily routines']
    phrase=''
    if m:
        try:a,b=number(m[1]),number(m[2] or m[1])
        except (ValueError,KeyError):return dict(route='clarify')
        scale=12 if '岁' in m[3] else 1 if '月' in m[3] else 0.23 if m[3]=='周' else 0.033
        if a>b or re.search(r'岁半|岁.*个月|个半月|\d[.]\d|半岁',age) or len(re.findall(f'{num}(?:{unit})',age))>1:
            return dict(route='normalize_age',original=age)
        phrase=(str(a) if a==b else f'{a}-{b}')+{12:' year old',1:' month old',0.23:' week old',0.033:' day old'}[scale]
        if b*scale<12:topics=['floor play','face to face interaction','sensory play']
        elif a*scale>=12 and b*scale<36:topics=['turn taking','language play','everyday routines']
        elif a*scale>=36 and b*scale<72:topics=['pretend play','taking turns games','independent dressing']
        elif a*scale>=72:topics=['cooperative games','problem solving','daily living skills']
    elif age:return dict(route='clarify')
    if need:topics=[need+' parent coaching',need+' step by step']
    person=f'"{creator}"' if creator else 'parent educator therapist'
    return dict(route='find_creator_video' if creator else 'find_public_video',age=phrase,creator=creator,need=need,
                queries=[f'site:youtube.com/watch {person} {phrase} {t} demonstration'.replace('  ',' ') for t in topics],
                verify=['creator','influence','age','visible_demo','safety'],next='verify_identity_age_and_demo')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['age','need','creator','url']:p.add_argument('--'+k,default='')
    print(json.dumps(start(**vars(p.parse_args())),ensure_ascii=False,indent=2))
