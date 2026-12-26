"""One public player screenshot. No download, private browser profile, or alternate source."""
import argparse,datetime,json,hashlib
from pathlib import Path
from monid_one import verify,URL
from captions import check

def take(root,second,name,chrome):
    from playwright.sync_api import sync_playwright
    import re
    check(re.fullmatch('[A-Za-z0-9_-]+',name) and second>=0,'帧名或秒数无效')
    folder=root/'monid'
    r=json.loads((folder/'receipt.json').read_text(encoding='utf-8'))
    verify(r,folder/'captions.json')
    check(r.get('result')=='verified' and r['url']==URL+r['videoId'],'未核对本次回执')
    check(r.get('completedAt'),'缺少运行结束时间')
    dest=root/'frames'/name
    check(dest.resolve().is_relative_to(root.resolve()),'目标路径越界')
    dest.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome' if chrome else None,headless=True,args=['--mute-audio'])
        page=browser.new_page(viewport={'width':1280,'height':810},accept_downloads=False)
        page.goto(r['url']+'&t='+str(max(0,second-3))+'s',wait_until='domcontentloaded')
        player=page.locator('#movie_player')
        video=player.locator('video').first
        video.wait_for(state='visible')
        page.wait_for_timeout(2000)
        if video.evaluate('v=>v.paused'):
            player.locator('.ytp-play-button').first.click(timeout=5000)
        page.mouse.move(1210,755)
        page.wait_for_function('''t=>{const v=document.querySelector('#movie_player video');
            return v && !v.paused && !v.seeking && v.readyState>=2 && v.currentTime>=t}''',arg=second,timeout=18000)
        pos,duration=video.evaluate('v=>{v.pause();return [v.currentTime,v.duration]}')
        check(0<=pos<duration and abs(pos-second)<=2 and player.locator('video:visible').count()==1,'定位失败')
        check(not page.locator('#movie_player.ad-showing,#movie_player.ad-interrupting').count(),'广告不能使用')
        check(page.url.split('&')[0]==r['url'],'页面已切换')
        path=dest/'frame.png'
        video.screenshot(path=str(path))
        check(abs(video.evaluate('v=>v.currentTime')-pos)<.15,'画面已切换')
        record=dict(method='public_player',videoId=r['videoId'],runId=r['runId'],url=r['url'],
                    position=pos,duration=duration,requested=second,title=page.title(),
                    captured=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        (dest/'capture.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        browser.close()
    print(f'{name} {pos:.2f}s 待目视核对')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('second',type=int);p.add_argument('name')
    p.add_argument('--chrome',action='store_true')
    try:take(**vars(p.parse_args()))
    except Exception as e:p.error('截图未核实，请停止并核对播放器，不重新取字幕。'+(str(e) if type(e) is ValueError else type(e).__name__))
