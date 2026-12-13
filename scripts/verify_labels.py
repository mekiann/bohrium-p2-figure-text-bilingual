#!/usr/bin/env python3
"""Read-back verification: compare the text actually seen in the
finished figure against the locked exact strings, label by label,
character by character; also check the language version.

The agent transcribes each label from the generated image (by eye /
OCR) into observed.json; this script does the exact comparison so a
single wrong character, dropped subscript, or wrong-language label
cannot slip through a visual skim.

Usage:
  python3 verify_labels.py --expected labels.json --observed observed.json \
      --language zh|en|bilingual --out verification_report.json \
      [--md verification_report.md]

expected: labels.json (exact_text, or exact_text_zh/en, or
          assembled_text / corrected_text)
observed: {"labels": [{"id": "L1", "observed_text": "..."}]}
          or a bare {id: text} object.
Exit code 0 = PASS, 1 = FAIL (any mismatch / missing / wrong language).
"""
import argparse
import json
import re
import sys
import unicodedata


def norm(s):
    s = unicodedata.normalize("NFC", s or "")
    s = s.replace("\u00a0", " ").replace("\u2009", " ")
    return re.sub(r"\s+", " ", s).strip()


def has_cjk(s):
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


def has_latin_word(s):
    # latin words of >=2 letters; single letters/units/symbols are
    # allowed in a Chinese figure (p, mg, CO₂, Fig. handled by caller)
    return bool(re.search(r"[A-Za-z]{2,}", s or ""))


def expected_text(lab, language):
    if lab.get("assembled_text"):
        return lab["assembled_text"]
    if language == "zh":
        return lab.get("exact_text_zh") or lab.get("exact_text") \
            or lab.get("corrected_text")
    if language == "en":
        return lab.get("exact_text_en") or lab.get("exact_text") \
            or lab.get("corrected_text")
    if lab.get("exact_text_zh") and lab.get("exact_text_en"):
        return lab["exact_text_zh"] + "\n" + lab["exact_text_en"]
    return lab.get("exact_text") or lab.get("corrected_text")


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return {"index": i, "expected_char": x, "observed_char": y,
                    "context_expected": a[max(0, i - 6):i + 7],
                    "context_observed": b[max(0, i - 6):i + 7]}
    if len(a) != len(b):
        i = min(len(a), len(b))
        return {"index": i,
                "expected_char": a[i] if i < len(a) else "<end>",
                "observed_char": b[i] if i < len(b) else "<end>",
                "context_expected": a[max(0, i - 6):i + 7],
                "context_observed": b[max(0, i - 6):i + 7]}
    return None


def language_ok(text, language, allow_latin_terms):
    if language == "zh":
        if not has_cjk(text):
            # language-neutral labels (p < 0.05, ticks, n = 6, units)
            # legitimately have no Chinese in a Chinese figure
            if not has_latin_word(text) or re.search(
                    r"^[^A-Za-z]*[A-Za-z]{1,3}[^A-Za-z]*\d", text or ""):
                return True, ""
            return False, "要求中文版，但标签无中文"
        stripped = text
        for term in allow_latin_terms:
            stripped = stripped.replace(term, "")
        # strip units/symbols that legitimately appear in zh figures
        stripped = re.sub(r"\b(mg|kg|g|mL|L|µL|mm|cm|m|nm|µm|Hz|Pa|kPa|"
                          r"s|min|h|mol|mmol|rpm|°C|K|W|V|A|p|n|t|F|r|"
                          r"CO₂|O₂|H₂O|Fig|ns|SD|SE|CI)\b", "", stripped)
        if has_latin_word(stripped):
            return False, "要求中文版，但出现英文词（非单位/符号）"
        return True, ""
    if language == "en":
        if has_cjk(text):
            return False, "要求英文版，但标签含中文"
        return True, ""
    if language == "bilingual":
        # numeric/symbol-only labels (ticks, p values) need no pair
        if not has_cjk(text) and not has_latin_word(text):
            return True, ""
        # language-neutral symbol labels: IC₅₀ = 12.5 µg/mL, n = 6
        words = re.findall(r"[A-Za-zµμ]+", text)
        if not has_cjk(text) and re.search(r"\d", text) and words \
                and all(len(w) <= 3 for w in words):
            return True, ""
        if not (has_cjk(text) and has_latin_word(text)):
            return False, "要求双语版，但标签只有一种语言"
        return True, ""
    return True, ""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected", required=True)
    p.add_argument("--observed", required=True)
    p.add_argument("--language", required=True,
                   choices=["zh", "en", "bilingual"])
    p.add_argument("--out", required=True)
    p.add_argument("--md")
    p.add_argument("--allow-latin", default="",
                   help="comma-separated latin terms allowed in zh version")
    args = p.parse_args()

    with open(args.expected, encoding="utf-8") as f:
        exp_data = json.load(f)
    exp_labels = exp_data["labels"] if isinstance(exp_data, dict) \
        else exp_data
    with open(args.observed, encoding="utf-8") as f:
        obs_data = json.load(f)
    if isinstance(obs_data, dict) and "labels" in obs_data:
        observed = {l["id"]: l.get("observed_text", "")
                    for l in obs_data["labels"]}
    else:
        observed = dict(obs_data)
    allow = [t.strip() for t in args.allow_latin.split(",") if t.strip()]

    results, failures = [], 0
    for lab in exp_labels:
        exp = expected_text(lab, args.language)
        obs = observed.get(lab.get("id"))
        entry = {"id": lab.get("id"), "role": lab.get("role"),
                 "expected": exp, "observed": obs, "issues": []}
        if exp is None:
            entry["issues"].append("无锁定文本（exact_text 缺失），"
                                   "无法核对，需先补给定文本")
        elif obs is None:
            entry["issues"].append("成图中未找到/未回读该标签（可能被遮挡"
                                   "或遗漏）")
        else:
            if norm(exp) != norm(obs):
                entry["issues"].append("文字与锁定文本不一致")
                entry["first_diff"] = first_diff(norm(exp), norm(obs))
            ok, why = language_ok(obs, args.language, allow)
            if not ok:
                entry["issues"].append(why)
        entry["status"] = "PASS" if not entry["issues"] else "FAIL"
        failures += entry["status"] == "FAIL"
        results.append(entry)
    extra = sorted(set(observed) - {l.get("id") for l in exp_labels})
    verdict = "PASS" if failures == 0 and not extra else "FAIL"
    report = {"language": args.language, "verdict": verdict,
              "labels_checked": len(results), "failures": failures,
              "extra_observed_ids": extra, "results": results,
              "note": "回读文本由执行者从成图逐字转录/OCR；本脚本做"
                      "逐字比对与语言版本检查。非目标图形是否保持原样"
                      "须另行目视比对原图（见 verification-checklist）。"}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    if args.md:
        lines = ["# 标签核对报告", "",
                 f"语言版本：{args.language}；结论：**{verdict}**"
                 f"（{len(results)} 个标签，{failures} 个失败）", ""]
        for r in results:
            lines.append(f"## {r['id']}：{r['status']}")
            lines.append(f"- 应为：{r['expected']!r}")
            lines.append(f"- 实见：{r['observed']!r}")
            for i in r["issues"]:
                lines.append(f"- 问题：{i}")
            if r.get("first_diff"):
                d = r["first_diff"]
                lines.append(f"- 首个差异 @ {d['index']}：应为 "
                             f"{d['expected_char']!r}，实见 "
                             f"{d['observed_char']!r}")
            lines.append("")
        with open(args.md, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    print(f"verify: {verdict} ({len(results)} labels, "
          f"{failures} failures) -> {args.out}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
