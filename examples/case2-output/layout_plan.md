# 排版计划（防溢出/防遮挡）

字号下限 7.0pt；宽度估算偏保守，最终以成图回读复检为准。

## L1（axis_x）：overflow_height
- 文本：'纳米颗粒悬浮液浓度 (mg/mL)\nConcentration of nanoparticle suspension (mg/mL)'
- 换行：['纳米颗粒悬浮液浓度 (mg/mL)', 'Concentration of nanoparticle', 'suspension (mg/mL)']
- 策略：换行后 3 行需高 55px > 框高 44px：扩大框高/移开相邻元素/双语改上下两行小字号（≥7.0pt）；禁止遮挡数据区

## L2（annotation）：fits
- 文本：'IC₅₀ = 12.5 µg/mL'
- 换行：['IC₅₀ = 12.5 µg/mL']

## L3（legend）：fits
- 文本：'未处理对照（37 °C 培养 24 h）\nUntreated control (37 °C, 24 h)'
- 换行：['未处理对照（37 °C 培养 24 h）', 'Untreated control (37 °C, 24 h)']
- 策略：按 2 行换行排版，行距 1.25 倍字号，居中对齐原标签锚点

## L4（legend）：fits
- 文本：'处理后（37 °C 培养 24 h）\nTreated (37 °C, 24 h)'
- 换行：['处理后（37 °C 培养 24 h）', 'Treated (37 °C, 24 h)']
- 策略：按 2 行换行排版，行距 1.25 倍字号，居中对齐原标签锚点

## L5（note）：font_below_floor
- 文本：'误差线为标准差（n = 3 次独立重复）\nError bars: SD (n = 3 independent replicates)'
- 换行：['误差线为标准差（n = 3 次独立重复）', 'Error bars: SD (n = 3 independent replicates)']
- 策略：字号 6pt 低于下限 7.0pt：放大到下限并重新规划版面，禁止继续缩小

## 标签碰撞
- L3 × L4：两标签框重叠/过近：错开锚点、缩短引线或上下分行，复检后再生成图片