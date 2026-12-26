"""Fetch one free public transcript using the user's installed Monid CLI."""
import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path
from captions import check, normalize

ENDPOINT = '/free/youtube/transcript'
PROVIDER = 'sft'
URL = 'https://www.youtube.com/watch?v='
FREE = dict(type='PER_CALL', amount=dict(value=0,currency='USD'))


def tool(*args):
    r = subprocess.run(['monid',*args,'-j'], capture_output=True, timeout=40)
    check(r.returncode==0,'目录或配额查询失败')
    return json.loads(r.stdout)


def preflight(detail):
    check(detail['provider']==PROVIDER and detail['endpoint']==ENDPOINT,'端点不匹配')
    p=detail['price']
    check(p==FREE and type(p['amount']['value']) in (int,float),'非明确零价')
    check(detail['metrics']['status'] in ('healthy','stable'),'端点状态不明或异常')
    spec=detail['input']['body']
    check(spec['required']==['video'] and spec['properties']['video']['type']=='string','输入格式已变')
    limits=detail['offer']['limits']
    check(detail['offer']['label']=='Free tier' and limits.startswith('50/hour, 200/day shared by the instagram, youtube, tiktok, x, reddit and linkedin tools; 300/day shared by every sft endpoint. Per workspace.'),'共享额度规则变化，请重新核对')
    return dict(provider=PROVIDER,endpoint=ENDPOINT,price=p,limits=limits,health=detail['metrics']['status'])


def usage():
    history=tool('runs','list','-l','50')
    now=dt.datetime.now(dt.timezone.utc)
    times=[(now-dt.datetime.fromisoformat(row['createdAt'].replace('Z','+00:00'))).total_seconds() for row in history['items']]
    check(not history.get('cursor') or max(times,default=0)>86400,'可见历史不足以保守估算额度')
    counts=[sum(row['provider']==PROVIDER and t<=seconds for row,t in zip(history['items'],times)) for seconds in (3600,86400)]
    check(counts[0]<50 and counts[1]<200,'可见调用已触及共享阈值')
    return dict(visibleSftHour=counts[0],visibleSft24h=counts[1],exactRemainingBefore=None)


def verify(receipt,raw):
    check(receipt['provider']==PROVIDER and receipt['endpoint']==ENDPOINT and receipt['calls']==1,'回执端点异常')
    check(receipt['preflight']['price']==FREE and receipt['status']=='COMPLETED' and receipt['http']==200 and receipt['runId'],'未证明免费端点运行成功')
    check(receipt['cost'] is None or receipt['cost']==dict(value=0,currency='USD'),'费用异常')
    check(receipt['sha256']==hashlib.sha256(raw.read_bytes()).hexdigest(),'字幕文件已变动')
    check(re.fullmatch('[A-Za-z0-9_-]{11}',receipt['videoId']),'视频编号错误')
    data=normalize(raw,receipt['videoId'])
    check(len(data['segments'])==receipt['segments'] and data['language']==receipt['language'],'回执与字幕不符')
    return data


def fetch(video,folder):
    check(re.fullmatch('[A-Za-z0-9_-]{11}',video),'只接受一个公开视频 ID')
    folder.mkdir(mode=0o700)
    log={'videoId':video,'url':URL+video,'provider':PROVIDER,'endpoint':ENDPOINT,'calls':0,'cost':None,'result':'blocked'}
    phase='未连接或无法确认账户'
    try:
        check(subprocess.run(['monid','whoami'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20).returncode==0,phase)
        phase='额度或价格未确认'
        log['usage']=usage()
        log['preflight']=preflight(tool('inspect','-p',PROVIDER,'-e',ENDPOINT))
        log['checkedAt']=dt.datetime.now(dt.timezone.utc).isoformat()
        phase='提交后无可用回执，勿重复提交'
        with tempfile.TemporaryDirectory() as tmp:
            saved=Path(tmp)/'run.json'
            start=time.monotonic()
            log['calls']=1
            try:
                r=subprocess.run(['monid','run','-p',PROVIDER,'-e',ENDPOINT,'-i',json.dumps({'video':URL+video}),'--wait','60','--save',str(saved)],
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=85)
            finally:
                log['cliSeconds']=round(time.monotonic()-start,3)
            log['exit']=r.returncode
            run=json.loads(saved.read_text())
        for k in ('runId','createdAt','completedAt','status'):
            log[k]=run.get(k)
        log['http']=(run.get('providerResponse') or {}).get('httpStatus')
        cost=run.get('cost') or {}
        if type(cost.get('value')) in (int,float) and cost.get('currency'):
            log['cost']={k:cost[k] for k in ('value','currency')}
        limit=run.get('rateLimit') or {}
        if isinstance(limit,dict):
            log['after']={k:v for k,v in limit.items() if type(v) in (int,float) and k in ('limit','remaining','reset','resetAt','resetInSeconds')}
        phase='运行失败、费用异常、没有有效字幕或 ID 不符'
        check(r.returncode==0 and run.get('provider')==PROVIDER and run.get('endpoint')==ENDPOINT and log['status']=='COMPLETED' and log['http']==200,phase)
        data=run['output']
        check(data['videoId']==video and data['segments'],phase)
        raw=folder/'captions.json'
        selected={k:data[k] for k in ('videoId','language','text','segments')}
        selected['segments']=[{k:s[k] for k in ('text','startMs','durationMs')} for s in data['segments']]
        raw.write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding='utf-8')
        log.update(language=data['language'],segments=len(data['segments']),sha256=hashlib.sha256(raw.read_bytes()).hexdigest())
        norm=verify(log,raw)
        (folder/'cues.json').write_text(json.dumps(norm,ensure_ascii=False,indent=2),encoding='utf-8')
        log['result']='verified'
        phase='已取得字幕，尚需人工核验内容'
    finally:
        log['note']=phase
        (folder/'receipt.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('video')
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    try:
        fetch(args.video,args.folder)
    except Exception as exc:
        parser.error('已停止，检查新目录回执或连接和路径，不自动重试。'+(str(exc) if type(exc) is ValueError else type(exc).__name__))
    print('已取得一次免费端点的字幕，详见 receipt.json')
