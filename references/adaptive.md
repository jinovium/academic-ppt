# 从研究材料到可编辑 PowerPoint

## 先读材料

从[白底确认图](design.md)及[原生实渲示例](gallery/approved-white.png)理解证据量与邻接。普通页不追加固定总结横条。将完整判断、支撑它的数量级和适用边界放在对应图、表、公式旁。图和分析都少时标明资料缺口。不要为凑图组重复内容。

由 Codex 直接完成以下判断。普通用户提供材料、目标、时长及必要约束即可。不要让用户填表、选编号或逐页指挥位置。已明确指定布局时尊重指定。重要对应关系核不到，先处理可确认的内容，再集中问影响结论的缺口。

1. 浏览材料目录，实际打开候选图。对论文，读方法、图题、各子图说明和引用该图的段落，记录页码及图号。对于视频核对帧时刻、视角和相邻状态。逐图确认所画变量、单位、坐标方向、范围、色标、尺寸、测点、局部位置与不可裁掉的标注。文件名只能作为线索。
2. 明确要回答的问题，找一组能回答它的主证据，再配支撑读数、计算过程、比较基准、分析和局限。把缺失与不确定性写在图旁。核不准时刻、标定或方案的图不得混入定量对照。资料不足可以少放图，禁止重复或补造。
3. 标记同一变量和比较关系。六张图可能是单方案六时刻，也可能是两个方案各三种速度。前者须按真实时刻和曲线相联，后者要核对行列因素和每个交点。测点几何、区域放大与方程须有相同符号、定位和方向。没有可比依据时分开说明。
4. 运行 [academic_deck.py](../scripts/academic_deck.py) 的 inspect 清点图片宽高、像素和摘要。检查压缩、图中文字、细节与边缘。分辨率不足先回到用户给的矢量图、原图或数据。确认等价的不同分辨率版本才可放入 equivalents。保留科学颜色、原比例和完整范围。默认无裁切，若确需去边，另存仅去空白的派生文件并记录与原图的关系。放大局部须保留全图与定位。
5. 在[九类结构](directions.md)中按证据关系选型。对密集混合页，比较两三个候选，先排除漏证据、错配和标注难读的，再看主次、留白、转场。不靠持续缩字。保持同组图序及尺度，切到机理解释等新问题时可换结构。每页按真实材料更新主次和比例。

## 内容源与执行计划

新建本地稿可用以下入口。brief.json 是 Codex 整理的内部内容源，例见[自制解析材料的内容源](../examples/pressure/brief.json)。有既有生成器时就地接入同一计划，保留唯一生成源。原始论文和科研图不上传。普通制稿使用 Python 3.10+、python-pptx、Pillow。仅生成演示材料需要 NumPy 2、Matplotlib 和中文字体。

- 顶层 root 相对内容源指定素材目录。fields 沿用[学校模板字段](production.md#模板处理)的原分段，header 默认 heu-reference。仅演示稿使用 demo。pages 按讲述顺序组织。
- 每页写 id、chapter、title、question、source、analysis。analysis 是由短标签与完整判读构成的二元数组列表，覆盖比较、解释及边界。补充 primary、conditions、figureTitle、seconds、cue 和必要的 credit。结论型标题用 titleKind 为 claim。素材角色与来源先由 Codex 核实，脚本不推测图像内容。
- images 每项给 file，可附 caption、role、detailPx（最细关键字符在原图的像素高度）、equivalents。低清材料自动限制放大，unknown 写出缺失信息。几何主图 role 为 geometry 或 apparatus，细节为 detail，资料不全的独立片段为 fragment。单幅现象或宽幅机理图可配辅助表或曲线。
- 连续帧用数值 time、页级 timeUnit，曲线 x.unit 与之匹配。单响应曲线标记 markFrames 时，只标已有原始采样点。工况图给 row 和 column，需要顺序时给 rows、columns，可加 columnNotes。独立色标使用 scale.file。连续页标相同 group 和可比 range，保留同一物理范围、标签和图框。双方案逐项比较给 pair 和 side。明确的两维关系优先，额外时间维可拆成连续比较页。
- 对需要解释阶段的时序页，phases 每段填写 start、end 与 label，起止时刻须实际存在，区间同排且不重叠。时间点密度可不同，图间距不能读作等时距。单张响应图可配 chartNotes，格式同 analysis，按真实内容分别估高。labelAt 是 charts 内的原始采样横坐标，用于给单系列图绑定数值，提供两轴 unit。tableHeading 按需启用图组定量表题。仅共用已核实相同的变量、单位、方向、量程和空间范围，若提供 variable、unit、limits、extent、palette 则逐项检查，范围不同分开呈现。
- 方程按 equations 中的 title、math、meaning 和按需 note 依次组织。使用线性数学表达式，x_c 和 p_{max} 等转为原生下标。图与步骤依序配对，参数表与末步相邻。analysisSteps 可把各段分析分配给从 1 开始的步骤，允许同一步多段。复杂分式、积分等可沿用[原生公式构造](../scripts/calibration_slides_b.py)扩充相同制稿源，不把原图截成整页。原生表 table.rows 含表头，也可从 csv 按 columns 的列名、显示题、数字格式及 select 提取。图表 charts 从原始 CSV 取数，填写 title、带单位的轴名 label、min、max、step、横轴 key 和 series 的 key、name、color。code 标识变量，跨页保持线型与颜色。缺测值先核查，分段处理，不擅自连线填补。
- 文献比较用 table 并注明逐行来源。验证页第一图含基准与计算值，第二图如有残差须同轴，统计表按需。路线页用 stages 和 lanes，各行依次给任务、各阶段动作与依赖、交付物。指定构图时才显式给 composition 和 basis。复杂组合可在原有入口组合分区，超出快捷入口支持范围时保留完整证据，不要删材料迁就接口。
- [page_planner.py](../scripts/page_planner.py) 生成 plan.json 和同名简版 Markdown。每页含任务、条件、主证据、来源、kind、area、options、选型依据和核查项。脚本根据坐标与图表文字占用试排网格，按长宽比与细节可读性分配面积，以表格实际内容估算列宽。缺少可选模块会让出空间。build 直接读取该计划，核对素材摘要，再绘制原生对象。相对路径以计划目录为准，计划是生成物，不另维护正文副本。
- JS 既有项目可用 `kit.page({plan: p, header: spec.header})` 获取同一计划的 skeleton、compositionArea 和完整 body。条件行按 p.conditionHeight 放在 body 顶端。已有调用可继续用 compositionOpts。Python 通过 `compose_body(p['kind'], p['area'], options=p['options'])` 得到同一分区。分数从 0 到 1，间距使用 1280 × 720 设计坐标，分行列权重取正数。具体参数例见[双端回归](../scripts/test_adaptive_compositions.mjs)。

## 空间与回修

- 条件、图注、分析与图表同时参与排版。正文以可用字体度量，缺微软雅黑时采用宽度估算，须在投放环境复核。计划和绘制共用分行、行距、段间距和表格估高。图组 fit 记录最小实际图像尺寸和文字所需、可用高度。表格列宽、组内锁定与渲染反馈应用后重新检查。超出容量要回修，不能将仅有日志警告的稿件当作通过。
- 双端 bottom 为 false 时回收可选下区。单条响应图按实需分配 curveNotesShare。兼容参数 summary、summaryTable、footer 可以承载实质资料，保留其内容，不能按名称清空。页脚只放必要来源、演示声明和页码。若没有表格、辅助图或图注，省去对应区域。
- 若原始材料更改，回到唯一内容源重新核查。若只有文字或图拥挤，先调相邻关系、行列、图高与间距，消除重复，换结构或加带定位的局部放大。仍不足时拆为独立问题，复核页数与净时长。不要逐次缩字。

## 生成、实渲和修正

以下命令从技能根目录执行。前四条仅用于复现公开示例，真实任务改用独立工作目录和实际材料。

```powershell
$job = Join-Path $env:TEMP ("academic-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $job | Out-Null
Copy-Item examples/pressure/*.json $job
python -B scripts/pressure_materials.py "$job/materials"
python -B scripts/academic_deck.py inspect "$job/materials"
python -B scripts/academic_deck.py plan "$job/brief.json" --output "$job/plan.json"
python -B scripts/academic_deck.py build "$job/plan.json" --output "$job/draft.pptx"
$draft = & ./scripts/preview.ps1 -Path "$job/draft.pptx" -Engine PowerPoint -CheckText -Width 1920
$draft
```

逐页打开完整 PNG，再局部检查小字、标注和图表，最后看整稿总览。按[白底确认图](design.md)和[实渲校准页](gallery/approved-white.png)对照信息分量及图文关系，保持纯白画布和正式页眉。核实条目足量、读图次序、低清说明、原生公式下标、图轴、曲线近重合处、单位、色条、点位、页边及脚注。密集图切勿只看总览。PowerPoint 原生图表的轴题和图例会进一步挤占绘图区，优先增高图表区。回看正文及模板字段是否换行压住相邻项。

按[稀疏页回修](design.md#稀疏页回修)复核。对照[对应的完整单页](directions.md#九类实渲单页)，特别检查等比放入后的有效绘图区、编号留宽、合并图例、行高与相邻分析。只把有依据的解释写入原内容源。

普通稿在规划和绘制时共用图框与文字测量。单张竖图没有辅助表和曲线时可在主图区内并排放分析，计划中的 `analysisShare` 表示图旁说明在扣除间距后的宽度份额。它是 Python 入口的内部细分。推导页按公式、含义、注释和配图逐步估高。文献表和泳道按换行计算列宽或行高，轻量页面会在能放下时提高字号，计划中以 `readingPt` 记录。已有人工指定的几何及同组比较优先，放不下就调整证据组织后重做。

改文意、标注或新增原始证据时改 brief。尺寸调整写入按页面 id 组织的[反馈记录](../examples/pressure/feedback.json)，包括 reason 和可选 options、widths 或改选的 kind。组内比例改在组首页，后页继承。根据实页决定是否需要反馈，重新运行 plan 和 build，避免手工改成品后计划失效。输出使用新文件名。

```powershell
python -B scripts/academic_deck.py plan "$job/brief.json" --feedback "$job/feedback.json" --output "$job/plan.json"
python -B scripts/academic_deck.py build "$job/plan.json" --output "$job/final.pptx"
$proof = & ./scripts/preview.ps1 -Path "$job/final.pptx" -Engine PowerPoint -CheckText -Width 1920
$proof
python -B scripts/test_adaptive_output.py "$job/plan.json" "$job/final.pptx" --renders $proof.Directory
python -B scripts/check_deck.py "$job/final.pptx" --pages 8 --demo --workbooks
python -B scripts/audit_white_deck.py "$job/final.pptx"
python -B scripts/rehearse.py "$job/final.pptx" --main-end 8 --minutes 6 --evidence 2 3 4 5 6 7
```

正式稿按实际页数、时间和证据页填写，移除 --demo。按[制作与检查](production.md)复核首尾、原始材料和引用，逐页再看最终版本。[计划回读](../scripts/test_adaptive_output.py)核对本入口生成的对象、图序、图框、表、曲线和预览文件，不能判断所有字形、语义或科学结论。若 COM 注册被兼容程序占用，启动 Microsoft PowerPoint 后重试并核对 ApplicationName 与 ApplicationPath。若无法实渲，标明视觉验收未完成。
