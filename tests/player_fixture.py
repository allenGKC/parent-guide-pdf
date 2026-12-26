"""Local synthetic player. Browser offline, all navigation intercepted, no external media."""
from unittest.mock import patch
import json
from playwright.sync_api import Browser
import capture

def test_player(root):
    new_page=Browser.new_page
    source="""<!doctype html><title>Synthetic demonstration - YouTube</title>
    <div id="movie_player"><video muted width="320" height="180"></video>
    <button class="ytp-play-button" onclick="document.querySelector('video').play()">play</button></div>
    <script>
    let c=document.createElement('canvas'),v=document.querySelector('video'),chunks=[];
    c.width=320;c.height=180;
    let ctx=c.getContext('2d'),stream=c.captureStream(15),rec=new MediaRecorder(stream);
    let interval=setInterval(()=>{ctx.fillStyle='#007769';ctx.fillRect(0,0,320,180);ctx.fillStyle='#fff';ctx.fillText('OFFLINE TEST '+performance.now(),30,90)},60);
    rec.ondataavailable=e=>chunks.push(e.data);
    rec.onstop=()=>{clearInterval(interval);v.src=URL.createObjectURL(new Blob(chunks,{type:rec.mimeType}));};
    rec.start();setTimeout(()=>rec.stop(),1450)
    </script>"""
    def offline(browser,**kwargs):
        page=new_page(browser,offline=True,**kwargs)
        page.route('**/*',lambda r:r.fulfill(content_type='text/html',body=source)
                   if r.request.is_navigation_request() else r.abort())
        return page
    with patch.object(Browser,'new_page',offline):
        capture.take(root,1,'simulated',True)
    record=json.loads((root/'frames/simulated/capture.json').read_text())
    assert 1<=record['position']<2 and record['runId']=='mock-run'
    print('OFFLINE browser, synthetic animation + screenshot + metadata OK')
