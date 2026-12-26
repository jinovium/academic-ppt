# 本地制作与复核

所有相对路径从本技能目录解析。沿用用户指定的制稿工具或已有生成源。以下是本地 PPTX 的一条可复用路径。不将输出存回技能目录，也不要求每次另做六页校准。在线文稿遵循相应工具的保存与导出流程。

## 模板处理

用 Python 3.9 以上运行[模板工具](../scripts/template.py)。inspect 只读，适用于 PPTX、POTX，列出页序、实际画布、首尾对象和整稿显式填充/字体。输出可能有姓名，只在本地使用。再看原始渲染图，核对真实使用的色彩、字段和结束页位置。不要用出现次数代替核验。

```powershell
python -X utf8 scripts/template.py inspect "学校原稿.pptx"
```

默认路径从 [HEU 双页母本](../assets/heu-bookends.pptx)导入，先保留两页，新增正文后将末页移到最后。原生首尾不得重画。学校改版或用户另给原稿时，直接适配其原有对象，勿对其他模板运行 HEU 专用还原。重排旧稿保留当次指定的首尾及内容范围。

## 内容排版

在可用的本地演示环境中，把 [academic-layout.mjs](../scripts/academic-layout.mjs) 作为唯一制稿入口脚本的依赖。它只提供排版函数。runtime 来自当前演示文稿环境的 @oai/artifact-tool，slots 来自该环境的 native_layout_slots.mjs。路径由调用端提供，不猜设备目录。使用其他工具时在原流程按[实图比例](design.md)完成。

```js
const {openHeu, createAcademicLayout, regions, columns, rows, inset} = await import(layoutURL)
const {p, cover, closing, finish} = await openHeu(runtime, fields)
const k = createAcademicLayout(p, slots, chapters, {subject, navigation: 'auto'})
const {s, body} = k.page({chapter, title, aside, conditions, source})
const [principal, support] = regions(body, 'primary', {weights:[62,38]})
const figureArea = k.panel(s, figureTitle, principal)
const [criteria, analysis] = rows(support, [56,44])
k.table(s, criteria, widths, dataRows)
k.text(s, '分析', analysisText, inset(analysis), 16, {emphasis: emphasisWords})
// 将具有可核实图注、来源和尺度的研究图或可编辑图表放入 figureArea。
// 按同样的内容判断补齐其余页和备注，再一次性执行 finish() 并导出。
finish()
```

- **首尾**。fields 是本机工作区里的字段对象，原始文字分段见[品牌文件](../assets/heu-brand.json)。键 15 为单段题名，16 为单段单位，13 和 14 分别为 3 段和 2 段的署名。保留分段以继承原配色，未核实信息不填虚构身份。演示可用 `{"15":["板面压力分析"],"13":["场合","：","组会"],"14":["排版示例，","非科研结果"]}`。仅为校准示例，切勿套用身份文案。导出前把实际 fields 保存为 UTF-8 JSON 用于比对。
- **页头**。chapters 用真实章名。导航 auto 按章数与宽度用单行标签、当前章或省略，可覆盖为 tabs、section、none。aside、conditions、source 和 tag 按材料选用。长题可减小侧注区域或撤去侧注。条件栏按内容估计宽度，过长先借用相邻余量。出现换行就改写或将专属条件移到对应图旁，保持字号。校准任务可在配置中传入 notice，让需要标记的内页固定显示演示性质。头部位置、字体、页码和章栏在命名版式中维护，文字、数据和解释在正文中编辑。
- **分区**。在 1280 × 720 设计空间混用 rows 与 columns。regions 的 comparison、sequence 按实际 count 或 weights 排等权或不等权组，primary、mechanism、process、joint、overview、progress 提供不同起点。axis 可选 x 或 y。切勿只凭页名套三栏。连续对比保持顺序。
- **内容**。panel 返回扣掉模块标题的剩余画幅，sub 可设浅色次标题。matrix(slide, area, 列名数组, 行名数组) 返回二维图位，行列标签可编辑。按顺序逐个放入等比原图，不裁去坐标。table 的 widths 是列宽权重，dataRows 含表头，缺测需说明。text 的 emphasis 只强调原文中的关键词。符号、公式、流程、曲线和来源仍从实际材料构建，不会由空格子自动生成。
- **兼容**。早期场景样例和 [旧版辅助函数](../scripts/defense-layout.mjs)仅供维护原稿、目录和讲述节奏。新正文以本页入口与确认图为准，不从旧例复制版心或删去分析。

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
