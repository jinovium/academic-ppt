# 学术报告与答辩 PPT

个人 Codex 技能 `$academic-ppt`。按研究问题编排学术汇报、会议报告和答辩。默认保留哈尔滨工程大学原生封面与结束页，**所有正文页画布及非数据装饰背景统一采用纯白 `#FFFFFF`**（无整页深色、米色暖底、渐变、背景纹理、彩色大侧栏或有色卡片底），页眉采用正式学术规范（默认 `heu-reference`，可选 `formal-academic`）且优先简短单行页题；正文在统一纯白底下通过主体分区、主次比例、跨栏关系与阅读次序实现多样空间构图。研究工况、单位、误差不确定性、变量编码、数据来源与适用边界保持充分且可追溯。

[技能入口](SKILL.md)　[场景](references/scenes.md)　[白底构图选择](references/directions.md)　[内容与骨架](references/layouts.md)　[视觉与验收](references/design.md)　[制作与比对](references/production.md)　[科研核对](references/evidence.md)

## 直接用材料制稿

> 用 $academic-ppt 把附上的论文、原图和数据做成 6 分钟组会报告，重点解释测点压力和整板合力为什么不同步。用 PowerPoint 逐页检查，交付可编辑稿。

由 Codex 读原文、图注和图像，记录问题与证据关系，自动选型、生成并复看页面。无需提供版式编号或图片坐标。见[操作与复现](references/adaptive.md)、[示例内容](examples/pressure/brief.json)和[渲染修正](examples/pressure/feedback.json)。这组自制材料包括竖幅几何图、低清片段、原生方程与表格、六帧时序、连续工况对照和通栏机理图。

### 白底实页校准

[移动压力脊的自制解析材料与独立积分核对](scripts/pressure_materials.py)配合 [academic_deck.py](scripts/academic_deck.py) 生成下方校准页和六页正文。时间分段、峰值和表格可回查，分析段与对应图表相邻，不附固定总结横条。每项任务按研究材料决定内容数量。参考图只用于视觉与信息组织，不提供科研数据或学校资产。

![阶段、曲线、表格和图旁分析的 PowerPoint 实渲](references/gallery/approved-white.png)

![六页正文，来自 Microsoft PowerPoint 实际导出](references/gallery/adaptive.png)

## 统一纯白底下的九类正文空间构图库

![统一纯白底 #FFFFFF 与固定学校页眉下的九类正文空间构图库（附原生首尾页），含闭式解析计算、复合梯形积分与合成误差棒的排版示例](references/gallery/white-compositions.png)

## 同源科研证据的两种空间组织对照

![同一份解析压力场、双时间曲线、三线定量表与分析在多工况矩阵与时序联动两种构图下的对照，纯白底 #FFFFFF](references/gallery/same-content-compositions.png)

九类构图库及双构图对照单独用回归入口 [build_calibration_deck.py](scripts/build_calibration_deck.py) 配合 [compositions_py.py](scripts/compositions_py.py)（与 JS 端 [compositions.mjs](scripts/compositions.mjs) 一一对应）生成并经 PowerPoint 实渲导出。仅供结构参照的 9 张正文样页固定同一学校页眉与 `#FFFFFF` 白底，涵盖**多工况矩阵、时序联动、主图统领、双方案逐项对照、公式推导阶梯、中心示意展开、文献证据矩阵、验证纵向对齐、技术路线泳道**九种不同空间骨架，含原生可编辑图表工作簿、误差棒、OMML 公式与纯白细线表格，并经 [audit_white_deck.py](scripts/audit_white_deck.py) 与 [compare_evidence.py](scripts/compare_evidence.py) 核验。

## 调用示例

> 用 $academic-ppt 把所附论文、曲线数据和原图做成 12 分钟学术报告，重点解释不同工况对测压结果的影响。

> 用 $academic-ppt 重排这份答辩 PPT，保持研究内容、数据、出处、讲者备注和学校首尾页。所有正文改为纯白底与白底细线表，按每页证据关系重新设计主体分区与读图顺序，同组比较页沿用统一变量编码，另存并逐页检查。

## 保存与维护

仓库根目录即技能目录。本机安装副本跟踪 `main`。另一台已获访问权的设备可将仓库克隆到用户的 `.codex/skills/academic-ppt` 空目录。用 Python 3.9 以上运行 `python -B -X utf8 scripts/check_skill.py`（检查文档、链接、资产哈希、既有示例、九类构图接口及误差棒回归；不自动运行 Node.js 脚本，视觉渲染与科研内容另行核查）。多构图或多页眉同源稿可用 [compare_evidence.py](scripts/compare_evidence.py) 自动核对标记文字、结论型标题、图片、公式、表格、曲线、误差棒不确定性与内嵌数据。

既有[开题](assets/开题答辩示例.pptx)、[答辩](assets/液面峰值的采样误差.pptx)、[会议](assets/会议短讲示例.pptx)和[现场观察](references/observations.md)供讲述结构参考；[白底实渲](references/gallery/approved-white.png)用于校准信息密度与分析完整度。实际报告、研究数据和临时导出文件不进入公开仓库。
