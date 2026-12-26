# 学术报告与答辩 PPT

个人 Codex 技能 `$academic-ppt`。按研究问题编排学术汇报、会议报告和答辩。默认保留哈尔滨工程大学原生封面与结束页，所有正文页统一采用纯白背景 `#FFFFFF`、深色正文与白底细线表格（校色 `#004EA2` 用于标题、编号、细线、图例与重点标注），页眉采用正式学术规范（默认候选 `heu-reference`，另提供 `formal-academic`）且优先单行短页题；正文在统一白底下按内容关系采用多图矩阵、公式与几何并置、文献对照、非对称分栏与阶段路线等多样构图。工况、单位、误差不确定性、变量编码、证据、分析与适用边界保持可追溯。

[技能入口](SKILL.md)　[场景](references/scenes.md)　[视觉设计](references/directions.md)　[构图](references/layouts.md)　[验收](references/design.md)　[制作与比对](references/production.md)　[科研核对](references/evidence.md)

## 统一纯白底下的页眉对照与多元正文校准

![两张难页在学校模板参考式与正式学术左齐式页眉下的同内容对照，纯白底 #FFFFFF，含解析计算、数值积分与合成趋势的排版示例](references/gallery/header-comparison.png)

![整稿校准缩略图：保留原生首尾页，全正文纯白底 #FFFFFF、两套正式页眉搭配六类不同正文构图，含解析计算、数值积分与合成趋势的排版示例](references/gallery/calibration-overview.png)

上述校准示例由唯一生成源 [build_calibration_deck.py](scripts/build_calibration_deck.py) 生成（绘图前自动检测跨平台中文字体与字形覆盖率），全正文统一纯白背景 `#FFFFFF` 与白底细线表格，采用“章节标签 + 简短单行页题 + 校标”并将共用条件与完整分析放在正文区域，含原生图表工作簿、合成误差棒、OMML 公式与可编辑表格，严格区分闭式解析计算、数值积分与合成趋势示例。

## 历史版式探索参考

![历史多风格探索参考：期刊图版、暗场图解与专题编辑构图顺序对照，不含实际研究数据](references/gallery/visual-directions.png)

上图为早期多风格对比记录，仅作图文阅读顺序与构图组织参考；当前默认方案已统一为纯白底 `#FFFFFF` 与白底细线表格，不再默认使用整页深色、米色暖底或大面积深色侧栏。用户认可的[高密度参考页](assets/approved-result.png)仅用于校准信息分量、图文关系、分析深度和完成度。

## 调用示例

> 用 $academic-ppt 将我的论文、曲线数据和三个工况的流场图做成 12 分钟学术报告。保留学校首尾页。方法部分让评委能核对公式和参数，结果部分突出多时刻对比，保留完整分析与局限。交付可编辑 PPTX 和预览。

> 用 $academic-ppt 重排这份答辩 PPT，保持研究内容、数据、出处、讲者备注和学校首尾页。正文可以按章节改变视觉风格。同组比较沿用变量与线色，另存并逐页检查。

## 保存与维护

仓库根目录即技能目录。本机安装副本跟踪 main。另一台已获访问权的设备可将仓库克隆到用户的 `.codex/skills/academic-ppt` 空目录。用 Python 3.9 以上运行 `python -B -X utf8 scripts/check_skill.py`（检查文档、链接、资产哈希、既有示例及 Python 端页眉与误差棒回归；不自动运行 Node.js 脚本，视觉渲染与科研内容另行核查）。多版稿可用 [compare_evidence.py](scripts/compare_evidence.py) 辅助比较标记文字、结论型标题、图片、公式、表格、曲线、误差棒不确定性与内嵌数据。

既有[开题](assets/开题答辩示例.pptx)、[答辩](assets/液面峰值的采样误差.pptx)、[会议](assets/会议短讲示例.pptx)和[现场观察](references/observations.md)供讲述结构参考。用户模板及参考图仅供个人使用。实际报告、研究数据和临时校准稿不进入仓库。
