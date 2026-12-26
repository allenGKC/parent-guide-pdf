"""Render a reviewed local plan. No remote assets, no online retrieval."""
import argparse
from datetime import date
import base64
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from captions import check
from monid_one import verify,URL
from evidence import creator_info, frame

LINK = re.compile(r"(?i)(?:https?\s*[:：]|www\.|(?:[a-z0-9-]+\.)+[a-z]{2,}|@|二维码|扫码|点击链接|复制网址)")
STYLE = """
@page{size:432px 864px;margin:0}*{box-sizing:border-box}
body{margin:0;font:17px/1.48 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;color:#44342e}
section{padding:22px;height:864px;width:432px;break-after:page;background:#fffdf7;position:relative;--ink:#206753;--bg:#e5f4e9;overflow-wrap:anywhere}
section:nth-child(even){--ink:#435b86;--bg:#e9effb}section:last-child{break-after:auto}
header,footer,.step,.entry{display:flex;align-items:center;justify-content:space-between;gap:10px}
header,footer{color:var(--ink);font-size:15px;font-weight:600}footer{position:absolute;bottom:16px;left:22px;right:22px}
h1{font-size:28px;line-height:1.32;margin:18px 0 10px}p{margin:6px 0}
b{color:var(--ink)}aside,.reply,.entry{padding:10px 14px;background:var(--bg);border-radius:17px;margin:12px 0}
aside{background:#ffe9db;color:#832e19}.step{margin:8px 0;min-height:124px}.step:nth-child(even){flex-direction:row-reverse}
.step img{width:174px;height:132px;object-fit:contain;border-radius:15px}
.step b{font-size:18px}.step span{display:inline-block;width:28px;line-height:28px;text-align:center;background:var(--bg);border-radius:50%;margin-right:6px}
.reply strong{color:#98331d}.cover{text-align:center;border:2px dashed #edb381;border-radius:70px 70px 25px 25px;padding:38px 14px;margin-top:22px}
.cover img{width:100%;height:330px;object-fit:contain}.cover h1{font-size:37px;color:#8e4328}
.entry em{font-style:normal;color:var(--ink);font-weight:bold;flex:none}

@page{size:450px 960px}section{width:450px;height:960px;padding:20px 22px}
footer{display:block;font-size:13px;line-height:1.45;border-top:1px solid #eadbc8;padding-top:6px}
footer strong{display:block;color:#993d26}figure{margin:0;min-width:0;flex:1}
figure img{width:100%;display:block;border-radius:12px}figcaption{font-size:15px;margin-top:4px}
.pair{display:flex;gap:10px;margin:12px 0}.note{font-size:16px;margin:8px 0}
.step,.step:nth-child(even){display:block;min-height:0;margin:9px 0}
.step b{font-size:17px}.step span{text-align:center}h2{font-size:19px;color:var(--ink);margin:12px 0 5px}
h1{margin:13px 0 7px}aside,.reply{margin:9px 0}small{font-size:15px}
"""


def field(obj, key, public=False):
    val = obj[key]
    check(isinstance(val, str) and val.strip(), "字段为空")
    check(not public or not LINK.search(val), "家长文本含链接")
    return html.escape(val.strip()) if public else val.strip()


def seq(obj, key):
    a = obj[key]
    check(isinstance(a, list) and a, "缺少列表")
    return a


def local(root, name):
    p = (root / name).resolve()
    check(p.is_relative_to(root) and p.is_file(), "文件必须在项目输入目录内")
    return p


def illustration(root, name):
    p = local(root, name)
    check(p.suffix.lower() in (".png",".jpg",".jpeg"), "仅支持 PNG 或 JPEG")
    data = p.read_bytes()
    fmt = "png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "jpeg"
    check(fmt == "png" or data.startswith(b"\xff\xd8\xff"), "图片格式异常")
    return '<img src="data:image/'+fmt+';base64,'+base64.b64encode(data).decode()+'">'


def clock(ms):
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}"


def record(obj):
    checked = date.fromisoformat(field(obj,"accessed"))
    check(checked <= date.today(), "查阅日期不能在未来")
    return "　发布或更新 "+field(obj,"published")+"　查阅 "+checked.isoformat()+"　适龄依据 "+field(obj,"age_basis")


def compose(plan):
    root = plan.resolve().parent
    p = json.loads(plan.read_text(encoding="utf-8"))
    check(p.get("evidence_checked") is True, "尚未完成依据核对")
    cards = seq(p, "cards")
    refs = p["references"]
    sources = p["sources"]
    check(len(sources)==1, "本版每册仅使用一个 Monid 视频")
    item=next(iter(sources.values()))
    receipt_path=local(root,item["receipt"])
    receipt=json.loads(receipt_path.read_text(encoding="utf-8"))
    check(receipt["result"]=="verified","无法确认运行")
    verified=verify(receipt,local(root,item["raw"]))
    check(item["locator"]==URL+receipt["videoId"],"回执来源不一致")
    title, age, reader = [field(p, k, True) for k in ("title","age","reader")]
    log = ["# 内部核查记录", f"{title} / {age} / {reader}", "第 1 页创作者介绍，第 2 页目录。画面按截图记录，未证明全片或语音已复核。专业审核及商业使用授权均待核实。", field(p,"limits")]
    log.append("Monid 取材记录（实际账单不可见时为 null，即未知）\n\n"+json.dumps({k:receipt[k] for k in ("videoId","runId","provider","endpoint","calls","status","http","language","segments","cost","sha256")},ensure_ascii=False))
    if receipt.get('completedAt') is None:
        raise ValueError('缺少可核验的运行完成时间')
    a=creator_info(p,item,receipt,field)
    seen=set()
    author=field(a,'name',True)
    title_line=author+' · '+field(item,'title',True)
    log.append('本次字幕时间与限额 '+json.dumps({k:receipt.get(k) for k in ('checkedAt','createdAt','completedAt','cliSeconds','preflight','usage','after')},ensure_ascii=False))
    log.append('作者及可见影响力核对 '+json.dumps(a,ensure_ascii=False))
    log.append('筛选、实看片段与遗漏 '+ ' / '.join(field(item,k) for k in ('selection','viewed','omissions')))
    log.append('公开播放器截图仅供审阅，原片、儿童肖像、改编和商用授权均待核实。未证明观看全片。')
    def still(x):
        meta,name=frame(root,x,receipt,field,seen)
        check(item['title'].strip().casefold() in meta['title'].casefold(),'截图页标题与原题不符')
        t=clock(round(meta['position']*1000))
        log.append('公开播放器截图 '+name+' '+t+' '+json.dumps(meta,ensure_ascii=False)+
                   ' 可见 '+field(x,'visible')+' 与字幕关系 '+field(x,'relation')+' 不能证明 '+field(x,'not_shown'))
        return '<figure>'+illustration(root,name)+'<figcaption><b>'+t[:-4]+'</b> '+field(x,'visible',True)+'</figcaption></figure>'
    doc = '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'+title+'</title><style>'+STYLE+'</style><body>'
    pages = []

    def page(content):
        n = len(pages)+1
        pages.append(f'<section><header>{age}<span>仅供审阅　{n:02}</span></header><main>{content}</main><footer>{title_line}<strong>公开播放器截图 · 原片与儿童肖像商用授权待核实 · 请勿发布或销售</strong></footer></section>')
    page('<h1>'+title+'</h1><p>'+reader+'</p>'+still(p['portrait'])+'<h2>认识 '+author+'</h2><p>'+
         field(a,'bio',True)+'</p><div class="reply"><b>'+field(a,'metric_type',True)+'　'+field(a,'metric',True)+
         '</b><p>页面观察日 '+field(a,'observed',True)+'</p></div><p>'+field(a,'qualification_limit',True)+
         '</p><small>原片发布 '+field(item,'published',True)+'。先看安全提醒，按孩子的反应选择活动。</small>')
    index = '<h1>从哪里开始？</h1><aside>'+field(p,'before_play',True)+'</aside>'
    for i,c in enumerate(cards,3):
        index += f'<div class="entry">{field(c,"question",True)}<em>{i:02}</em></div>'
    page(index+f'<div class="entry">简明参考资料<em>{len(cards)+3:02}</em></div>')
    used = []
    for i,c in enumerate(cards,3):
        question = field(c,"question",True)
        log.append(f"## 第 {i} 页　{question}")
        for ev in seq(c,"evidence"):
            source = sources[ev["source"]]
            kind=source.get("kind","caption")
            check(source.get("original_read") is True and source.get("age_fit") is True, "未核实来源或年龄")
            label="来源　"+field(source,"title")+"　"+field(source,"locator")+record(source)
            check(kind=="caption", "未知来源类型")
            f = local(root, source['file'])
            check(f.suffix.lower()=='.json', "需要规范化字幕")
            rows = json.loads(f.read_text(encoding="utf-8"))["segments"]
            check(rows==verified["segments"],"所用字幕与 Monid 原结果不符")
            selected = seq(ev,"indices")
            check(all(type(n) is int and n>=0 for n in selected) and selected==sorted(set(selected)), "片段编号错误")
            lookup = {r["index"]:r for r in rows}
            marks=[]
            for n in selected:
                row = lookup[n]
                a,b = row["startMs"],row["endMs"]
                check(type(a) is int and type(b) is int and re.search(r"\w",re.sub(r"\[[^]]*\]","",row["text"])),"缺实际讲话或时间码")
                check(row["text"].strip() and ((a is None and b is None) or (type(a) is int and type(b) is int and 0<=a<b)), "片段无效")
                marks.append(str(n)+" · "+("无时间码" if a is None else clock(a)+"–"+clock(b)))
            log.append(label+"　"+"；".join(marks)+"\n\n原意或译述　"+field(ev,"meaning"))
        log.append("编辑示例　"+field(c,"edit"))
        check(c.get("safety_verified") is True, "尚未核实当前场景安全依据")
        for key in seq(c,"refs"):
            r=refs[key]
            check(r.get("original_read") is True and r.get("age_fit") is True and r.get("independent") is True and r["url"].startswith("https://") and not re.search("youtube|youtu[.]be",r["url"],re.I),"缺独立原文核验")
            if key not in used:
                used.append(key)
            log.append("依据　"+field(r,"short")+"　"+field(r,"detail")+"　"+field(r,"url")+record(r))
        log.append("核查与取舍　"+field(c,"check"))
        shots=seq(c,'shots')
        check(1<=len(shots)<=2,'每卡一至两张有动作的实帧')
        check(c.get('demonstration_checked') is True,'未核对示范动作')
        part='<h1>'+question+'</h1><p>'+field(c,'prepare',True)+'</p><div class="pair">'+''.join(still(x) for x in shots)+'</div>'
        part+='<p class="note"><b>原片讲解　</b>'+' '.join(field(e,'meaning',True) for e in c['evidence'])+'</p>'
        part+='<p class="note"><b>画面边界　</b>'+field(c,'boundary',True)+'</p><h2>在家试试 · 编辑改写</h2>'
        for j,step in enumerate(seq(c,"steps"),1):
            part+=f'<div class="step"><b><span>{j}</span>{field(step,"label",True)}　</b>{field(step,"action",True)}</div>'
        part+='<aside><b>安全提醒　</b>'+field(c,'safety',True)+'</aside>'
        part+='<div class="reply"><p><b>换个办法　</b>'+field(c,'alternative',True)+'</p><p><strong>不舒服就停　</strong>'+field(c,'stop',True)+'</p></div>'
        page(part+'<small>原字幕段号（从 0 起） '+ ' / '.join(', '.join(map(str,e['indices'])) for e in c['evidence'])+'</small>')
    page('<h1>简明参考资料</h1>'+''.join('<div class="entry">'+field(refs[k],"short",True)+'</div>' for k in used)+'<p>图中动作和对话是陪伴示例。对健康或发育有疑问，请咨询相应专业人员。</p>')
    return doc+''.join(pages)+'</body></html>', len(pages), "\n\n".join(log)


def build(plan, dest, channel):
    check(not dest.exists() and not dest.is_symlink(), "目标已存在")
    doc,count,log=compose(plan)
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        work=Path(temp)
        pdf=work/"家长图解.pdf"
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel=channel,headless=True,
                args=["--disable-background-networking","--disable-component-update","--disable-sync","--no-first-run"])
            page=browser.new_page(offline=True)
            page.route("**/*",lambda route:route.abort())
            page.set_content(doc)
            page.evaluate("document.fonts.ready")
            check(page.evaluate("[...document.images].every(i=>i.complete && i.naturalWidth>0)"), "图片无法解码")
            check(page.evaluate("""[...document.querySelectorAll('section')].every(s=>
                s.scrollWidth<=s.clientWidth && s.scrollHeight<=s.clientHeight &&
                s.querySelector('main').getBoundingClientRect().bottom+10<s.querySelector('footer').getBoundingClientRect().top)"""),"排版超页，请精简或拆分")
            page.pdf(path=str(pdf),print_background=True,prefer_css_page_size=True)
            browser.close()

        def poppler(*args):
            return subprocess.check_output([shutil.which(args[0]) or args[0], *args[1:]], encoding="utf-8",env={"LC_ALL":"C"})
        info=poppler("pdfinfo",str(pdf))
        check(re.search(r"^Pages:\s+"+str(count)+r"\s*$",info,re.M),"页数异常")
        check(not re.search(r"^\s*\d+\s+",poppler("pdfinfo","-url",str(pdf)),re.M),"含外链注释")
        txt=poppler("pdftotext",str(pdf),"-")
        check(not LINK.search(txt) and "�" not in txt and txt.count("不舒服就停")==count-3,"提取文字或链接异常")
        fonts=poppler("pdffonts",str(pdf)).splitlines()[2:]
        check(fonts and all(f.split()[-5]=="yes" for f in fonts),"字体未嵌入")
        poppler("pdftoppm","-scale-to-x","360","-scale-to-y","-1","-png",str(pdf),str(work/"page"))
        check(len(list(work.glob("page-*.png")))==count,"渲染页数异常")
        poppler("pdftoppm","-scale-to-x","1080","-scale-to-y","-1","-png",str(pdf),str(work/"card"))
        check(len(list(work.glob("card-*.png")))==count,"高清卡片缺失")
        (work/"内部核查.md").write_text(log+"\n\n技术检查已执行，仍需逐页人工检查图文、字体和实际阅读体验。\n",encoding="utf-8")
        dest.mkdir()
        for f in work.iterdir():
            shutil.move(str(f),str(dest/f.name))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("plan",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--chrome",action="store_true",help="使用已有 Chrome")
    args=parser.parse_args()
    try:
        build(args.plan,args.dest,"chrome" if args.chrome else None)
    except Exception as exc:
        msg=str(exc) if type(exc) is ValueError else type(exc).__name__
        parser.error("未完成，检查输入、依赖或排版。"+msg)
