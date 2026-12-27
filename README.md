# academic-ppt · 学术报告与答辩

把论文、科研原图、数据表或已有幻灯片交给 Codex，说明**讲给谁听、讲多久、希望听众弄懂什么**。`$academic-ppt` 会读图和图注，组织证据，制作可编辑的 PowerPoint，并在具备桌面版 PowerPoint 的环境中逐页渲染、检查和回修。

[安装技能](#安装技能) · [自动更新](#自动更新) · [准备材料](#准备材料) · [按场景调用](#按场景调用) · [查看样稿](#查看样稿) · [复现示例](#复现示例) · [检查与改稿](#检查与改稿) · [常见问题](#常见问题)

## 第一次使用

已安装的用户可以直接在 Codex 中附上文件，或指定它能访问的材料目录，然后发送下面这句话。

```text
用 $academic-ppt 把附件里的论文、原图和数据做成 6 分钟组会报告。
重点解释为什么测点压力达到峰值时，整板合力变化很小。
保留比较条件和误差说明，交付可编辑 PPTX 和 PowerPoint 逐页预览。
```

只提供材料和汇报目标也可以。**不用选模板编号、指定每张图的位置或填写 JSON。** 如果已有明确要求，例如“第 5、6 页必须保持相同坐标范围”，写在请求里即可。

![PowerPoint 实际导出的时序分析页，六帧压力场与对应曲线、定量表和分析同屏](references/gallery/approved-white.png)

这页来自仓库的自制解析示例。先沿上方时刻找到压力脊经过测点的位置，再看左下曲线的峰值和右侧合力表。图数和段落数取决于实际证据。示例数值仅用于演示排版及复算，不能作为实验结果引用。

## 安装技能

### 在 Codex 中安装

可以直接把下面的指令发给 Codex。

```text
请从 https://github.com/jinovium/academic-ppt 安装 academic-ppt 技能。
仓库根目录就是技能目录。先检查是否已有同名副本，保留本地修改。
安装后运行 scripts/check_skill.py，告诉我能否生成 PPTX 和用 Microsoft PowerPoint 渲染。
```

<details>
<summary><strong>手动安装或更新 · Windows PowerShell</strong></summary>

新安装使用 [Codex 用户级技能目录](https://developers.openai.com/codex/skills/)。以下命令需要 Git 和 Python。在已有安装的机器上，若 `$HOME/.codex/skills/academic-ppt` 已可用，直接在原位置更新，避免出现两个同名技能。

```powershell
$skill = Join-Path $HOME '.agents/skills/academic-ppt'
git clone https://github.com/jinovium/academic-ppt.git "$skill"
if ($LASTEXITCODE) { throw '克隆失败，请检查路径或已有副本' }
Set-Location -LiteralPath $skill
python -B -X utf8 scripts/check_skill.py
```

也可以在 GitHub 选择 **Code → Download ZIP**，解压后将包含 `SKILL.md` 的整个目录命名为 `academic-ppt`，放到 `$HOME/.agents/skills/` 下。检查最终路径为 `academic-ppt/SKILL.md`，避免多套一层 `academic-ppt-main`。

安装后在 Codex 输入 `$academic-ppt`。若技能列表仍未出现，重启 Codex 后再试。

**尚未安装更新器的旧版本**需要手动升级一次。Git 副本请在实际技能目录运行 `git status --short --branch`。确认当前在 `main` 且没有未处理改动后执行以下命令。ZIP 安装的副本需重新下载并对照本地改动。

```powershell
git pull --ff-only origin main
if ($LASTEXITCODE) { throw '请先核对本地分支与远端差异' }
python -B -X utf8 scripts/check_skill.py
```

</details>

## 自动更新

从 1.0.0 起，Git 克隆、GitHub ZIP 和 Codex 复制安装都支持更新。**默认只提醒**。要开启自动安装，直接把下面这段话发给 Codex。

```text
请为我当前使用的 $academic-ppt 开启自动更新，立即检查并安装可用的新版。
如果本地有改动就保留并告诉我。完成后报告版本和模式。
```

**已经安装过旧版？** 如果目录里还没有 `scripts/update_skill.py`，先让 Codex 完成一次升级。可以直接发送下面这段话。

```text
请找到我正在使用的 academic-ppt，从 https://github.com/jinovium/academic-ppt
升级到含更新器的版本。先核对本地改动并保留个人素材，不要创建两个同名技能。
Git 干净 main 可快进。没有 Git 时先备份旧副本，核对差异后再迁移。
通过自检后开启自动更新，并告诉我以后如何固定版本。
```

### 选择模式

在实际使用的技能根目录执行下列命令之一。设置按本机、安装位置分别保存，其他使用者不受影响。

| 希望怎样更新 | 命令 | 行为 |
| --- | --- | --- |
| 只提醒（默认） | `python -B scripts/update_skill.py mode notify` | 有新版时提示，继续使用本地版 |
| 自动安装 | `python -B scripts/update_skill.py mode auto` | 当天首次检查时自动安装通过校验的新版 |
| 固定版本 | `python -B scripts/update_skill.py mode pinned` | 停止本更新器联网和安装，适合答辩前锁定当前副本 |

```powershell
python -B scripts/update_skill.py status  # 仅查看本地版本、模式和配置位置
python -B scripts/update_skill.py check   # 立即检查版本和更新说明，不安装
python -B scripts/update_skill.py apply   # 立即更新一次，保留原有模式
```

- **什么时候检查**　新制稿开始时按本地日期每天最多自动尝试一次。直接使用 `academic_deck.py plan` 也会触发。无需后台服务。切换模式保留当天记录。显式 `check` 和 `apply` 可跳过当天缓存，固定模式先切回 `notify` 或 `auto`。固定只约束本更新器，手动 Git 操作仍然有效。
- **离线与复现**　`inspect`、`build`、自检和只读审阅均不触发更新。断网时继续用原版。临时禁用可在当前 PowerShell 会话设置 `$env:ACADEMIC_PPT_OFFLINE = '1'`，结束后用 `Remove-Item Env:ACADEMIC_PPT_OFFLINE` 恢复。无需改变长期模式。
- **更新来源**　只向本仓库请求[发布清单](release.json)和更新包。自动安装意味着信任本仓库未来发布的代码。更新器不会上传研究材料或本地改动。配置与每日检查记录存放在用户目录下的 `.academic-ppt` 中，不写入技能仓库。
- **保护现有文件**　Git 要求官方源、干净的 `main` 分支且能快进。普通文件夹只更新清单管理的文件。发现本地修改、新文件重名或清单不符会停止安装。新版先在临时目录核验文件摘要，运行 `check_skill.py`，再试启动制稿入口和更新器。普通副本写入失败时会尝试按备份恢复。看到 `blocked` 请核对提示，不要强制覆盖个人修改。

## 制稿环境

| 想做什么 | 需要什么 |
| --- | --- |
| 看样稿、讨论提纲、审阅内容 | 可直接看下方样稿，或在 Codex 中提交可读取的材料 |
| 本地生成 PPTX | Python 3.10 及以上、`python-pptx` 和 Pillow |
| 从零生成本仓库的解析图与 CSV | 另需 NumPy 2 及以上、Matplotlib 和可显示中文的字体 |
| 按本仓库脚本导出 PNG 并检测文字溢出 | Windows、PowerShell、可启动的桌面版 Microsoft PowerPoint |
| 开发或测试 JS 构图 | 需要 Node.js。常规 Python 生成步骤无需 Node.js |

在 Codex 制稿时使用的 Python 环境中安装依赖。已有可用环境可直接复用。

```powershell
python --version
python -m pip install "python-pptx>=1.0.2" "Pillow>=10"
```

仓库自检能核对文档链接、资产与部分代码，生成和实渲能力请用[复现示例](#复现示例)分步验证。

## 准备材料

把研究资料留在自己的项目目录，与技能仓库分开。可以直接附上现有文件，无需整理成固定目录或重新命名。

| 手头有的材料 | 最有帮助的补充信息 | 在报告中的用途 |
| --- | --- | --- |
| 论文、学位论文、研究笔记 | 重点章节、图号、本人工作范围 | 结合图注和上下文梳理研究问题、方法和边界 |
| 云图、实验照片、连续帧 | 时刻、工况、视角、色标范围、测点 | 判断应按时间、方案还是空间位置组织图组 |
| CSV、Excel 或测量记录 | 列名、单位、时间基准、对照组、误差定义 | 核对取值并生成可编辑图表。内置脚本用 CSV 绘图，Excel 资料先核对工作表与列再导出 |
| 旧 PPTX、学校模板 | 须保留的页、标题、署名、导师、日期 | 保护原对象、学校身份和已有讲者备注 |
| 喜欢的排版截图 | 喜欢的是密度、图文关系还是特定位置 | 校准视觉效果。数值、曲线和校标仍取自原始材料 |

**只有 PDF 也能开始。** 如果论文图中的曲线没有原始数值，可以保留图像和来源，说明哪些量能直接读出。缺少单位、时间或工况的图片会单独说明，避免混入精确定量比较。涉及未发表成果时，请勿把原稿、数据或导出文件提交到公开仓库。

## 按场景调用

每个示例都可以单独复制。时间、语言、对象与保留范围按需要修改。

| 场景 | 可以直接发给 Codex 的指令 |
| --- | --- |
| 组会进展 | 用 `$academic-ppt` 根据这次和上次的试验记录做 8 分钟组会汇报，讲清改了什么、效果如何、哪项问题仍未解决。保留失败工况。 |
| 文献精读 | 用 `$academic-ppt` 把这篇论文做成 12 分钟文献汇报。用原图解释方法与验证，标出图号，区分作者的结论和我的疑问。 |
| 开题或中期 | 用 `$academic-ppt` 把开题书和初步结果做成 10 分钟报告。分清已完成、拟开展和预期结果，说明验证标准与进度风险。 |
| 本科或硕士答辩 | 用 `$academic-ppt` 根据论文和学院模板做 15 分钟答辩。突出本人工作、基准对照与局限，保留学校首尾，给每页写中文讲者备注。 |
| 博士答辩 | 用 `$academic-ppt` 根据学位论文做 30 分钟答辩。按研究问题串起章节，每项贡献对应具体证据、替代解释和适用边界。为可能的追问准备备份页。 |
| 国际会议 | 用 `$academic-ppt` 将论文做成 8 分钟英文口头报告，面向非本方向同行。用一幅现象图引出问题，保留最关键的对照和误差范围。 |
| 重排已有稿 | 用 `$academic-ppt` 重排这份 PPTX 的第 4 至 9 页。保留原图、数值、图号、备注和其他页面，另存新稿并逐页检查。 |
| 只审阅 | 用 `$academic-ppt` 只审阅这份答辩稿，按页列出证据缺口、读图困难和可能被追问的问题，不改原文件。 |

还有硬性限制时，可补一句“12 分钟含 2 分钟问答，主讲最多 10 页，必须保留第 3 章的反例”。更多取舍见[场景与讲述](references/scenes.md)。

## 查看样稿

默认使用哈尔滨工程大学原生封面、结束页和真实校标。正文采用纯白 `#FFFFFF`、正式页眉和简短页题。工况放在条件行，完整分析写在对应图表附近，普通页不加固定总结横条。科学图像保留原始比例、坐标、色标和数据颜色。

### 同样六张图，怎样决定排法

| 材料关系 | 读图顺序 | 实际示例 |
| --- | --- | --- |
| 一个方案的六个时刻 | 按时间排列，标出接近、经过、远离测点三个阶段，再对照响应曲线 | 第 4 页 |
| 两个方案各三个速度 | 按方案分行、速度分列，同一列做定量比较。翻页改变时刻，保留图序和量程 | 第 5、6 页 |
| 从比较转入机理解释 | 将两个时刻的差场横向展开，让正负色标、合力表和解释彼此对应 | 第 7 页 |

[打开六页正文总览](references/gallery/adaptive.png) · [查看内容源](examples/pressure/brief.json) · [查看实渲后改动](examples/pressure/feedback.json)

![自制解析样稿的第 2 至 7 页，依次展示几何、公式、时序、两页工况比较和机理](references/gallery/adaptive.png)

### 九类构图的完整单页

下面是另一份 **11 页构图校准稿**，含哈工程原生首尾。点击页码可打开 PowerPoint 导出的 1920 × 1080 原图。普通制稿只需说明材料和目标，页码供看图时定位。

| 需要讲清什么 | 打开单页 | 看图时可以核对 |
| --- | --- | --- |
| 两种压力分布为何有相近的合力 | [P04 机理分析](references/gallery/pages/p004.png) | 先找零压差线，再看剖面交点和带内积分占比 |
| 怎样从峰线位置算到整板合力 | [P06 公式推导](references/gallery/pages/p006.png) | 三步公式分别对应几何、参数和求积范围 |
| 谁给下一步提供什么 | [P10 技术路线](references/gallery/pages/p010.png) | 沿任务行读到交付判据，沿箭头查跨行输入 |
| 哪些证据仍不足以支持比较 | [P08 文献矩阵](references/gallery/pages/p008.png) | 每类方法和证据缺口在同一行。此页仅示范分类结构 |
| 图上的说明指向何处 | [P07 测点定位](references/gallery/pages/p007.png) | 核对编号、测点与时刻 |
| 同一组数据能怎样读 | [P02 工况](references/gallery/pages/p002.png) · [P03 时序](references/gallery/pages/p003.png) | [并排看两页](references/gallery/same-content-compositions.png)，核查曲线、误差棒和表格 |
| 方案差多少，误差在哪里 | [P05 方案对照](references/gallery/pages/p005.png) · [P09 残差验证](references/gallery/pages/p009.png) | 分别看横向对齐的比较项与纵向对齐的残差 |

![九类白底构图与学校首尾页的 PowerPoint 实渲总览](references/gallery/white-compositions.png)

[原尺寸总览](references/gallery/white-compositions.png) · [构图选择](references/layouts.md) · [单页读图说明](references/directions.md#九类实渲单页) · [复现这份 11 页稿](references/production.md#复现九类构图库)

**想先打开一个 PPTX 看看？** 仓库另有[开题答辩示例](assets/开题答辩示例.pptx)、[会议短讲示例](assets/会议短讲示例.pptx)和[带备份页的答辩示例](assets/液面峰值的采样误差.pptx)。这些早期示例供参考讲述结构。前面的八页压力示例按下一节生成。

## 复现示例

**用 Codex 试跑**时，可以直接发送以下指令，不需要准备自己的论文。

```text
用 $academic-ppt 复现仓库 examples/pressure 的八页样稿。
在技能目录外新建工作目录，使用公开解析材料和已有渲染反馈。
输出可编辑 PPTX、逐页计划和数据核算记录。
用 Microsoft PowerPoint 导出 1920 × 1080 逐页图，检查第 4 页的峰值标注和第 5、6 页的对照关系。
```

<details>
<summary><strong>手动复现 · 先生成八页 PPTX，再用 PowerPoint 实渲</strong></summary>

在技能根目录打开 PowerShell，使用同一个终端依次运行。先完成上面的制稿依赖安装。以下命令只使用公开示例数据，在临时目录创建独立工作区。需要留存时，请复制整个工作区。

**第一步，生成演示数据、页面计划和可编辑文件。**

```powershell
python -m pip install "numpy>=2" "matplotlib>=3.8"
if ($LASTEXITCODE) { throw '示例依赖安装失败' }
$job = Join-Path $env:TEMP ("academic-ppt-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $job | Out-Null
Copy-Item -Path ./examples/pressure/*.json -Destination $job
python -B -X utf8 scripts/pressure_materials.py "$job/materials"
if ($LASTEXITCODE) { throw '示例材料生成失败' }
python -B -X utf8 scripts/academic_deck.py plan "$job/brief.json" --feedback "$job/feedback.json" --output "$job/plan.json"
if ($LASTEXITCODE) { throw '页面规划失败' }
python -B -X utf8 scripts/academic_deck.py build "$job/plan.json" --output "$job/final.pptx"
if ($LASTEXITCODE) { throw 'PPTX 生成失败' }
Write-Output "样稿目录 $job"
python -B -X utf8 scripts/check_deck.py "$job/final.pptx" --pages 8 --demo --workbooks
```

正常结果为 **2 张学校首尾页和 6 张正文页**，含 6 张原生表、3 个带工作簿的图表和 2 个原生公式。`fragment.png` 的 200 × 120 低清提醒是示例刻意保留的反例，该图不参与定量计算。独立积分核对见 `materials/verification.md`。

**第二步，在 Windows 桌面版 PowerPoint 中检查。** 若同时装了 WPS，先打开 Microsoft PowerPoint。下面的显式参数会核实实际渲染软件。

```powershell
$proof = & ./scripts/preview.ps1 -Path "$job/final.pptx" -Engine PowerPoint -CheckText -Width 1920 -OutputRoot $job
$proof | Select-Object ApplicationName, Version, Slides, TextBoxesChecked, Directory
python -B -X utf8 scripts/test_adaptive_output.py "$job/plan.json" "$job/final.pptx" --renders $proof.Directory
python -B -X utf8 scripts/audit_white_deck.py "$job/final.pptx"
python -B -X utf8 scripts/rehearse.py "$job/final.pptx" --main-end 8 --minutes 6 --evidence 2 3 4 5 6 7
```

在 `$proof.Directory` 打开 `p001.png` 到 `p008.png`。重点检查公式下标、曲线标记、单位、色标和表格末行。`-CheckText` 检测常规正文文本框及表格单元格的尺寸溢出，图表内部的标签和公式仍需看图。示例按备注合计 5 分 40 秒，给 6 分钟汇报留出 20 秒。这个估算不能替代真人试讲。

不同版本的绘图库和字体可能使图中文字、色标刻度的显示略有差异。复现时请核对原始数据、图文对应、单位和可读性，无需逐像素匹配截图。

没有桌面版 PowerPoint 时，可以完成第一步和结构检查，并明确记录“视觉验收未完成”。正式稿请使用自己的来源、页数和时长，去掉演示标识及 `--demo`。需要看初稿与回修的完整流程时，参阅[制稿与实页反馈](references/adaptive.md)。

</details>

## 检查与改稿

使用内置制稿入口后，建议把成品和下列文件放在同一个项目目录，便于之后更新。已有生成脚本的项目沿用原来的唯一内容源。

| 文件 | 怎样使用 |
| --- | --- |
| `final.pptx` 和逐页 PNG | 在 PowerPoint 检查文字、表格、公式及图表是否可编辑，对照 PNG 看放映效果 |
| `plan.md` | 快速核对每页任务、证据来源、关键条件和构图依据 |
| `materials/` | 保存原图、表格与计算依据。移动项目时保留相对路径 |
| `brief.json` | Codex 维护的内容源。研究数据或结论变动后，先核对并更新这里和原始材料 |
| `feedback.json` | 记录哪些页需要调整、为什么调整，以及列宽和比例等修正 |
| `plan.json` | 由内容源与反馈生成，实际驱动 PPTX。更新材料后重新生成 |

**第二轮改稿可以直接说问题和希望保留的内容。**

```text
用 $academic-ppt 继续修改上一版。第 4 页曲线标注挤在一起，请扩大绘图区。
第 5、6 页继续共用相同量程，保留四位小数的比较表。
把修正写回原来的内容源或反馈记录，另存新版，再用 PowerPoint 复查。
```

## 常见问题

**只有截图，能把曲线做成可以改数据的图表吗？**

有原始数据时可以制作带工作簿的原生图表。只有截图时，优先查找原图、矢量稿或原始数据。无法找到就保留图片和读数限制，不凭像素补造精确数值。专业云图和实验照片在 PPTX 中是可替换的图片。

**其他学校能用吗？**

附上本校 PPTX 或 POTX，并说明封面、结束页和必须保留的字段。内置 Python 写入器使用哈工程双页母本，其他学校需要依据原模板适配字段、页面比例和校标。仅替换颜色或直接运行哈工程示例不会完成适配。

**把 PDF 放进目录后，为什么没有自动生成幻灯片？**

请在 Codex 中调用 `$academic-ppt` 并说明目标。Codex 负责阅读论文和图像、确定证据关系。`inspect` 只清点文件和图片尺寸，`plan` 读取整理后的内容源，`build` 按计划写入 PPTX。

**检查通过，为什么还要打开幻灯片？**

结构检查能发现缺图、数值或位置不符等问题。图内小字、不同电脑的字体替换、适用条件和论证是否完整，仍需核对原文与实渲。检查清单见[视觉验收](references/design.md#九项验收)和[科研证据核对](references/evidence.md)。

**生成或渲染中断，先看哪里？**

| 提示或现象 | 建议处理 |
| --- | --- |
| 找不到模块 | 确认 `python --version` 和 `python -m pip --version` 指向制稿环境，再安装该环境缺少的依赖 |
| 示例图中文缺字 | 给 `pressure_materials.py` 增加 `--font "Microsoft YaHei"` 或本机已有的中文字体文件路径。放映端另查字体替换 |
| 素材已变动或成品已存在 | 改过数据后重新核实内容并运行 `plan`，再用新文件名执行 `build`，保留旧稿 |
| 文字溢出、图内标注太小 | 调整图高、列宽或证据邻接，精简重复文字。必要时按独立问题拆页，保留条件与对照 |
| PowerPoint 身份不符或预览失败 | 先打开 Microsoft PowerPoint，再用 `-Engine PowerPoint -CheckText` 重试，核对 `ApplicationName` 和 `ApplicationPath` |

## 进一步阅读

- [技能规则](SKILL.md) · [自主制稿流程](references/adaptive.md) · [模板处理与检查](references/production.md)
- [九类构图说明](references/directions.md) · [图文组织](references/layouts.md) · [学术会议与答辩观察](references/observations.md)
- [页面规划器](scripts/page_planner.py) · [PPTX 生成入口](scripts/academic_deck.py) · [证据对比](scripts/compare_evidence.py) · [成品回读](scripts/test_adaptive_output.py)


## 发布版本

仅供仓库维护者。用户端通过 `main` 的 [release.json](release.json) 识别正式版本，版本号按三段数字比较。单独推送代码不会触发已安装副本升级。每次发布先审阅并暂存对应的公开改动，确认没有本机路径、私人素材或未提交的生成源，再在仓库根目录执行。下面的版本号与说明仅为示例。

```powershell
python -B scripts/update_skill.py release 1.0.1 "改进多工况图例的对齐"
python -B scripts/check_skill.py --release
python -B scripts/test_skill_update.py
python -B scripts/test_update_git.py
git add -- release.json
git diff --cached --check
git diff --cached --stat
```

核对无误后把清单和对应改动一并提交到 `main`，再检查远端版本。清单记录公开文件摘要和该版本变更，后续可从 [GitHub 历史](https://github.com/jinovium/academic-ppt/commits/main/release.json) 回查。发布命令只在本地生成清单，不代替提交或推送。
