# 本地制作与复核

所有相对路径从本技能目录解析。沿用用户指定的制稿工具或已有生成源。以下是本地 PPTX 的一条可复用路径。不将输出存回技能目录，也不要求每次另做六页校准。在线文稿遵循相应工具的保存与导出流程。

## 普通任务

先按[自主制稿流程](adaptive.md)把材料读成页面任务与证据关系，再从同一份页面计划生成成品并核对。下面的固定构图代码供了解已有接口或用户指定版式时使用。优先沿用已有生成源，避免另起一份正文。对照[白底实渲页](gallery/approved-white.png)同时检查材料分量和阅读顺序。普通页撤去固定总结栏，按证据重新分配释放的空间。

## 模板处理

用 Python 3.9 以上运行[模板工具](../scripts/template.py)。inspect 只读，适用于 PPTX、POTX，列出页序、实际画布、首尾对象和整稿显式填充/字体。输出可能有姓名，只在本地使用。再看原始渲染图，核对真实使用的色彩、字段和结束页位置。不要用出现次数代替核验。

```powershell
python -X utf8 scripts/template.py inspect "学校原稿.pptx"
```

默认路径从 [HEU 双页母本](../assets/heu-bookends.pptx)导入，先保留两页，新增正文后将末页移到最后。原生首尾不得重画。学校改版或用户另给原稿时，直接适配其原有对象，勿对其他模板运行 HEU 专用还原。重排旧稿保留当次指定的首尾及内容范围。academic_deck.py 的内置写入器专用于哈工程双页母本。其他学校使用其模板工作副本，核对真实校标与主题、页面尺寸及字段映射，沿用同一计划在原生成源中适配写入器，再与原模板同尺寸实渲比对。

## 内容排版

优先沿用用户已有工具和唯一生成源。以下展示在本地演示环境中如何把内容与视觉选择分开。通过调用方提供的模块地址导入[学校首尾与几何工具](../scripts/academic-layout.mjs)和[视觉设计函数](../scripts/visual-design.mjs)。runtime 来自演示环境的 @oai/artifact-tool，slots 来自 native_layout_slots.mjs。用支持 structuredClone 的 Node.js 运行。没有这些依赖时在指定工具中直接执行同样的设计判断。所有字号以 pt 指定，示例位置按 1280 × 720 的设计坐标给出。

```js
const {openHeu} = await import(layoutURL)
const {design, createDesign, keepUnits, composeBody} = await import(visualURL)
const {p, cover, closing, finish} = await openHeu(runtime, fields)

// 页眉规范、纯白底字形线色与正文空间构图三者分开表达：
const paper = design('journal', {name:'机理汇报', header:'heu-reference'})
const k = createDesign(p, slots, paper, {logoImage})
const {s, body, skeleton} = k.page({
  chapterLabel:'机理分析', pageTitle:data.shortTitle, titleKind:'rubric',
  composition:'hero-figure', notice:'排版示例，非科研结果'
})
const {hero, auxChart, readout, summary} = skeleton.zones
await drawHeroFigure(s, hero, data.field)
await drawAuxCurve(s, auxChart, k, data.cumulative)
k.text(s, '读数/定量', keepUnits(data.metrics), readout, 'number')
k.text(s, '证据/summary', keepUnits(data.synthesis), summary, 'prose')

// 同一纯白底与同一学校页眉下，另一页可直接切换为 'temporal-linked'、'validation-stack' 等九类构图：
const resPage = k.page({
  chapterLabel:'结果分析', pageTitle:data.finding, titleKind:'claim',
  composition:'temporal-linked', notice:'排版示例，非科研结果'
})
await drawTimelineEvidence(resPage.s, resPage.skeleton.zones, k, data)
finish()
```

- **学校首尾**。fields 为本次工作目录中的字段对象，原始分段见[品牌文件](../assets/heu-brand.json)。键 15 为单段题名，16 为单段单位，13 和 14 分别为 3 段和 2 段的署名。保留原文分段以继承配色。未核实信息不虚构。演示可用 `{"15":["板面压力分析"],"13":["场合","：","组会"],"14":["排版示例，","非科研结果"]}`。导出前把实际 fields 保存为 UTF-8 JSON 用于比对。
- **页眉与正文解耦**。页眉方案定义在 [header-profiles.json](../assets/header-profiles.json) 并由 JS 端的 [header-profiles.mjs](../scripts/header-profiles.mjs) 与 Python 端的 [header_profiles_py.py](../scripts/header_profiles_py.py) 1∶1 镜像解析。传入 `header: 'heu-reference'`（默认候选）或 `'formal-academic'`，也可调用 `headerProfile(base, patch)` 定制参数。常规正文页推荐“章节标签 + 简短单行页题 + 校标”，并将共用工况、图注限定与完整结论分配到按需条件栏、图表标题和正文分析区；代码层面保留 `resolveHeader` 两阶段行数/高度/安全距兜底保护与 `HeaderFitError` 拒绝静默溢出。`assertNoHeaderCollision` 拦截声明的 `frame.areas` 与页眉/页脚的重叠（后续单独加入的正文图形对象仍须沿用返回的 `body` 区域并复查实渲）。未指定 `header` 时完全保留旧版 `journal`/`night`/`feature` 兼容行为。可选开发用边界测试见 [test_header_adaptation.mjs](../scripts/test_header_adaptation.mjs) 与 [render_js_header_regression.py](../scripts/render_js_header_regression.py)（由开发按需手动运行，`check_skill.py` 仅运行 Python 端检查，不自动运行 Node.js 脚本）。
- **统一纯白正文与九类可调用空间构图**。`defaultDirections` 包含三套纯白 `#FFFFFF` 正文起点（`journal`、`analytic`、`editorial`），所有表格表头与单元格均采用纯白 `#FFFFFF` 配深色文字与细线，历史 `night`/`feature` 仅保留供旧稿显式复现，默认选择器不启用。九类空间骨架（`hero-figure`、`condition-matrix`、`temporal-linked`、`paired-comparison`、`derivation-ladder`、`center-callout`、`literature-matrix`、`validation-stack`、`roadmap-swimlane`）由 [compositions.mjs](../scripts/compositions.mjs) 与 [compositions_py.py](../scripts/compositions_py.py) 双端实现，几何边界测试见 [test_compositions.mjs](../scripts/test_compositions.mjs)。
- **白底构图库生成源、纯白填充审计与跨平台中文字体检查**。仓库提供独立可复现的生成器 [build_calibration_deck.py](../scripts/build_calibration_deck.py)（分册模块 [calibration_slides_a.py](../scripts/calibration_slides_a.py) 与 [calibration_slides_b.py](../scripts/calibration_slides_b.py)），固定原生首尾母本、同一正式页眉 `heu-reference` 与 `#FFFFFF` 白底生成 11 页构图库 PPTX（含第 2/3 页同源双构图对照），并可由 [audit_white_deck.py](../scripts/audit_white_deck.py) 核验母版遮挡开关、形状、单元格与图表背景全为纯白，由 [build_gallery_sheets.py](../scripts/build_gallery_sheets.py) 从实渲单页合成总览。绘图前由 [calibration_assets.py](../scripts/calibration_assets.py) 的 `configure_cjk_font()` 自动检索可用 CJK 字体并拦截缺字警告。
- **重排或切换**。同一稿可多次调用 createDesign，使用独立的命名版式，不覆盖学校主题。每页给 frame 传入对象可改版。box 数组按左、上、宽、高填写。fields 为可选色块，rules 为可选横竖线，areas 为自定义命名图文区。用 null 撤去页码、区域或其他可选项，数组整体替换。只在有值时放 title、section、notice 等原生占位符。extra 的键可与 frame 中自定义文字位置对应。不要用空占位符占位置。校准示例的声明可以自由定位，但须可见。正文底色和非数据装饰固定为纯白，核对图表衬底与网格。
- **排内容**。自由指定图形范围，或将 rows、columns 用在局部。文本、表格、公式、图表数据和图例在相应页原生编辑。表格支持不同列宽、行高、数字列和单格强调。axes 只处理坐标范围、轴线、网格和底色，曲线名、颜色映射、单位、图例和点值从内容源传入。keepUnits 可给数字与单位加不换行空格，另传单位数组可替换默认单位表。仅用于普通正文。细看公式、百分号与科学记数法断行。
- **兼容旧稿**。createBandedLayout 及旧导入名 createAcademicLayout 保留章节横条稿的再生成能力。[早期场景函数](../scripts/defense-layout.mjs)配套早期示例。保留已用的接口不限制新稿设计。

## 比较同一材料的多种视觉版本

普通报告无需另做样张。需要比较不同页眉或不同正文风格时，用同一源生成同题多版，先按内容分组。把每处必须相同的分析、条件、限制等文本框命名为 `证据/标识`，在同题的各版沿用同一标识。**区分栏目型标题与结论型标题**：像“研究背景与意义”“研究方法”这类栏目型标题使用普通 `Title`，允许灵活命名；包含具体对象、工况、比较基准或定量判断的结论型标题（如“不同入水速度下……对比”“10 m/s 下峰值下降 13.2%”）须命名为 `结论标题/页题`（或 `titleKind: 'claim'`），纳入自动核对，避免换页眉或重排时丢失科学限定。运行[跨页检查](../scripts/compare_evidence.py)，按成品放映顺序给出实际页码。

```powershell
python -B -X utf8 scripts/compare_evidence.py "成品.pptx" --group 2 3 --require-text --require-claim-title
```

可用 `--prefix` 与 `--claim-prefix` 指定标记前缀，或加 `--require-claim-title` 强制校验结论型标题。脚本比较已标记文本、结论型标题、表格单元格、原生公式结构、嵌入图片与裁剪及说明、常规图表序列缓存、显式线色线型、**误差棒不确定性语义**（`c:errBars` 的误差类型 `fixedVal`/`percentage`/`stdDev`/`cust`、方向 `x`/`y`、正负侧 `both`/`plus`/`minus`、固定值与自定义正负误差数据）、数轴范围与内嵌工作簿单元格。误差棒的纯外观样式（如线色、线宽、端帽开关 `noEndCap`）允许随风格调整，但改变不确定性数值或类型必定报错。对象位置和先后不参与匹配，允许重新构图。回归验证见 [test_compare_evidence.py](../scripts/test_compare_evidence.py)。

同一份错误材料也会得到相同结果。这个检查不能证明科研正确、图例与面板配对、隐藏对象可见性、实际主题色或渲染质量。未标记文字、原始来源、备注、单位和标签要人工回查。另对照原始数值核验缓存和工作簿。按[选用与组合原则](directions.md#选用与组合原则)比较空间组织变化和阅读效果。

## 生成后检查

若导入导出导致模板转场、图片标记或字段样式丢失，可对从原生双页母本生成的草稿执行 restore。它要求形状和原图身份匹配，只写新文件，保留已编写的正文与备注。verify 按原始 XML 检查实际字段、首尾形状、图片和关系。两者都不替代渲染，尤其是母版、字体与图像显示。单独的演示工具若无法判定中文题名样式，应比对实际字体、色值、字号和画面。

```powershell
python -X utf8 scripts/template.py restore "草稿.pptx" --fields "字段.json" --output "还原首尾后.pptx"
python -X utf8 scripts/template.py verify "成品.pptx" --fields "字段.json"
python -X utf8 scripts/check_deck.py "成品.pptx"
python -X utf8 scripts/rehearse.py "成品.pptx" --main-end 6 --minutes 4 --evidence 2 3 4 5
.\scripts\preview.ps1 -Path "成品.pptx" -Engine PowerPoint -CheckText -Width 1920
```

对哈工程母本可加像素比对。用装有 Pillow 的 Python，在同一程序和尺寸下先导出双页母本与成品的首尾 PNG。传参顺序均为原图在前、成品在后。若原图来自登记过的 28 页原件，再加 `--original "原件.pptx"`。输出只排除内容实际变更的原字段框，框外差异或替换未显示会报错。先看差异位置，再检查框内是否挤压、溢出或遮挡。其他学校按真实区域比对。

```powershell
python -X utf8 scripts/template.py compare "成品.pptx" --fields "字段.json" --cover "原封面.png" "新封面.png" --closing "原结束.png" "新结束.png"
```

- [结构检查](../scripts/check_deck.py)按放映顺序检查引用、图片、表格、工作簿，列出正文中的原生公式和对象数。可加 `--pages 6` 核页数、`--workbooks` 要求常规图表带表、`--demo` 确认首尾之间每页有演示标记。参数由任务决定。无页数配额。越界检查考虑旋转，原模板两幅阴影图分别旋转 90°、270°，须看旋转后边界。外框不能证明内部文字或母版不冲突。
- [讲述检查](../scripts/rehearse.py)单传文件名可只读盘点。按本稿替换页码与时限。来源段标记不能证明出处正确，讲述预算不代表实测。
- Windows 上[导出预览](../scripts/preview.ps1)复制本地 PPTX，优先以 Microsoft PowerPoint 的 COM 接口打开独立只读副本。显式指定 PowerPoint 时核实应用身份，禁止静默切至 WPS。只关闭本次副本，返回图片目录。传入 -Engine PowerPoint -CheckText 后，导出时检测原生首尾之间常规文本框和表格单元格的 TextRange 实际宽高。超过容器 1.5 pt 会中止并指出对象。它不判断文字语义、图表内部排版、组合对象或公式显示效果。必须看单页和局部，发现问题后回写源或反馈并重做。以 ApplicationPath 判断实际渲染软件。校色、母版、原图、首尾、公式、图表和体量仍需[人工看图](design.md#九项验收)。


## 复现九类构图库

在技能根目录运行。使用已配好 Python 依赖、中文字体和桌面 Microsoft PowerPoint 的 Windows 环境。校准稿沿用 [解析数据](../scripts/calibration_assets.py)，普通制稿继续从材料及页面计划生成。将每次导出保存在新目录中，避免覆盖旧稿。

```powershell
$job = Join-Path ([IO.Path]::GetTempPath()) ('academic-nine-' + [guid]::NewGuid().ToString('N'))
$deck = "$job/nine.pptx"
python -B scripts/build_calibration_deck.py --output $deck --fields "$job/fields.json" --fig-dir "$job/figs"
if ($LASTEXITCODE) { throw '生成失败' }
python -B scripts/check_deck.py $deck --pages 11 --demo --workbooks
if ($LASTEXITCODE) { throw '请检查对象和数据' }
python -B scripts/audit_white_deck.py $deck
if ($LASTEXITCODE) { throw '请检查白底' }
$proof = & ./scripts/preview.ps1 -Path $deck -Engine PowerPoint -Width 1920 -CheckText -OutputRoot $job
$proof
python -B scripts/build_gallery_sheets.py --renders $proof.Directory --gallery "$job/gallery"
```

如需对照，用相同 PowerPoint 与导出宽度另渲旧稿，将上条命令追加 `--before $oldProof.Directory --pairs "$job/pairs"`。对九类校准稿运行 `python -B scripts/test_calibration_reflow.py $oldDeck $deck`，比较原生点列、工作簿、误差棒、公式和表格，重绘部分再查解析式。该测试限定于此演示，普通用户稿件按其原始材料核对。

按 P04、P06、P10、P08、P07 顺序打开前后完整单页。先看坐标围成的实际绘图区、符号和标签，再看图旁分析与通道留白。逐页检查其余页后再看总览。文字边界通过也可能有小图、小字或空槽。回到同一材料源或原有反馈文件回修，重新导出，核准后把同一目录的 `pages/`、`white-compositions.png`、`calibration-overview.png`、`same-content-compositions.png` 一起同步到 [图库](directions.md#九类实渲单页)。只公开可共享的自制演示。
