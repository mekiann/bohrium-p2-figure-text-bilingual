# Changelog

## 1.0.0 — 2026-12-11
- 首版：SKILL.md 七步工作流（发现输入→锁定标签→检测→双语组装
  →排版规划→生图改图→逐字回读→result.json）与五条铁律。
- scripts/check_text.py：18 条规则检测 + 批量修正 + 改动清单。
- scripts/bilingual.py：双语/单语组装、术语一致性、双语图注。
- scripts/layout.py：宽度估算、换行规划、字号下限、溢出/碰撞检查。
- scripts/verify_labels.py：回读逐字比对 + 语言版本检查。
- scripts/assemble_result.py / preflight.py / make_sample_figure.py。
- resources：排版规范、规则库、提示词模板、核对清单、图注模板。
- examples：两个自备样例（双语柱状图、长标签溢出）含真实输出。
