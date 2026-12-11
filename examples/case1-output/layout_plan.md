# 排版计划（防溢出/防遮挡）

字号下限 7.0pt；宽度估算偏保守，最终以成图回读复检为准。

## L1（title）：fits
- 文本：'不同处理对细胞存活率的影响\nEffects of different treatments on cell viability'
- 换行：['不同处理对细胞存活率的影响', 'Effects of different treatments on cell viability']
- 策略：按 2 行换行排版，行距 1.25 倍字号，居中对齐原标签锚点

## L2（axis_y）：fits
- 文本：'细胞存活率 (%)\nCell viability (%)'
- 换行：['细胞存活率 (%)', 'Cell viability (%)']
- 策略：按 2 行换行排版，行距 1.25 倍字号，居中对齐原标签锚点

## L3（legend）：overflow_height
- 文本：'5 mg/mL 处理\n5 mg/mL treatment'
- 换行：['5 mg/mL 处理', '5 mg/mL treatment']
- 策略：换行后 2 行需高 33px > 框高 30px：扩大框高/移开相邻元素/双语改上下两行小字号（≥7.0pt）；禁止遮挡数据区

## L4（axis_x）：fits
- 文本：'对照组\nControl'
- 换行：['对照组', 'Control']
- 策略：按 2 行换行排版，行距 1.25 倍字号，居中对齐原标签锚点

## L5（axis_x）：fits
- 文本：'处理组 A\nTreatment A'
- 换行：['处理组 A', 'Treatment A']
- 策略：按 2 行换行排版，行距 1.25 倍字号，居中对齐原标签锚点

## L6（axis_x）：fits
- 文本：'处理组 B\nTreatment B'
- 换行：['处理组 B', 'Treatment B']
- 策略：按 2 行换行排版，行距 1.25 倍字号，居中对齐原标签锚点

## L7（annotation）：fits
- 文本：'p < 0.05'
- 换行：['p < 0.05']

## L8（note）：overflow_height
- 文本：'注：CO₂ 培养箱，37 °C，温度记录见附表\nNote: CO₂ incubator, 37 °C; temperature records in the supplement'
- 换行：['注：CO₂ 培养箱，37 °C，温度记录见附表', 'Note: CO₂ incubator, 37 °C; temperature records in the supplement']
- 策略：换行后 2 行需高 33px > 框高 22px：扩大框高/移开相邻元素/双语改上下两行小字号（≥7.0pt）；禁止遮挡数据区

## L9（caption）：no_box_estimate_only
- 文本：'不同处理对细胞存活率的影响。数据以均值 ± 标准差表示（n = 6）\nEffects of different treatments on cell viability. Data are presented as mean ± SD (n = 6)'
