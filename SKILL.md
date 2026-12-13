---
name: figure-text-bilingual
description: Correct text labels in a scientific figure (typos, units, sub/superscripts, Greek letters, p-values) and produce the required Chinese, English, or bilingual version with clean layout, using the exact replacement text / zh-en glossary given by the case. Use when a figure's labels must be fixed or re-typeset in another language version without changing data, graphics, colors, or indicator relationships.
---

# 科研绘图文字修正与中英双语排版 — 锁定文本、只改标签、逐字回读

**Version 1.0** (2026-12-11). 核心方法：先把每个标签的准确文字
"锁定"成清单，再规划排版，然后调用生图模型只改清单内的标签，
最后把成图文字逐字回读与锁定清单比对，不通过就迭代。文字准确性
靠锁定+回读闭环保证，不靠生图模型自觉。

## 何时使用 / 不处理什么

使用：科研图（柱状图、折线图、散点图、示意图、流程图等）的文字
标签存在错别字、拼写错误、科学符号遗漏、单位写法不规范；或短
标签换长标签；或制作中文/英文/中英双语版本。输入会给定：原图、
目标标签及位置/对应对象、准确替换文字或已确认的中英对照表、
字体要求、目标语言版本。

不处理：自行决定科学术语翻译（对照表没给的词不许自译）；为缩短
文字删科学限定语；改数据、改图型、美化重绘；把要求保持英文的
图因提示词是中文就改成中文。

## 铁律（违反任何一条即为失败）

1. **给定文本逐字采用**：准确替换文字/中英对照表是唯一权威，
   逐字、逐符号、逐空格使用；规则库只用于发现原图问题和解释
   改动，永远不覆盖给定文本。
2. **语言版本严格服从案例**：要求中文就全中文、英文就全英文、
   双语就每个标签中英齐全；不额外生成未要求的语言版本。
3. **只改目标标签**：数据、图形结构、颜色、坐标轴与刻度、图例
   符号与顺序、显著性括号指向、面板标号全部保持原样；不新增
   水印、图注或装饰。
4. **不改数据含义**：数值、有效数字、p 值精度、星号个数、误差
   线含义（SD/SE/CI）一律不动；发现给定文本与原图数值不一致
   时以给定文本为准并在报告中注明。
5. **不交付未回读核对的图**：每张交付图必须经过逐字回读比对
   （Step 6），FAIL 就迭代或如实报告限制，禁止蒙混。

## 产出清单（/app/output/，工作目录 /app/work/）

| 文件 | 内容 |
|---|---|
| 修正后图片 | 案例要求语言版本的图（生图模型产出；格式按案例） |
| `label_verification.json` / `.md` | `verify_labels.py` 回读核对报告 |
| `change_log.md` | 每处改动：原文 → 改后 → 理由 |
| `result.json` | 含 `case_id` 与 output_contract 全部必填字段，`assemble_result.py` 组装 |

中间文件（labels.json、issues、layout_plan 等）放 /app/work/。

## 工作流

### Step 0 — 发现输入（先做，禁止假设）
1. 读 `/input/case.json` 与 `task.md`（及 environment/resources.yaml
   若可读）：记录 `case_id`、原图路径、目标标签与位置、准确文字/
   对照表、字体要求、**目标语言版本**、output_contract 字段。
2. 打开原图逐个看清所有文字标签（图题、轴标、刻度、图例、注释、
   面板标号、图注），与案例给的目标清单对照：案例没提的标签
   默认不改，但要登记，以便核对"非目标不变"。
3. 建 /app/work 与 /app/output，先保存 case-notes.md（case_id、
   语言版本、标签数、合同字段），尽早落盘中间成果。
4. 定位 Skill 目录并记为 SKILL_DIR（平台挂载 /skills/weekly-skill，
   或提交入口所在 /app/submission；以实际能找到 scripts/ 的目录
   为准）。下文命令一律用 $SKILL_DIR/scripts/...，不要假设当前
   工作目录就是 Skill 目录；中间文件一律写 /app/work/ 绝对路径。

### Step 1 — 锁定标签清单 labels.json
每个标签一条：`id, role（title/axis_x/axis_y/legend/annotation/
note/caption/panel/tick）, location（位置或对应对象）, original_text
（原图实见文字，逐字转录）, exact_text 或 exact_text_zh/en（给定
准确文字）, box/font_size_pt（能估则估）`。刻度数字、面板标号等
不改的标签也登记（exact_text = 原文），防止生图时被悄悄改掉。

### Step 2 — 检测原图文字问题（解释改动、查漏）
```bash
python3 $SKILL_DIR/scripts/check_text.py detect --labels /app/work/labels.json \
    --out /app/work/issues.json --md /app/work/issues.md
python3 $SKILL_DIR/scripts/check_text.py fix --labels /app/work/labels.json \
    --out /app/work/corrected_labels.json \
    --changelog /app/output/change_log.md
```
规则库覆盖：数值-单位空格、p 值格式、上下标、希腊字母、单位
大小写、µ、°C、中英间距、全/半角标点、±/×/−/≥ 等（见
`$SKILL_DIR/resources/typography-rules.md` 与 `rules.json`）。
检测结果与给定文本对照：给定文本已修好的，改动清单记理由；
检测发现但给定文本未覆盖的问题（如原图另一处错字），**不要
擅自改**——记入报告 uncertainty，除非案例授权按规范修正。

### Step 3 — 组装语言版本 + 术语一致性
```bash
python3 $SKILL_DIR/scripts/bilingual.py --labels /app/work/labels.json \
    --glossary /app/work/glossary.csv --format stacked \
    --out /app/work/bilingual_labels.json \
    --caption /app/work/caption.md --fig-no 1
```
- 双语默认上下两行（中文上、英文下，英文约 90% 字号）；短图例
  可用 `--format inline`（中文（English））；单语版用 zh/en。
- 案例只给逐标签 exact_text、没有对照表时省略 `--glossary`
  （脚本可无对照表运行）；有对照表先转存 /app/work/glossary.csv
  （列 zh,en,abbr_zh,abbr_en,note）。单语版图注只生成要求语言。
- 脚本标记缺给定译文的标签（flag）与术语不一致（同一中文词
  英文两种译法）：flag 的标签禁止自译，向案例材料再核对；确实
  无给定文本时保留原文并在 result.json limitations 说明。
- 图注按 `$SKILL_DIR/resources/caption-templates.md`：图 N / Fig. N、误差线
  与显著性定义中英对等。

### Step 4 — 排版规划（生成图片之前）
```bash
python3 $SKILL_DIR/scripts/layout.py --labels /app/work/bilingual_labels.json \
    --out /app/work/layout_plan.json --md /app/work/layout_plan.md \
    --min-font-pt 7 --canvas <原图宽x高>
```
逐标签确认 fits；overflow 时按顺序处理：语义边界换行 → 扩宽/
增高文本框或移位（避开数据区）→ 双语改上下行 → 字号下限内
缩小（成品等效 ≥7 pt）→ 轴标旋转。碰撞的标签错开锚点。
**禁止**删限定语、禁止破字号下限、禁止遮挡数据。规划结论写进
生图提示词（哪行换行、字号层级、锚点位置）。

### Step 5 — 调用生图模型改图
用 `$SKILL_DIR/resources/prompt-templates.md` 模板 A（局部编辑首选）/B
（双语）/C（整图重绘，最后手段）。提示词必须包含：
- 只改清单内标签、其余保持原样的明确指令与禁止项；
- 每个标签的"位置 + 引号内准确字符串"，上下标/斜体/希腊字母
  逐个点名（如 CO₂ subscript 2、italic p）；
- 语言版本写死一句（全英文/全中文/双语两行）；
- Step 4 的换行与字号层级；字体按案例要求（无要求时干净无衬线，
  中英字体风格一致）。
参数：最高分辨率；标签 >8 个分两批编辑（轴标/图题一批，图例/
注释一批），每批后回读。环境若允许代码排版且案例不禁止，优先
"生图模型擦除旧字 + 程序排版准确文字"的混合路线——程序文字
逐字准确；案例明确要求生图模型完成时则全程生图+回读迭代。

### Step 6 — 逐字回读核对（闭环）
1. 放大成图，逐标签转录**图上实见文字**到 observed.json
   （抄图，不抄锁定清单；形近字符 µ/u、ν/v、ρ/p、−/-、₂/2
   重点看）。role=caption 且位于图外的标签不在图上：从实际交付
   的图注文件逐字转录补入 observed.json，并在核对报告中注明
   来源，不要因图上找不到就判 FAIL，也不要凭锁定清单抄。
2. ```bash
   python3 $SKILL_DIR/scripts/verify_labels.py \
       --expected /app/work/bilingual_labels.json \
       --observed /app/work/observed.json \
       --language bilingual \
       --out /app/output/label_verification.json \
       --md /app/output/label_verification.md
   ```
3. 按 `$SKILL_DIR/resources/verification-checklist.md` 目视核对排版清晰度
   与非目标图形不变（与原图并排比对数据、颜色、刻度、括号
   指向、无新增元素）。
4. FAIL → 用迭代提示词只修错的标签（模板见 prompt-templates），
   重新回读；同一标签连错两轮就换策略（提分辨率/分批/程序
   排版）。预算内（64 次模型请求/900 秒）优先保证文字准确与
   语言版本，其次排版，最后美观。

### Step 7 — 组装 result.json 并交付
```bash
python3 $SKILL_DIR/scripts/assemble_result.py --case /input/case.json \
    --values /app/work/result_values.json \
    --out /app/output/result.json --language bilingual \
    --image <修正图文件名> \
    --verification label_verification.json
```
result_values.json 填实际产出（改动标签数、核对结论、迭代轮次
等合同字段）；脚本会把 --image/--language/--verification 填到
常见合同字段别名（image_file/language/target_language/
verification_report 等），但合同字段名冷门时仍须在
result_values.json 里按合同原名填。脚本报告 missing 的必填
字段——补齐再交付，补不齐的如实写入 limitations，禁止编造。
status、来源、限制如实说明。

## 判断规则速查
- 给定文本 vs 规范冲突 → 给定文本赢，报告中注明冲突。
- 对照表缺词 → 不自译，保留+标记+报告。
- 长标签塞不下 → 换行/移位/下限内缩字号，永不删限定语。
- 生图反复错同一符号 → 点名符号特征重生成，或程序排版合成。
- 原图有案例未提及的错字 → 登记报告，不擅自改（除非授权）。
- 语言版本含糊 → 以 case.json/task.md 明文为准；仍含糊时保持
  原图语言并在 limitations 说明假设。

## 限制
- 生图模型对小字、上下标、希腊字母的渲染不稳定，回读闭环只能
  发现并迭代，不能保证一轮全对；预算耗尽仍 FAIL 的标签如实
  报告，不谎报 PASS。
- layout.py 宽度为保守估算（CJK 1em、拉丁约 0.52em 等），最终
  以成图回读与目视为准。
- 脚本只做文本层检测/组装/比对，不做 OCR；回读转录由执行者
  完成，转录本身须逐字认真。
- 字体可用性取决于运行环境；案例指定字体不可得时用最接近的
  无衬线并在报告注明。
