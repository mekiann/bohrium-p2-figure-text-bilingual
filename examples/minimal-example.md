# 样例说明

## 样例 1：双语柱状图（case1）
- 输入：`case1-labels.json`（9 个标签，含给定中英对照）、
  `case1-glossary.csv`、`case1-input-figure.svg`（原图，含
  `细胞存活率(%)`、`P<0.05`、`5mg/mL`、`CO2培养箱`、`37℃`、
  `温度Temperature` 等典型问题）。
- 输出（`case1-output/`，均为脚本实跑生成）：`issues.json/.md`
  （10 处问题）、`corrected_labels.json`、`change_log.md`、
  `bilingual_labels.json`、`caption.md`（双语图注）、
  `layout_plan.json/.md`（6 fits、2 个高度溢出并给出扩框策略、
  图注无框仅估算）、`corrected-figure.svg`（按组装文本排版的
  修正图，数据柱与原图一致）、`observed.json`（从修正图提取
  的回读文本，图注 L9 从 caption.md 转录补入）、
  `verification_report.json/.md`（9/9 PASS）。

## 样例 2：长标签溢出（case2）
- 输入：`case2-labels.json`（短标签换长标签+双语；图例两项故意
  过近；注释字号故意 6 pt）、`case2-glossary.csv`。
- 输出（`case2-output/`）：`issues.json/.md`（抓到 `ug`→`µg`）、
  `corrected_labels.json`、`change_log.md`、
  `bilingual_labels.json`（术语标记 1 处：标准差/SD 待确认）、
  `layout_plan.json/.md`（长轴标高度溢出、图例碰撞 1 处、
  字号低于下限 1 处，均给出策略）。

复现命令见根目录 README.md。样例图为 SVG 文本文件，可直接用
浏览器打开查看。
