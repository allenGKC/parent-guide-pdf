# parent-guide-pdf · 中文育儿图解 Skill

**parent-guide-pdf 是一款育儿图解 Skill**，也就是一套交给 AI 助手执行的说明和脚本。

它能把海外育儿教学视频整理成适合翻阅的 **中文 PDF 陪玩手册**，也能把每个玩法单独做成一张 **手机操作卡**。

你只要说出孩子的年龄，或描述一个陪玩时遇到的难题。AI 助手会找适龄的示范视频，把关键画面、中文步骤和安全提醒放在同一页。**打开卡片就能跟着做，也能按时间点回看原片。**

## 案例 · 给 3–6 月龄宝宝做一本《小手开玩》

> 宝宝四个月了，拿玩具给他看，他只盯着看，不伸手。在家怎么陪他玩？

这是根据实际案例整理的提问示例。这次试跑做出了 **6 页 PDF 和 6 张手机卡片**。下面选了原册第 1、2、5 页，点击图片可以放大。

| 先认识示范者 | 玩具怎么移动 | 触感书怎么读 |
| :---: | :---: | :---: |
| [![Emma Hubbard 拿着网格球介绍玩具](docs/preview/page-1.png)](docs/preview/page-1.png) | [![两帧对照玩具从画面左边移到右边](docs/preview/page-2.png)](docs/preview/page-2.png) | [![Emma 用手掌触摸书面并展示彩色内页](docs/preview/page-5.png)](docs/preview/page-5.png) |

[打开 PDF 选页](docs/preview/xiaoshoukaiwan-excerpt.pdf) · [单看追视卡](docs/preview/page-2.png) · [单看触感书卡](docs/preview/page-5.png)

> **图片来源与权限**　以上图片和 PDF 选页来自《小手开玩》原审阅样张，保留原图中的审阅标记。样张含 Emma Hubbard 的[原视频画面](https://www.youtube.com/watch?v=tfdsLjzmYQQ)，公开转载和商业使用权限尚未核实。

### 从两帧画面到三个动作

看中间那张「他只盯着看，不伸手？」。在[原片 04:58](https://www.youtube.com/watch?v=tfdsLjzmYQQ&t=298s)，Emma 手里的长颈鹿玩具在画面左侧。到 [05:00](https://www.youtube.com/watch?v=tfdsLjzmYQQ&t=300s)，玩具移到了右侧。镜头拍到了大人怎么移动玩具，没有拍到宝宝的反应。

字幕第 134–137 段讲到左右移动玩具。编辑把它拆成家长在家可以试的三个动作。

1. **先停住。** 把玩具放在宝宝能看见的位置，等他看过来。
2. **慢慢移向一侧。** 看看宝宝的目光有没有跟着移动。
3. **再移回中间。** 如果他跟丢了，就缩短移动距离。

卡片还写了什么时候该停。读者可以从图注、原片要点和「在家试试」三个部分，分清画面拍到了什么、创作者讲了什么，以及哪些做法是编辑补充的。

原片是 [Emma Hubbard · Toys 3-6 Months Old: The Only Toys You Need!](https://www.youtube.com/watch?v=tfdsLjzmYQQ)。她在[个人网站](https://brightestbeginning.com/)介绍自己是儿科作业治疗师。首页的订阅量和观看次数取自样张所标日期的公开页面。

## 如何使用 parent-guide-pdf

1. **加载技能。** 把整个 [parent-guide-pdf](parent-guide-pdf/) 文件夹放到支持 Agent Skills 的工具所用的技能目录，或让它直接阅读 [SKILL.md](parent-guide-pdf/SKILL.md)。避免同时加载同名版本。
2. **检查环境。** 可以直接说「请先检查这台电脑能不能用 parent-guide-pdf，列出缺少的依赖，暂时不要取字幕或显示账号信息。」实际取字幕需要你已连接并明确授权的 Monid CLI 工作区。
3. **说出需求。** 可以只说年龄，也可以指定博主或贴一条 YouTube 视频链接。下面任选一句，按自家情况修改。

> 我家宝宝三岁，帮我找在家能玩的亲子游戏，做一份中文资料。  
> 孩子轮流玩玩具时一等就急，能找个有示范的办法吗？  
> 我想用这条视频做陪玩卡，请先核对适用年龄和示范动作。

**拿到文件后**，翻整本看 `家长图解.pdf`，手机单看一页用 `card-*.png`，快速检查所有页面用 `page-*.png`。需要追溯某一步时，打开本地的 `内部核查.md` 看原片、字幕段号、编辑补充和安全依据。

<details>
<summary>展开查看工作流程、技术依赖、测试结果和使用边界</summary>

### 资料是怎么做出来的？

| 环节 | 负责的工具和检查 |
| --- | --- |
| 找人、选片 | AI 助手搜索并查看作者主页与视频，核对公开背景、影响力、年龄范围和可见动作。优先遵从指定来源。 |
| 获取字幕 | [Monid CLI](parent-guide-pdf/references/monid.md) 检查免费状态和工作区共享限额，每册只提交一条免费字幕请求。 |
| 取真实画面 | [截图脚本](parent-guide-pdf/scripts/capture.py) 用本机浏览器在公开播放器定位，记录播放位置和文件摘要。[选材与截图说明](parent-guide-pdf/references/discovery.md) |
| 编辑与排版 | AI 助手对照字幕和动作，按[安全复核清单](parent-guide-pdf/references/review.md)查阅独立依据，再按[计划格式](parent-guide-pdf/references/files.md)生成本地 PDF 和图片。 |

### 技术依赖与费用

- AI 助手需能联网搜索、阅读公开页面、查看图片并执行本地命令。发现、选材、翻译和安全判断都需要AI 助手参与。
- 本机需有 Python 3.10+、Python Playwright、Chrome 或 Playwright Chromium、中文字体和 Poppler 的 `pdfinfo`、`pdftotext`、`pdffonts`、`pdftoppm`。
- 字幕路径仅支持本人已授权的 Monid CLI。MCP 取件未实现、未实测。不要在聊天、项目或仓库中保存凭据。
- 价格或限额不符合条件时停止，不自动切换付费端点。浏览器截图无需付费媒体解析服务。模型、搜索及AI 助手的费用另计。

### 验证到了哪一步？

| 范围 | 已知结果 |
| --- | --- |
| 《小手开玩》案例 | 实际通过 Monid 取回 208 段英文字幕，字幕调用一次，回执为 0 美元。画面来自公开播放器分段播放。该次样册使用单独的排版脚本制作，当前版本的目录与卡片布局可能不同。 |
| 另一次媒体地址测试 | MrScraper 单次调用花费 0.001 美元。返回地址后截帧超时，预览没有使用这条路径的画面。当前技能不依赖它。 |
| 当前截图脚本 | 在一条真实公开视频上，用已有匹配回执和字幕单独验证过定位、截图与目视检查。该项没有重新请求字幕。 |
| 离线模拟 | 合成数据覆盖入口路由、指定链接、失败拦截与证据校验。离线 Chrome 模拟播放器测试覆盖截图、PDF 和图片输出。部分环境出现 Poppler 字形边界警告。 |
| 尚未验证 | 全新安装后的自然触发、当前版本从搜索到取得新字幕再到出册的完整在线流程、MCP 和跨平台兼容性。 |

### 维护者如何运行离线测试

在仓库根目录执行。测试输入在临时目录中合成，不需要真实视频、账号或回执。

```sh
python3 -B tests/access_offline.py
python3 -B tests/offline.py
python3 -B tests/review_offline.py
```

已具备 Chrome 和排版依赖时，可再运行 `python3 -B tests/review_offline.py --chrome`。它使用本机浏览器和离线模拟页面。

### 安全与使用边界

每张正式操作卡都需要本次取得的有效字幕、能核对动作的真实画面和独立安全依据。缺少证据时会停在可核实的步骤。育儿资料不能代替个体诊疗或专业审核。

请把工作目录放在仓库外，妥善保管私人资料、字幕和运行回执。公开视频的观看权限不等同于转载、使用儿童肖像或商业发行的权限。

</details>
