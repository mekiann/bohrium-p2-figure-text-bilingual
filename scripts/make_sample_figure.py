#!/usr/bin/env python3
"""Generate the example bar-chart figures as SVG (text, so they can
live in the submission package) and extract label text back out of an
SVG for read-back verification.

  python3 make_sample_figure.py input  --out input-figure.svg
  python3 make_sample_figure.py corrected --labels bilingual_labels.json \
      --out corrected-figure.svg
  python3 make_sample_figure.py extract --svg corrected-figure.svg \
      --out observed.json

The input figure deliberately contains the classic errors this skill
fixes: 细胞存活率(%) with half-width parens, P<0.05, 5mg/mL, CO2,
温度Temperature spacing, 37℃. Data bars are identical in both
figures -- only text changes, mirroring the task constraint.
"""
import argparse
import json
import re
import sys
from xml.sax.saxutils import escape

BARS = [("A", 92, "#4C78A8"), ("B", 74, "#F58518"), ("C", 58, "#54A24B")]
W, H = 760, 520
PLOT = {"x": 110, "y": 80, "w": 560, "h": 330}


def chart_svg(title_lines, y_lines, x_labels, legend, annotation, note):
    p = PLOT
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
             f'height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" fill="white"/>']
    ty = 34
    for line in title_lines:
        parts.append(f'<text data-label="L1" x="{W//2}" y="{ty}" '
                     f'font-size="19" font-weight="bold" '
                     f'text-anchor="middle">{escape(line)}</text>')
        ty += 24
    # axes + gridlines + ticks (ticks are data, never edited)
    for v in range(0, 101, 20):
        y = p["y"] + p["h"] - p["h"] * v / 100
        parts.append(f'<line x1="{p["x"]}" y1="{y:.0f}" '
                     f'x2="{p["x"]+p["w"]}" y2="{y:.0f}" '
                     f'stroke="#dddddd"/>')
        parts.append(f'<text x="{p["x"]-10}" y="{y+4:.0f}" font-size="13" '
                     f'text-anchor="end">{v}</text>')
    parts.append(f'<line x1="{p["x"]}" y1="{p["y"]}" x2="{p["x"]}" '
                 f'y2="{p["y"]+p["h"]}" stroke="black"/>')
    parts.append(f'<line x1="{p["x"]}" y1="{p["y"]+p["h"]}" '
                 f'x2="{p["x"]+p["w"]}" y2="{p["y"]+p["h"]}" '
                 f'stroke="black"/>')
    slot = p["w"] / len(BARS)
    for i, ((key, val, color), label_lines) in enumerate(
            zip(BARS, x_labels)):
        bh = p["h"] * val / 100
        x = p["x"] + slot * i + slot * 0.22
        parts.append(f'<rect x="{x:.0f}" y="{p["y"]+p["h"]-bh:.0f}" '
                     f'width="{slot*0.56:.0f}" height="{bh:.0f}" '
                     f'fill="{color}"/>')
        ly = p["y"] + p["h"] + 22
        for line in label_lines:
            parts.append(f'<text data-label="L{4+i}" x="{x+slot*0.28:.0f}" '
                         f'y="{ly}" font-size="14" '
                         f'text-anchor="middle">{escape(line)}</text>')
            ly += 18
    # y axis title (rotated), one text element per line
    cy = p["y"] + p["h"] / 2
    for j, line in enumerate(y_lines):
        parts.append(
            f'<text data-label="L2" x="{34 + j*20}" y="{cy:.0f}" '
            f'font-size="15" text-anchor="middle" '
            f'transform="rotate(-90 {34 + j*20} {cy:.0f})">'
            f'{escape(line)}</text>')
    # legend (one text element per line, bilingual stacked)
    lx, ly = p["x"] + p["w"] - 210, p["y"] + 8
    legend_lines = legend.split("\n")
    parts.append(f'<rect x="{lx}" y="{ly}" width="200" '
                 f'height="{14 + 18 * len(legend_lines)}" '
                 f'fill="white" stroke="#999999"/>')
    parts.append(f'<rect x="{lx+8}" y="{ly+9}" width="14" height="12" '
                 f'fill="#4C78A8"/>')
    for j, line in enumerate(legend_lines):
        parts.append(f'<text data-label="L3" x="{lx+28}" '
                     f'y="{ly + 20 + j * 18}" '
                     f'font-size="13">{escape(line)}</text>')
    # significance bracket + annotation between bar A and B
    ax = p["x"] + slot * 0.5
    bx = p["x"] + slot * 1.5
    by = p["y"] + 18
    parts.append(f'<path d="M{ax:.0f} {by+12} V{by} H{bx:.0f} V{by+12}" '
                 f'fill="none" stroke="black"/>')
    parts.append(f'<text data-label="L7" x="{(ax+bx)/2:.0f}" y="{by-6}" '
                 f'font-size="14" text-anchor="middle">'
                 f'{escape(annotation)}</text>')
    note_lines = note.split("\n")
    for j, line in enumerate(note_lines):
        parts.append(f'<text data-label="L8" x="{p["x"]}" '
                     f'y="{H - 18 - (len(note_lines) - 1 - j) * 18}" '
                     f'font-size="13">{escape(line)}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


INPUT = dict(
    title_lines=["不同处理对细胞存活率的影响"],
    y_lines=["细胞存活率(%)"],
    x_labels=[["对照组"], ["处理组A"], ["处理组B"]],
    legend="5mg/mL 处理",
    annotation="P<0.05",
    note="注：CO2培养箱，37℃，温度Temperature记录见附表",
)


def corrected_from_labels(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    by_id = {l["id"]: (l.get("assembled_text") or l.get("corrected_text")
                       or "") for l in data["labels"]}

    def lines(lid):
        return by_id.get(lid, "").split("\n")

    return dict(title_lines=lines("L1"), y_lines=lines("L2"),
                x_labels=[lines("L4"), lines("L5"), lines("L6")],
                legend=by_id.get("L3", ""),
                annotation=by_id.get("L7", ""),
                note=by_id.get("L8", ""))


def extract(svg_path):
    """Read back data-label text elements, joining multi-line labels
    with newline -- the SVG analogue of transcribing an image."""
    text = open(svg_path, encoding="utf-8").read()
    found = {}
    from xml.sax.saxutils import unescape
    for m in re.finditer(r'data-label="(L\d+)"[^>]*>([^<]*)</text>', text):
        found.setdefault(m.group(1), []).append(unescape(m.group(2)))
    return {"labels": [{"id": k, "observed_text": "\n".join(v)}
                       for k, v in sorted(found.items())]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("input"); a.add_argument("--out", required=True)
    b = sub.add_parser("corrected")
    b.add_argument("--labels", required=True)
    b.add_argument("--out", required=True)
    c = sub.add_parser("extract")
    c.add_argument("--svg", required=True)
    c.add_argument("--out", required=True)
    args = p.parse_args()
    if args.cmd == "input":
        open(args.out, "w", encoding="utf-8").write(chart_svg(**INPUT))
        print(f"input figure -> {args.out}")
    elif args.cmd == "corrected":
        open(args.out, "w", encoding="utf-8").write(
            chart_svg(**corrected_from_labels(args.labels)))
        print(f"corrected figure -> {args.out}")
    else:
        obs = extract(args.svg)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(obs, f, ensure_ascii=False, indent=2)
        print(f"extract: {len(obs['labels'])} labels -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
