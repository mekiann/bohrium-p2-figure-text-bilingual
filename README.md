# figure-text-bilingual

科研绘图文字修正与中英双语排版 Skill：按给定准确文字/中英对照表
修正科研图标签（错别字、单位、上下标、希腊字母、p 值），制作
中文/英文/双语版本，只改目标标签、其余图形保持原样，交付前
逐字回读核对。

## 快速开始

```bash
# 1 检测原图标签问题
python3 scripts/check_text.py detect --labels examples/case1-labels.json \
    --out /tmp/issues.json --md /tmp/issues.md
# 2 批量修正 + 改动清单
python3 scripts/check_text.py fix --labels examples/case1-labels.json \
    --out /tmp/corrected.json --changelog /tmp/change_log.md
# 3 组装双语标签 + 图注
python3 scripts/bilingual.py --labels examples/case1-labels.json \
    --glossary examples/case1-glossary.csv --format stacked \
    --out /tmp/bilingual.json --caption /tmp/caption.md
# 4 排版规划（防溢出/碰撞/字号下限）
python3 scripts/layout.py --labels /tmp/bilingual.json \
    --out /tmp/layout.json --md /tmp/layout.md --canvas 760x520
# 5 成图回读核对（observed.json 为从成图转录的实见文字）
python3 scripts/verify_labels.py --expected /tmp/bilingual.json \
    --observed examples/case1-output/observed.json \
    --language bilingual --out /tmp/verification.json
# 6 组装 result.json / 提交包自检
python3 scripts/assemble_result.py --case /input/case.json \
    --out /app/output/result.json --language bilingual
python3 scripts/preflight.py --root .
```

完整工作流、铁律与判断规则见 `SKILL.md`；规范速查、生图提示词
模板、核对清单见 `resources/`；两个自备样例的输入与真实输出
见 `examples/`。

## 设计原则

- 给定准确文本逐字采用，规则库只发现问题、解释改动，不覆盖。
- 对照表没给的词不自译；为塞下文字不删科学限定语。
- 语言版本严格服从案例要求，不多生成未要求的版本。
- 不交付未逐字回读核对的图；核对 FAIL 就迭代或如实报告。

纯 Python 标准库，无第三方依赖。
