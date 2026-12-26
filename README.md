# 学术报告与答辩 PPT

个人 Codex 技能 `$academic-ppt`。按研究问题编排学术汇报、会议报告和答辩。默认沿用用户提供的哈尔滨工程大学封面和结束页，正文与校色呼应。允许整套、章节或单页采用不同设计。工况、单位、变量编码、证据、分析与适用边界保持可追溯。

[技能入口](SKILL.md)　[场景](references/scenes.md)　[视觉设计](references/directions.md)　[构图](references/layouts.md)　[验收](references/design.md)　[制作与比对](references/production.md)　[科研核对](references/evidence.md)

## 同一材料如何设计成不同风格

![左列方法，右列结果。三行依次为期刊图版、暗场图解和专题编辑。示例不含实际研究数据。](references/gallery/visual-directions.png)

这六个画面用相同的解析示例展示完整的设计变化。具体标题、字体、背景、色块、图表外观、图文布局、导航和页码可自由重设。按内容决定采用、混合或另创风格。用户认可的[高密度参考页](assets/approved-result.png)仅用于校准信息分量、图文关系、分析深度和完成度。

## 调用示例

> 用 $academic-ppt 将我的论文、曲线数据和三个工况的流场图做成 12 分钟学术报告。保留学校首尾页。方法部分让评委能核对公式和参数，结果部分突出多时刻对比，保留完整分析与局限。交付可编辑 PPTX 和预览。

> 用 $academic-ppt 重排这份答辩 PPT，保持研究内容、数据、出处、讲者备注和学校首尾页。正文可以按章节改变视觉风格。同组比较沿用变量与线色，另存并逐页检查。

## 保存与维护

仓库根目录即技能目录。本机安装副本跟踪 main。另一台已获访问权的设备可将仓库克隆到用户的 `.codex/skills/academic-ppt` 空目录。用 Python 3.9 以上运行 `python -B -X utf8 scripts/check_skill.py`。渲染与实际内容另行核查。多版稿可用 [compare_evidence.py](scripts/compare_evidence.py) 辅助比较标记文字、图片、公式、表格、曲线和内嵌数据。

既有[开题](assets/开题答辩示例.pptx)、[答辩](assets/液面峰值的采样误差.pptx)、[会议](assets/会议短讲示例.pptx)和[现场观察](references/observations.md)供讲述结构参考。用户模板及参考图仅供个人使用。实际报告、研究数据和临时校准稿不进入仓库。
