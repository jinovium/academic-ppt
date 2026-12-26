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
const {design, createDesign, keepUnits} = await import(visualURL)
const {p, cover, closing, finish} = await openHeu(runtime, fields)

// 片段中 data、fields、drawGeometry 和 drawEvidence 来自本稿唯一生成源。
const paper = design('journal', {name:'参数核对', roles:{prose:{pt:17}}})
const k = createDesign(p, slots, paper)
const {s, areas} = k.page({title:data.question, section:data.section})
const [left,right] = columns(areas.body,[3,2],28)
const [values,notes] = rows(right,[3,2],16)
await drawGeometry(s,left,data.geometry)
k.table(s,values,data.weights,data.parameters,{numeric:data.numberColumns})
k.text(s,'证据/assumption',keepUnits(data.assumption),notes,'prose')
// 按材料继续添加公式、说明、来源和讲者备注。
// 同一演示可改用另一设计。这里省去页码。
const contrast = createDesign(p, slots, 'night')
const result = contrast.page({title:data.finding, frame:{page:null}})
await drawEvidence(result.s,result.areas,contrast,data)
// 在所有页面完成后执行一次，再按当前环境要求导出并复核。
finish()
```

- **学校首尾**。fields 为本次工作目录中的字段对象，原始分段见[品牌文件](../assets/heu-brand.json)。键 15 为单段题名，16 为单段单位，13 和 14 分别为 3 段和 2 段的署名。保留原文分段以继承配色。未核实信息不虚构。演示可用 `{"15":["板面压力分析"],"13":["场合","：","组会"],"14":["排版示例，","非科研结果"]}`。导出前把实际 fields 保存为 UTF-8 JSON 用于比对。
- **选择或自创**。design 接受已有实例名加覆盖项，也接受完全自写的设计对象。没有默认外观。每个设计可定义 name、paper、rule、accent、roles、frame、table 和 chart。roles 按用途定义 font、pt、ink、bold 等。可参考三个实例的字段结构。只用到文字时不必提供表格和图表样式。可对同页的题、标签、数字、公式各自设字。相同名称的角色在别处可有另一种外观。
- **重排或切换**。同一稿可多次调用 createDesign，使用独立的命名版式，不覆盖学校主题。每页给 frame 传入对象可改版。box 数组按左、上、宽、高填写。fields 为可选色块，rules 为可选横竖线，areas 为自定义命名图文区。用 null 撤去页码、区域或其他可选项，数组整体替换。只在有值时放 title、section、notice 等原生占位符。extra 的键可与 frame 中自定义文字位置对应。不要用空占位符占位置。校准示例的声明可以自由定位，但须可见。改变底色时一并检查字色、图表衬底与网格。
- **排内容**。自由指定图形范围，或将 rows、columns 用在局部。文本、表格、公式、图表数据和图例在相应页原生编辑。表格支持不同列宽、行高、数字列和单格强调。axes 只处理坐标范围、轴线、网格和底色，曲线名、颜色映射、单位、图例和点值从内容源传入。keepUnits 可给数字与单位加不换行空格，另传单位数组可替换默认单位表。仅用于普通正文。细看公式、百分号与科学记数法断行。
- **兼容旧稿**。createBandedLayout 及旧导入名 createAcademicLayout 保留章节横条稿的再生成能力。[早期场景函数](../scripts/defense-layout.mjs)配套早期示例。保留已用的接口不限制新稿设计。

## 比较同一材料的多种视觉版本

普通报告无需另做样张。需要比较时，用同一源生成同题多版，先按内容分组。把每处必须相同的分析、条件、限制等文本框命名为 `证据/标识`，在同题的各版沿用同一标识。标题、导航和其他应当自由变化的文字不用该前缀。运行[跨页检查](../scripts/compare_evidence.py)，按成品放映顺序给出实际页码。下面每组分别对应三张方法页、三张结果页。

```powershell
python -B -X utf8 scripts/compare_evidence.py "成品.pptx" --group 2 4 6 --group 3 5 7 --require-text
```

可用 `--prefix` 提供其他标记。比较已标记文本、表格单元格、原生公式结构、嵌入图片与裁剪及说明、常规图表序列缓存、显式线色线型、数轴范围与内嵌工作簿单元格。对象位置和先后不参与匹配，允许重新构图。图片重新编码、公式重新分段、参数表转置等会报告差异，逐项判断。外部链接和无法解析的图表需要独立核实。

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
