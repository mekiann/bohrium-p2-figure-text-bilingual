#!/usr/bin/env python3
"""Assemble bilingual (zh/en) figure labels and captions from a locked
glossary, and check terminology consistency.

The glossary is given by the case (confirmed zh-en pairs). This script
never invents a translation: a label without a given pair, or a term
missing from the glossary, is flagged for human confirmation instead
of being translated on the fly.

Usage:
  python3 bilingual.py --labels labels.json --glossary glossary.csv \
      --format stacked|inline|zh|en --out bilingual_labels.json \
      [--caption caption.md] [--fig-no 1]

labels.json: same schema as check_text.py; each label may carry
  exact_text_zh / exact_text_en, or exact_text + glossary terms.
glossary.csv columns: zh,en,abbr_zh,abbr_en,note   (abbr/note optional)
  A JSON glossary [{"zh": ..., "en": ...}] is also accepted.

Formats:
  stacked  zh line, then en line (en typically set ~90% size)
  inline   zh（en）   -- for short labels / legends
  zh / en  single-language version, strictly that language
"""
import argparse
import csv
import json
import re
import sys


def load_glossary(path):
    if path.endswith(".json"):
        with open(path, encoding="utf-8") as f:
            rows = json.load(f)
    else:
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    glossary = []
    for r in rows:
        zh = (r.get("zh") or "").strip()
        en = (r.get("en") or "").strip()
        if zh or en:
            glossary.append({"zh": zh, "en": en,
                             "abbr_zh": (r.get("abbr_zh") or "").strip(),
                             "abbr_en": (r.get("abbr_en") or "").strip(),
                             "note": (r.get("note") or "").strip()})
    return glossary


def has_cjk(s):
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


def assemble(lab, fmt):
    zh = lab.get("exact_text_zh")
    en = lab.get("exact_text_en")
    exact = lab.get("exact_text")
    flags = []
    if fmt == "zh":
        text = zh or (exact if has_cjk(exact) else None) \
            or (exact if exact and not en else None)  # neutral label
        if text is None:
            flags.append("缺中文给定文本，禁止自行翻译，需人工确认")
        return text, flags
    if fmt == "en":
        text = en or (exact if exact and not has_cjk(exact) else None) \
            or (exact if exact and not zh else None)  # neutral label
        if text is None:
            flags.append("缺英文给定文本，禁止自行翻译，需人工确认")
        return text, flags
    if not zh or not en:
        if exact and not zh and not en:
            # language-neutral given text (p < 0.05, IC₅₀ = ...):
            # use verbatim in every language version
            return exact, flags
        flags.append("双语版缺中/英给定文本之一，禁止自行补译，需人工确认")
        return None, flags
    if fmt == "stacked":
        return f"{zh}\n{en}", flags
    if fmt == "inline":
        return f"{zh}（{en}）", flags
    raise ValueError(fmt)


def check_consistency(labels, glossary):
    """Flag: glossary zh term used but paired en term absent in the en
    text (and vice versa); variant spellings of the same term."""
    findings = []
    for lab in labels:
        zh = lab.get("exact_text_zh") or ""
        en = lab.get("exact_text_en") or ""
        for term in glossary:
            if term["zh"] and term["zh"] in zh and term["en"] \
                    and term["en"].lower() not in en.lower():
                findings.append({
                    "label": lab.get("id"), "term_zh": term["zh"],
                    "term_en": term["en"],
                    "issue": "中文用了术语表词条，英文未用对应译法，"
                             "核对是否同义异译"})
            if term["en"] and term["en"].lower() in en.lower() \
                    and term["zh"] and term["zh"] not in zh:
                findings.append({
                    "label": lab.get("id"), "term_zh": term["zh"],
                    "term_en": term["en"],
                    "issue": "英文用了术语表词条，中文未用对应词条，"
                             "核对是否同义异译"})
    return findings


def caption(labels, fig_no, fmt="stacked"):
    """Build bilingual figure caption from labels with role=caption.
    Convention: 图 N 中文题注。 / Fig. N English caption."""
    caps = [l for l in labels if l.get("role") == "caption"]
    lines = []
    for lab in caps:
        zh = (lab.get("exact_text_zh") or "").strip()
        en = (lab.get("exact_text_en") or "").strip()
        if zh and fmt != "en":
            zh = re.sub(r"^图\s*\d+\s*", "", zh)
            lines.append(f"图 {fig_no} {zh}" +
                         ("" if zh.endswith(("。", "．")) else "。"))
        if en and fmt != "zh":
            en = re.sub(r"^(Fig\.?|Figure)\s*\d+\s*", "", en)
            lines.append(f"Fig. {fig_no} {en}" +
                         ("" if en.endswith(".") else "."))
        missing = (fmt in ("stacked", "inline") and (not zh or not en)) \
            or (fmt == "zh" and not zh) or (fmt == "en" and not en)
        if missing:
            lines.append(f"<!-- {lab.get('id')}: 图注缺要求语言的给定文本，"
                         "禁止自行补译 -->")
    return "\n".join(lines) + ("\n" if lines else "")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--labels", required=True)
    p.add_argument("--glossary",
                   help="optional; omit when the case gives exact_text "
                        "per label and no zh-en glossary")
    p.add_argument("--format", default="stacked",
                   choices=["stacked", "inline", "zh", "en"])
    p.add_argument("--out", required=True)
    p.add_argument("--caption")
    p.add_argument("--fig-no", default="1")
    args = p.parse_args()

    with open(args.labels, encoding="utf-8") as f:
        data = json.load(f)
    labels = data["labels"] if isinstance(data, dict) else data
    glossary = load_glossary(args.glossary) if args.glossary else []

    out_labels, n_flags = [], 0
    for lab in labels:
        text, flags = assemble(lab, args.format)
        n_flags += len(flags)
        out_labels.append({
            "id": lab.get("id"), "role": lab.get("role"),
            "location": lab.get("location"),
            "original_text": lab.get("original_text"),
            "exact_text_zh": lab.get("exact_text_zh"),
            "exact_text_en": lab.get("exact_text_en"),
            "assembled_text": text, "format": args.format,
            "box": lab.get("box"), "rotated": lab.get("rotated"),
            "font_size_pt": lab.get("font_size_pt"),
            "flags": flags})
    consistency = check_consistency(labels, glossary)
    result = {"case_id": data.get("case_id") if isinstance(data, dict)
              else None,
              "format": args.format,
              "glossary_terms": len(glossary),
              "labels": out_labels,
              "terminology_findings": consistency,
              "flag_count": n_flags}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    if args.caption:
        with open(args.caption, "w", encoding="utf-8") as f:
            heading = {"zh": "# 图注", "en": "# Caption"}.get(
                args.format, "# 双语图注")
            f.write(heading + "\n\n"
                    + caption(labels, args.fig_no, args.format))
    print(f"bilingual: {len(out_labels)} labels, format={args.format}, "
          f"flags={n_flags}, terminology findings={len(consistency)} "
          f"-> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
