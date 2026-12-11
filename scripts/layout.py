#!/usr/bin/env python3
"""Layout planning for figure labels: width estimation, wrap planning,
font-size floor, overflow and label-collision checks.

Purpose: decide *before* generating/editing the image whether each
(corrected, possibly longer or bilingual) label fits its box, how it
wraps, and what font size to use -- so text never overflows, overlaps
other labels, or covers data. Estimation is deliberately conservative
(wide); final proof is the read-back verification on the real image.

Width model (in em, relative to font size):
  CJK / fullwidth 1.00 | digit 0.56 | uppercase 0.72 | lowercase 0.52
  space 0.30 | punctuation 0.35 | Greek 0.60 | super/subscript 0.38
  other 0.55

Usage:
  python3 layout.py --labels labels.json --out layout_plan.json \
      [--md layout_plan.md] [--min-font-pt 7] [--canvas 1200x900]

Each label may carry: text (or corrected_text / assembled_text /
exact_text), box {x,y,w,h} in px, font_size_pt. Labels without a box
get a width estimate only. Wrap rules: Chinese may break between
characters (not before closing punctuation); English breaks at words;
number+unit, p < 0.05, and value ± error are kept on one line.
"""
import argparse
import json
import re
import sys
import unicodedata

KEEP_TOGETHER = [
    re.compile(r"\d+(?:\.\d+)?\s?(?:mg|kg|g|mL|L|µL|mm|cm|m|nm|µm|Hz|"
               r"Pa|kPa|s|min|h|mol|mmol|rpm|°C|K|%)"),
    re.compile(r"p\s*[<>=]\s*\d+(?:\.\d+)?"),
    re.compile(r"\d+(?:\.\d+)?\s*±\s*\d+(?:\.\d+)?"),
]
NO_LINE_START = "，。；：？！、）】」』％%.,;:?!)]"


def char_em(ch):
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 1.00
    if ch == " ":
        return 0.30
    if ch.isdigit():
        return 0.56
    if "A" <= ch <= "Z":
        return 0.72
    if "a" <= ch <= "z":
        return 0.52
    if "\u0370" <= ch <= "\u03ff":  # Greek
        return 0.60
    if ch in "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺₀₁₂₃₄₅₆₇₈₉":
        return 0.38
    if unicodedata.category(ch).startswith("P"):
        return 0.35
    return 0.55


def text_width_px(text, font_px):
    return sum(char_em(c) for c in text) * font_px


def tokenize(text):
    """Split into unbreakable tokens: keep-together groups, English
    words, single CJK chars, spaces attached to previous token."""
    tokens, i = [], 0
    while i < len(text):
        matched = None
        for pat in KEEP_TOGETHER:
            m = pat.match(text, i)
            if m:
                matched = m.group(0)
                break
        if matched:
            tokens.append(matched)
            i += len(matched)
            continue
        ch = text[i]
        if ch == " ":
            if tokens:
                tokens[-1] += " "
            i += 1
        elif unicodedata.east_asian_width(ch) in ("W", "F"):
            tokens.append(ch)
            i += 1
        else:
            m = re.match(r"[A-Za-z0-9µμ°×±≤≥−–—/().,;:+\-*]+", text[i:])
            if m:
                tokens.append(m.group(0))
                i += len(m.group(0))
            else:
                tokens.append(ch)
                i += 1
    return tokens


def wrap(text, box_w_px, font_px):
    lines = []
    for para in text.split("\n"):
        tokens = tokenize(para)
        cur = ""
        for tok in tokens:
            cand = cur + tok
            if cur and text_width_px(cand.rstrip(), font_px) > box_w_px \
                    and tok.strip()[:1] not in NO_LINE_START:
                lines.append(cur.rstrip())
                cur = tok.lstrip()
            else:
                cur = cand
        lines.append(cur.rstrip())
    return lines


def plan_label(lab, min_font_pt):
    text = (lab.get("assembled_text") or lab.get("corrected_text")
            or lab.get("exact_text") or lab.get("original_text") or "")
    font_pt = lab.get("font_size_pt") or 10
    box = lab.get("box")
    plan = {"id": lab.get("id"), "role": lab.get("role"), "text": text,
            "font_size_pt": font_pt, "min_font_pt": min_font_pt,
            "est_width_px_at_font": round(text_width_px(
                text.replace("\n", " "), font_pt * 96 / 72), 1),
            "strategies": [], "verdict": "no_box_estimate_only"}
    if font_pt < min_font_pt:
        plan["strategies"].append(
            f"字号 {font_pt}pt 低于下限 {min_font_pt}pt：放大到下限并"
            "重新规划版面，禁止继续缩小")
        plan["verdict"] = "font_below_floor"
    if not box:
        return plan
    font_px = font_pt * 96 / 72
    # rotated label (e.g. y-axis title): line length runs along box
    # height, stacked lines consume box width
    line_w = box["h"] if lab.get("rotated") else box["w"]
    avail_h = box["w"] if lab.get("rotated") else box["h"]
    lines = wrap(text, line_w, font_px)
    line_h = font_px * 1.25
    needed_h = line_h * len(lines)
    plan.update({"box": box, "wrapped_lines": lines,
                 "line_count": len(lines),
                 "needed_height_px": round(needed_h, 1)})
    longest = max((text_width_px(l, font_px) for l in lines), default=0)
    if longest > line_w:
        plan["verdict"] = "overflow_width"
        plan["strategies"].append(
            "单行仍超宽（不可断词组）：先扩宽文本框/移位，其次在不低于"
            f"{min_font_pt}pt 前提下缩字号；轴标可旋转 90°；"
            "禁止删科学限定语缩短文字")
    elif needed_h > avail_h:
        plan["verdict"] = "overflow_height"
        plan["strategies"].append(
            f"换行后 {len(lines)} 行需高 {needed_h:.0f}px > 框高 "
            f"{avail_h}px：扩大框高/移开相邻元素/双语改上下两行小字号"
            f"（≥{min_font_pt}pt）；禁止遮挡数据区")
    elif plan["verdict"] == "font_below_floor":
        pass  # fits geometrically but font must still be raised
    else:
        plan["verdict"] = "fits"
        if len(lines) > 1:
            plan["strategies"].append(
                f"按 {len(lines)} 行换行排版，行距 1.25 倍字号，"
                "居中对齐原标签锚点")
    return plan


def collisions(labels, margin=4):
    boxed = [l for l in labels if l.get("box")]
    hits = []
    for i in range(len(boxed)):
        for j in range(i + 1, len(boxed)):
            a, b = boxed[i]["box"], boxed[j]["box"]
            if (a["x"] - margin < b["x"] + b["w"] and
                    b["x"] - margin < a["x"] + a["w"] and
                    a["y"] - margin < b["y"] + b["h"] and
                    b["y"] - margin < a["y"] + a["h"]):
                hits.append({"a": boxed[i].get("id"),
                             "b": boxed[j].get("id"),
                             "advice": "两标签框重叠/过近：错开锚点、"
                                       "缩短引线或上下分行，"
                                       "复检后再生成图片"})
    return hits


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--labels", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--md")
    p.add_argument("--min-font-pt", type=float, default=7.0)
    p.add_argument("--canvas", help="WxH px, for out-of-canvas check")
    args = p.parse_args()

    with open(args.labels, encoding="utf-8") as f:
        data = json.load(f)
    labels = data["labels"] if isinstance(data, dict) else data
    plans = [plan_label(l, args.min_font_pt) for l in labels]
    hits = collisions(labels)
    out_of_canvas = []
    if args.canvas:
        cw, ch = (float(v) for v in args.canvas.lower().split("x"))
        for l in labels:
            b = l.get("box")
            if b and (b["x"] < 0 or b["y"] < 0 or b["x"] + b["w"] > cw
                      or b["y"] + b["h"] > ch):
                out_of_canvas.append(l.get("id"))
    result = {"min_font_pt": args.min_font_pt, "plans": plans,
              "collisions": hits, "out_of_canvas": out_of_canvas,
              "summary": {v: sum(1 for p_ in plans if p_["verdict"] == v)
                          for v in sorted({p_["verdict"] for p_ in plans})}}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    if args.md:
        lines = ["# 排版计划（防溢出/防遮挡）", "",
                 f"字号下限 {args.min_font_pt}pt；宽度估算偏保守，"
                 "最终以成图回读复检为准。", ""]
        for plan in plans:
            lines.append(f"## {plan['id']}（{plan.get('role') or '-'}）"
                         f"：{plan['verdict']}")
            lines.append(f"- 文本：{plan['text']!r}")
            if plan.get("wrapped_lines"):
                lines.append(f"- 换行：{plan['wrapped_lines']}")
            for s in plan["strategies"]:
                lines.append(f"- 策略：{s}")
            lines.append("")
        if hits:
            lines.append("## 标签碰撞")
            for h in hits:
                lines.append(f"- {h['a']} × {h['b']}：{h['advice']}")
        with open(args.md, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    print(f"layout: {len(plans)} labels, summary={result['summary']}, "
          f"collisions={len(hits)} -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
