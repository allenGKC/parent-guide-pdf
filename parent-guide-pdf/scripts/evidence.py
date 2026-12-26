"""Local consistency checks for public player stills. Human review remains required."""
import hashlib,json,re
from datetime import date,datetime,timezone
from pathlib import Path
from captions import check

def creator_info(p,item,r,field):
    a=p['creator']
    check(p.get('mode')=='screenshot_review' and a.get('checked') is True and a.get('personal') is True,'需验证个人创作者')
    check(a['channel']==item['channel'] and a['channel'].startswith('https://') and
          a['profile'].startswith('https://') and a['metric_url'].startswith('https://'),'缺少作者或指标原页')
    check(date.fromisoformat(a['observed'])<=date.today(),'指标日期不合法')
    check(a['metric_type'] in ('频道订阅','视频观看','视频点赞','频道关注') and re.search(r'[0-9]',a['metric']),'缺少可见影响力')
    check(item['title'] and a['name'] and r['url']==item['locator'],'来源不匹配')
    check(item.get('demo_seen') is True and item.get('identity_checked') is True,'缺少示范或身份核对')
    for k in ['name','bio','metric','metric_type','observed','qualification_limit']:field(a,k,True)
    for k in ['selection','viewed','omissions']:field(item,k)
    return a

def frame(root,x,r,field,seen):
    name=field(x,'frame')
    check(re.fullmatch('[A-Za-z0-9_-]+',name),'非本项目截图编号')
    d=(root/'frames'/name).resolve()
    path=d/'frame.png'
    check(d.is_relative_to(root) and not path.is_symlink() and not (d/'capture.json').is_symlink(),'截图越界')
    m=json.loads((d/'capture.json').read_text(encoding='utf-8'))
    check(m['method']=='public_player' and all(m[k]==r[k] for k in ('videoId','runId','url')),'截图来源或运行不符')
    t=m['position']
    check(type(t) in (float,int) and 0<=t<m['duration'] and abs(t-m['requested'])<=2,'截图时间异常')
    check(r.get('completedAt') and datetime.fromisoformat(r['completedAt'].replace('Z','+00:00'))<=datetime.fromisoformat(m['captured'])<=datetime.now(timezone.utc),'不是本次取件后截图')
    field(m,'title')
    data=path.read_bytes()
    check(data.startswith(b'\x89PNG\r\n\x1a\n') and m['sha256']==hashlib.sha256(data).hexdigest(),'截图缺失或已变更')
    check(m['sha256'] not in seen,'截图重复')
    seen.add(m['sha256'])
    check(x.get('visual_checked') is True,'未目视核对')
    field(x,'visible',True);field(x,'relation');field(x,'not_shown')
    return m,str(path.relative_to(root))
