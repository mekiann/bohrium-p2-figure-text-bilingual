# 改动清单（原文 → 改后 → 理由）

原则：给定 exact_text 原样采用；无给定文本时才用规则库安全修正。任何改动不改变数据含义。

## L1（axis_x）
- 原文：浓度
- 改后：浓度
- 来源：given_bilingual_pair
- 理由：中英对照已给定，由 bilingual.py 组装，不在此改写

## L2（annotation）
- 原文：IC50=12.5ug/mL
- 改后：IC₅₀ = 12.5 µg/mL
- 来源：given_exact_text
- 理由：采用题目给定的准确文字，原样使用
- 理由：[R18] 微用 µ：µm、µL，不写 um、uL

## L3（legend）
- 原文：未处理
- 改后：未处理
- 来源：given_bilingual_pair
- 理由：中英对照已给定，由 bilingual.py 组装，不在此改写

## L4（legend）
- 原文：处理后
- 改后：处理后
- 来源：given_bilingual_pair
- 理由：中英对照已给定，由 bilingual.py 组装，不在此改写

## L5（note）
- 原文：误差线为标准差
- 改后：误差线为标准差
- 来源：given_bilingual_pair
- 理由：中英对照已给定，由 bilingual.py 组装，不在此改写
