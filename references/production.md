# 本地制作与复核

所有相对路径从本技能目录解析。沿用用户指定的制稿工具或已有生成源。以下是本地 PPTX 的一条可复用路径。不将输出存回技能目录，也不要求每次另做六页校准。在线文稿遵循相应工具的保存与导出流程。

## 模板处理

用 Python 3.9 以上运行[模板工具](../scripts/template.py)。inspect 只读，适用于 PPTX、POTX，列出页序、实际画布、首尾对象和整稿显式填充/字体。输出可能有姓名，只在本地使用。再看原始渲染图，核对真实使用的色彩、字段和结束页位置。不要用出现次数代替核验。

```powershell
python -X utf8 scripts/template.py inspect "学校原稿.pptx"
```

默认路径从 [HEU 双页母本](../assets/heu-bookends.pptx)导入，先保留两页，新增正文后将末页移到最后。原生首尾不得重画。学校改版或用户另给原稿时，直接适配其原有对象，勿对其他模板运行 HEU 专用还原。重排旧稿保留当次指定的首尾及内容范围。

## 内容排版

优先沿用用户已有工具和唯一生成源。以下展示在本地演示环境中如何把内容与视觉选择分开。通过调用方提供的模块地址导入[学校首尾与几何工具](../scripts/academic-layout.mjs)和[视觉设计函数](../scripts/visual-design.mjs)。runtime 来自演示环境的 @oai/artifact-tool，slots 来自 native_layout_slots.mjs。用支持 structuredClone 的 Node.js 运行。没有这些依赖时在指定工具中直接执行同样的设计判断。所有字号以 pt 指定，示例位置按 1280 × 720 的设计坐标给出。

```js
const {openHeu, rows, columns} = await import(layoutURL)
const {design, createDesign, keepUnits, headerProfiles} = await import(visualURL)
const {p, cover, closing, finish} = await openHeu(runtime, fields)

// 页眉规范与正文设计分开配置：默认候选 'heu-reference'，可选 'formal-academic' 或自定义 profile。
const paper = design('journal', {name:'方法核对', header:'heu-reference', roles:{prose:{pt:16.5}}})
const k = createDesign(p, slots, paper, {logoImage})
const {s, body, header} = k.page({
  chapterLabel:data.chapter, pageTitle:data.question, titleKind:'rubric',
  notice:'排版示例，非科研结果'
})
const [left,right] = columns(body,[3,2],24)
const [values,notes] = rows(right,[3,2],14)
await drawGeometry(s,left,data.geometry)
k.table(s,values,data.weights,data.parameters,{numeric:data.numberColumns})
k.text(s,'证据/assumption',keepUnits(data.assumption),notes,'prose')
// 同一演示下可保持纯白底 #FFFFFF，通过另一正文方向（analytic/editorial）与 formal-academic 页眉切换构图。
const analytic = createDesign(p, slots, design('analytic', {header:'formal-academic'}), {logoImage})
const result = analytic.page({
  chapterLabel:'结果分析', pageTitle:data.finding, titleKind:'claim', notice:'排版示例，非科研结果'
})
await drawEvidence(result.s,result.body,analytic,data)
// 在所有页面完成后执行一次，再按当前环境要求导出并复核。
finish()
```

- **学校首尾**。fields 为本次工作目录中的字段对象，原始分段见[品牌文件](../assets/heu-brand.json)。键 15 为单段题名，16 为单段单位，13 和 14 分别为 3 段和 2 段的署名。保留原文分段以继承配色。未核实信息不虚构。演示可用 `{"15":["板面压力分析"],"13":["场合","：","组会"],"14":["排版示例，","非科研结果"]}`。导出前把实际 fields 保存为 UTF-8 JSON 用于比对。
- **页眉与正文解耦**。页眉方案定义在 [header-profiles.json](../assets/header-profiles.json) 并由 JS 端的 [header-profiles.mjs](../scripts/header-profiles.mjs) 与 Python 端的 [header_profiles_py.py](../scripts/header_profiles_py.py) 1∶1 镜像解析。传入 `header: 'heu-reference'`（默认候选）或 `'formal-academic'`，也可调用 `headerProfile(base, patch)` 定制参数。常规正文页推荐“章节标签 + 简短单行页题 + 校标”，并将共用工况、图注限定与完整结论分配到按需条件栏、图表标题和正文分析区；代码层面保留 `resolveHeader` 两阶段行数/高度/安全距兜底保护与 `HeaderFitError` 拒绝静默溢出。`assertNoHeaderCollision` 拦截声明的 `frame.areas` 与页眉/页脚的重叠（后续单独加入的正文图形对象仍须沿用返回的 `body` 区域并复查实渲）。未指定 `header` 时完全保留旧版 `journal`/`night`/`feature` 兼容行为。可选开发用边界测试见 [test_header_adaptation.mjs](../scripts/test_header_adaptation.mjs) 与 [render_js_header_regression.py](../scripts/render_js_header_regression.py)（由开发按需手动运行，`check_skill.py` 仅运行 Python 端检查，不自动运行 Node.js 脚本）。
- **统一纯白正文与多样构图**。`defaultDirections` 包含三套纯白 `#FFFFFF` 正文方向（`journal`、`analytic`、`editorial`），表格统一采用白底细线、正文用深色文字、校色 `#004EA2` 仅作标题/编号/细线/图例与重点标注；历史 `night`/`feature` 仅留作兼容旧稿入口，默认不启用。正文在 `body` 区域内可自由使用多图矩阵、主图加局部放大、公式与几何并置、曲线与表格联动、非对称分栏或阶段路线。
- **校准生成源与跨平台中文字体检查**。仓库提供独立可复现的 Python 校准生成器 [build_calibration_deck.py](../scripts/build_calibration_deck.py)，可直接加载原生首尾母本与 `header-profiles.json`，生成全部正文统一纯白 `#FFFFFF`、单行短页题、覆盖两套页眉同内容难页对照和六类正文构图的可编辑 PPTX（含原生图表工作簿、合成误差棒、OMML 公式和讲者备注），严格区分闭式解析计算、数值积分与合成趋势示例。绘图前由 [calibration_assets.py](../scripts/calibration_assets.py) 的 `configure_cjk_font()` 自动检索 Windows/macOS/Linux 可用中文字体（亦支持 `--font` 或环境变量 `ACADEMIC_PPT_CJK_FONT` 显式传入字体名或 `.ttf/.otf/.ttc` 路径），逐字符核查中英文与数学符号字形覆盖并拦截 Matplotlib 缺字警告；缺失中文字体或字形时直接报错中止，不静默输出缺字方框图。
- **重排或切换**。同一稿可多次调用 createDesign，使用独立的命名版式，不覆盖学校主题。每页给 frame 传入对象可改版。box 数组按左、上、宽、高填写。fields 为可选色块，rules 为可选横竖线，areas 为自定义命名图文区。用 null 撤去页码、区域或其他可选项，数组整体替换。只在有值时放 title、section、notice 等原生占位符。extra 的键可与 frame 中自定义文字位置对应。不要用空占位符占位置。校准示例的声明可以自由定位，但须可见。改变底色时一并检查字色、图表衬底与网格。
- **排内容**。自由指定图形范围，或将 rows、columns 用在局部。文本、表格、公式、图表数据和图例在相应页原生编辑。表格支持不同列宽、行高、数字列和单格强调。axes 只处理坐标范围、轴线、网格和底色，曲线名、颜色映射、单位、图例和点值从内容源传入。keepUnits 可给数字与单位加不换行空格，另传单位数组可替换默认单位表。仅用于普通正文。细看公式、百分号与科学记数法断行。
- **兼容旧稿**。createBandedLayout 及旧导入名 createAcademicLayout 保留章节横条稿的再生成能力。[早期场景函数](../scripts/defense-layout.mjs)配套早期示例。保留已用的接口不限制新稿设计。

## 比较同一材料的多种视觉版本

普通报告无需另做样张。需要比较不同页眉或不同正文风格时，用同一源生成同题多版，先按内容分组。把每处必须相同的分析、条件、限制等文本框命名为 `证据/标识`，在同题的各版沿用同一标识。**区分栏目型标题与结论型标题**：像“研究背景与意义”“研究方法”这类栏目型标题使用普通 `Title`，允许灵活命名；包含具体对象、工况、比较基准或定量判断的结论型标题（如“不同入水速度下……对比”“10 m/s 下峰值下降 13.2%”）须命名为 `结论标题/页题`（或 `titleKind: 'claim'`），纳入自动核对，避免换页眉或重排时丢失科学限定。运行[跨页检查](../scripts/compare_evidence.py)，按成品放映顺序给出实际页码。

```powershell
python -B -X utf8 scripts/compare_evidence.py "成品.pptx" --group 2 3 --group 4 5 --require-text
```

可用 `--prefix` 与 `--claim-prefix` 指定标记前缀，或加 `--require-claim-title` 强制校验结论型标题。脚本比较已标记文本、结论型标题、表格单元格、原生公式结构、嵌入图片与裁剪及说明、常规图表序列缓存、显式线色线型、**误差棒不确定性语义**（`c:errBars` 的误差类型 `fixedVal`/`percentage`/`stdDev`/`cust`、方向 `x`/`y`、正负侧 `both`/`plus`/`minus`、固定值与自定义正负误差数据）、数轴范围与内嵌工作簿单元格。误差棒的纯外观样式（如线色、线宽、端帽开关 `noEndCap`）允许随风格调整，但改变不确定性数值或类型必定报错。对象位置和先后不参与匹配，允许重新构图。回归验证见 [test_compare_evidence.py](../scripts/test_compare_evidence.py)。

同一份错误材料也会得到相同结果。这个检查不能证明科研正确、图例与面板配对、隐藏对象可见性、实际主题色或渲染质量。未标记文字、原始来源、备注、单位和标签要人工回查。另对照原始数值核验缓存和工作簿。按[实页比较办法](directions.md#比较时怎样判断是否成功)比较风格变化和阅读效果。

## 生成后检查

若导入导出导致模板转场、图片标记或字段样式丢失，可对从原生双页母本生成的草稿执行 restore。它要求形状和原图身份匹配，只写新文件，保留已编写的正文与备注。verify 按原始 XML 检查实际字段、首尾形状、图片和关系。两者都不替代渲染，尤其是母版、字体与图像显示。单独的演示工具若无法判定中文题名样式，应比对实际字体、色值、字号和画面。

```powershell
python -X utf8 scripts/template.py restore "草稿.pptx" --fields "字段.json" --output "还原首尾后.pptx"
python -X utf8 scripts/template.py verify "成品.pptx" --fields "字段.json"
python -X utf8 scripts/check_deck.py "成品.pptx"
python -X utf8 scripts/rehearse.py "成品.pptx" --main-end 6 --minutes 4 --evidence 2 3 4 5
.\scripts\preview.ps1 -Path "成品.pptx" -Width 1920
```

对哈工程母本可加像素比对。用装有 Pillow 的 Python，在同一程序和尺寸下先导出双页母本与成品的首尾 PNG。传参顺序均为原图在前、成品在后。若原图来自登记过的 28 页原件，再加 `--original "原件.pptx"`。输出只排除内容实际变更的原字段框，框外差异或替换未显示会报错。先看差异位置，再检查框内是否挤压、溢出或遮挡。其他学校按真实区域比对。

```powershell
python -X utf8 scripts/template.py compare "成品.pptx" --fields "字段.json" --cover "原封面.png" "新封面.png" --closing "原结束.png" "新结束.png"
```

- [结构检查](../scripts/check_deck.py)按放映顺序检查引用、图片、表格、工作簿，列出正文中的原生公式和对象数。可加 `--pages 6` 核页数、`--workbooks` 要求常规图表带表、`--demo` 确认首尾之间每页有演示标记。参数由任务决定。无页数配额。越界检查考虑旋转，原模板两幅阴影图分别旋转 90°、270°，须看旋转后边界。外框不能证明内部文字或母版不冲突。
- [讲述检查](../scripts/rehearse.py)单传文件名可只读盘点。按本稿替换页码与时限。来源段标记不能证明出处正确，讲述预算不代表实测。
- Windows 上[导出预览](../scripts/preview.ps1)复制本地 PPTX，以 WPS 演示或 PowerPoint 的 COM 接口打开独立只读副本。只关闭本次副本，返回图片目录。可传 -OutputRoot、-Width、-Engine。以 ApplicationPath 判断实际渲染软件。校色、母版、原图、首尾、公式、图表和体量仍需[人工看图](design.md#九项验收)。
