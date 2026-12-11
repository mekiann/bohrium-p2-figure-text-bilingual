# 生图/改图提示词模板

平台测试时由 AI 调用生图模型完成改图。提示词质量直接决定文字
准确率与"非目标图形不变"。以下模板把三件事写死：只改清单内的
标签、每个标签的准确字符串逐字给出、其余一切保持原样。

## 模板 A：局部文字修正（首选，支持图像编辑/局部重绘时）

```
Edit this scientific figure. Change ONLY the text labels listed
below. Keep everything else pixel-identical in structure: same data,
bars/points/lines, colors, axes, ticks, gridlines, legend symbols,
bracket positions, and overall layout. Do not add, remove, move, or
recolor any graphical element. Do not add a watermark or caption.

Replace each label with EXACTLY this text, character for character
(including subscripts, superscripts, Greek letters, spaces, and
punctuation). Render text crisply in a clean sans-serif font
(Arial/Helvetica-like), black on the original background:

1. [location, e.g. y-axis title, rotated -90°] "细胞存活率 (%)"
2. [location: above the bracket between bar A and B] "p < 0.05"
   (the letter p in italic)
3. ...

Font size: match the original label sizes; no label smaller than
the original tick labels. If a replacement is longer, wrap it onto
two centered lines instead of shrinking it or letting it overlap
data. Labels must not cover data points, error bars, or brackets.
```

要点：
- 每个标签给"位置 + 准确字符串"，字符串用引号括起；上下标、
  斜体、希腊字母逐个点名（如 "CO₂, with subscript 2"、
  "italic p"），生图模型对 Unicode 下标的渲染不稳定，点名能
  显著提高命中率。
- 明确禁止项：加水印、加图注、改颜色、移动括号、增删图例项。
- 语言版本写死一句：`All text in the figure must be in English
  only; no Chinese characters anywhere.`（或中文版/双语版对应句）。

## 模板 B：双语版（上下两行）

在模板 A 基础上，每个双语标签写成两行并注明字号关系：

```
Each label below has TWO lines: line 1 Chinese, line 2 English
(slightly smaller, about 90% size), center-aligned as a block at the
original label position:
1. [x-axis, first group] line1 "对照组" / line2 "Control"
2. ...
Do not merge the two languages into one line. Do not drop either
language. Keep the original spacing between label blocks; if the
two-line block is taller, extend it away from the plot area, never
over the data.
```

## 模板 C：整图重绘（仅当局部编辑不可用时）

```
Redraw this scientific figure faithfully: same chart type, same data
values, same colors, same axis ranges and ticks, same legend order.
The ONLY differences from the original are the corrected text labels
listed below, rendered exactly character for character: ...
```

整图重绘风险最高（数据、颜色、关系都可能漂移），只在无局部编辑
能力时使用，且必须做非目标图形逐项比对（见核对清单）。

## 迭代修正提示词（回读发现错误时）

```
The previous edit has text errors. Fix ONLY these labels, keep
everything else exactly as in the previous image:
- [location] currently reads "P<0.05", must read exactly "p < 0.05"
  (lowercase italic p, spaces around <).
- ...
Do not change any other label or graphical element.
```

每轮只修回读确认的错误标签；连续两轮修不好同一标签时，改策略：
放大画布/提高分辨率重生成，或（环境允许代码排版时）用程序把
准确文字排版合成到擦除旧字后的底图上——程序排版的文字逐字
准确，优于反复抽卡生图。

## 通用参数建议
- 分辨率：用模型支持的最高分辨率/最大尺寸；小字标签（图注、
  注释）在低分辨率下必糊。
- 一次改的标签越多，错字概率越高：标签 >8 个或含大量符号时，
  分两批编辑（先轴标/图题，后图例/注释），每批后回读核对。
- 保留每轮生成图与回读记录，选核对全 PASS 的一版交付；不要
  交付未经回读核对的图。
