# 本地计划与验收

技能根目录从当前 SKILL.md 推导，勿依赖当前工作目录、个人目录、旧案例或固定节目。项目与输出路径均指包外，使用本次新项目内的相对输入。先有 monid/receipt.json、captions.json、cues.json（均在 monid 下）和 frames/每个帧名/{frame.png,capture.json}。不要手填这些文件。按下例结构写项目 plan.json。占位内容不是证据。仅在实际核对后将相应 false 改为 true。

```json
{
 "mode":"screenshot_review","title":"书名","age":"实际年龄","reader":"适用情境","limits":"本次运行、失败、权利和审核限制","before_play":"准备和共同安全事项","evidence_checked":false,
 "creator":{"name":"署名","personal":false,"checked":false,"channel":"https://example.invalid/channel","profile":"https://example.invalid/profile","bio":"注明自述或可验证经历","qualification_limit":"资历未独立核实等限制","metric_type":"频道订阅","metric":"约N万","metric_url":"https://example.invalid/channel","observed":"YYYY-MM-DD"},
 "portrait":{"frame":"author","visible":"本人出镜","relation":"人物帧与自我介绍的关系","not_shown":"不能证明专业资质","visual_checked":false},
 "sources":{"v":{"kind":"caption","receipt":"monid/receipt.json","raw":"monid/captions.json","file":"monid/cues.json","title":"英文或原语言视频原题","channel":"https://example.invalid/channel","locator":"https://www.youtube.com/watch?v=VIDEO_ID","published":"未标明","accessed":"YYYY-MM-DD","age_basis":"原片如何说明适龄性","original_read":false,"age_fit":false,"identity_checked":false,"demo_seen":false,"selection":"候选、背景、筛选理由与商业披露","viewed":"实看片段和方式","omissions":"未观看范围"}},
 "references":{"a":{"short":"机构与中文标题","detail":"原题、地区、章节、核验动作和限制","url":"https://example.invalid/","age_basis":"适用年龄","published":"未标明","accessed":"YYYY-MM-DD","original_read":false,"age_fit":false,"independent":false}},
 "cards":[{"question":"家长问题","prepare":"情境与准备","safety":"具体风险与防范","shots":[{"frame":"action_a","visible":"画面可见动作","relation":"与哪些段一致或不同","not_shown":"画面不足以证明的细节","visual_checked":false}],"boundary":"画面能证明到哪里","steps":[{"label":"动作","action":"谁在哪里怎么做"}],"alternative":"没兴趣时怎样换","stop":"停止信号、处置和求助","evidence":[{"source":"v","indices":[0],"meaning":"原片讲话的简短中文意译"}],"edit":"编辑增补和改写，标出未采用的推断","refs":["a"],"check":"逐动作核验和删改理由","demonstration_checked":false,"safety_verified":false}]
}
```

metric_type 允许频道订阅、频道关注、视频观看、视频点赞。数字要保留真实单位。channel 两处均为同一频道链接，profile 为核实背景的原页，metric_url 为实际显示指标的页面。日期为真实查阅日。所有公开文字不含外链。每卡 shots 一到两张独立实帧，短图注，按实际教学顺序排，不能复用封面。steps 通常两三步。refs 指向独立原文；indices 取 cues.json 的原 index，不能按合并后段落重编号。证据表按页保留取舍。卡片不足时不凑数量。

在技能目录运行：

    python3 -B scripts/book.py "$PROJECT/plan.json" "$PROJECT/审阅版" --chrome

输出目录必须不存在。已有 Playwright Chromium 可去掉 --chrome。脚本复核原始字幕、回执绑定、截图摘要和来源字段，离线渲染家长图解.pdf、内部核查.md、360像素 page-*.png、1080像素 card-*.png。页 1 创作者，页 2 安全与目录，后续操作卡和中文参考。长内容精简或拆卡，不能缩小安全提示。内部核查和原始文件不外发，记录实际费用与耗时、零价和未知费用的区别、目视复查结果。程序无法判断作者是否真实、画面内容、相关性、专业资质、账单真伪或商业授权。
