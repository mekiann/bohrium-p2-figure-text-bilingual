#!/usr/bin/env python3
"""Detect scientific-figure text problems and batch-fix labels.

Rule library for figure labels (axis titles, legends, annotations,
captions): number-unit spacing, p-value format, sub/superscripts,
Greek letters, unit case, zh-en spacing, punctuation width, etc.

Golden rule: when a label carries `exact_text` (given by the case),
that string is authoritative and is used verbatim. Rules only *flag*
problems in the original and explain the change; they never override
given text. Rule-based auto-fix is applied only to labels without
exact text, and only for fixes marked safe.

Usage:
  python3 check_text.py detect --labels labels.json --out issues.json [--md issues.md]
  python3 check_text.py fix    --labels labels.json --out corrected.json \
                               --changelog change_log.md [--issues issues.json]

labels.json schema:
  {"case_id": "...", "target_language": "zh|en|bilingual",
   "labels": [{"id": "L1", "role": "axis_y", "location": "...",
               "original_text": "细胞存活率(%)",
               "exact_text": "细胞存活率 (%)",          // optional, wins
               "exact_text_zh": "...", "exact_text_en": "..."}]}
A bare list of labels, or {"labels": [...]}, are also accepted.
Plain text input: --text file.txt treats each non-empty line as a label.
"""
import argparse
import json
import re
import sys

# ---------------------------------------------------------------- rules
# Each rule: id, severity, description, finder(text) -> list of
# (matched, suggestion, reason). Suggestion None means flag-only.

SUPER = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵",
         "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹", "-": "⁻", "+": "⁺"}
SUB = {"0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅",
       "6": "₆", "7": "₇", "8": "₈", "9": "₉"}

CHEMICALS = {  # plain-text formula -> subscripted form (unambiguous only)
    "CO2": "CO₂", "H2O": "H₂O", "O2": "O₂", "N2": "N₂", "H2": "H₂",
    "CH4": "CH₄", "NH3": "NH₃", "SO2": "SO₂", "NO2": "NO₂",
    "H2O2": "H₂O₂", "CaCl2": "CaCl₂", "NaCl": "NaCl",
}
GREEK_WORDS = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
               "epsilon": "ε", "lambda": "λ", "mu": "μ", "sigma": "σ",
               "omega": "ω", "theta": "θ", "phi": "φ", "pi": "π"}
UNITS = (r"(?:mg|kg|g|mL|L|µL|μL|uL|mm|cm|km|m|nm|µm|μm|um|Hz|kHz|MHz|"
         r"Pa|kPa|MPa|s|min|h|mol|mmol|µmol|μmol|rpm|°C|K|W|mW|V|mV|A|mA|"
         r"cells|CFU|OD)")


def _find(pattern, text, make):
    out = []
    for m in re.finditer(pattern, text):
        sug, reason = make(m)
        if sug is not None and sug == m.group(0):
            continue
        out.append((m.group(0), sug, reason))
    return out


RULES = []


def rule(rid, severity, desc):
    def deco(fn):
        RULES.append({"id": rid, "severity": severity, "desc": desc,
                      "finder": fn})
        return fn
    return deco


@rule("R01", "error", "数值与单位之间缺空格 (number-unit spacing)")
def r01(t):
    # 5mg, 10mL, 37℃ handled by R19; % and °C take no space by convention
    return _find(rf"(?<=\d)(?:{UNITS})\b", t,
                 lambda m: (f" {m.group(0)}",
                            "SI 写法：数值与单位间留空格，如 5 mg、10 mL"))


@rule("R02", "warn", "百分号前多余空格 (space before %)")
def r02(t):
    return _find(r"\d\s+%", t,
                 lambda m: (m.group(0).replace(" ", ""),
                            "百分号紧贴数值：10%，不写 10 %"))


@rule("R03", "error", "p 值格式 (p-value format)")
def r03(t):
    out = []
    out += _find(r"\bP\s*([<>=])\s*(\d*\.\d+)", t,
                 lambda m: (f"p {m.group(1)} {m.group(2)}",
                            "p 小写斜体，与符号、数值间留空格：p < 0.05"))
    out += _find(r"\bp([<>=])(\d)", t,
                 lambda m: (f"p {m.group(1)} {m.group(2)}",
                            "p 与比较符号、数值间留空格：p < 0.05"))
    out += _find(r"\bp\s*([<>=])\s*\.(\d+)", t,
                 lambda m: (f"p {m.group(1)} 0.{m.group(2)}",
                            "小数点前补 0：p < 0.001，不写 p < .001"))
    return out


@rule("R04", "warn", "乘号误用字母 x (x used as multiplication sign)")
def r04(t):
    return _find(r"\d\s*[xX]\s*10", t,
                 lambda m: (re.sub(r"[xX]", "×", m.group(0)),
                            "科学计数法用乘号 ×：3 × 10⁵"))


@rule("R05", "warn", "连字符误用为负号/范围号 (hyphen as minus/range)")
def r05(t):
    out = _find(r"(?<![\d\w])-\d", t,
                lambda m: ("−" + m.group(0)[1:],
                           "负号用减号 − (U+2212)，不用连字符 -"))
    out += _find(r"\d\s*-\s*\d", t,
                 lambda m: (re.sub(r"\s*-\s*", "–", m.group(0)),
                            "数值范围用 en dash：10–20"))
    return out


@rule("R06", "warn", "希腊字母拼写为英文单词 (spelled-out Greek letter)")
def r06(t):
    out = []
    for word, sym in GREEK_WORDS.items():
        # only when adjacent to symbol-ish context: = < > digit ( or end
        for m in re.finditer(rf"\b{word}\b(?=\s*(?:[=<>≤≥(]|\d|$))", t,
                             re.IGNORECASE):
            if word == "pi" and m.group(0)[0].isupper():
                continue
            out.append((m.group(0), sym,
                        f"希腊字母用符号 {sym}，不拼写为 {word}"))
    return out


@rule("R07", "error", "化学式下标未下标 (chemical subscript)")
def r07(t):
    out = []
    for plain, fixed in CHEMICALS.items():
        if plain == fixed:
            continue
        for m in re.finditer(rf"(?<![A-Za-z0-9]){plain}(?![0-9])", t):
            out.append((m.group(0), fixed,
                        f"化学式下标：{plain} → {fixed}"))
    return out


@rule("R08", "warn", "上下标平写 (plain-text super/subscript)")
def r08(t):
    out = []
    out += _find(r"10\^(-?\d+)", t,
                 lambda m: ("10" + "".join(SUPER[c] for c in m.group(1)),
                            "指数用上标：10⁵，不写 10^5"))
    out += _find(r"\b(m|cm|mm|km)(2|3)\b", t,
                 lambda m: (m.group(1) + SUPER[m.group(2)],
                            "面积/体积单位指数上标：m²、cm³"))
    out += _find(r"\b(cm|m|mm)-([123])\b", t,
                 lambda m: (m.group(1) + "⁻" + SUPER[m.group(2)],
                            "倒数单位指数上标：cm⁻³"))
    return out


@rule("R09", "error", "单位大小写错误 (unit case)")
def r09(t):
    fixes = [(r"\bML\b", "mL", "毫升 mL：m 小写、L 大写"),
             (r"\bHZ\b|\bhz\b", "Hz", "赫兹 Hz"),
             (r"\bpa\b|\bPA\b", "Pa", "帕斯卡 Pa"),
             (r"°K\b", "K", "开尔文不加度号：K，不写 °K"),
             (r"\bKG\b|\bKg\b", "kg", "千克 kg 全小写"),
             (r"\bMG\b", "mg", "毫克 mg 全小写（Mg 是镁/兆克，勿混）")]
    out = []
    for pat, sug, reason in fixes:
        out += _find(pat, t, lambda m, s=sug, r=reason: (s, r))
    return out


@rule("R10", "warn", "中英文之间缺空格 (zh-en spacing)")
def r10(t):
    out = []
    for m in re.finditer(r"[\u4e00-\u9fff][A-Za-z]|[A-Za-z][\u4e00-\u9fff]", t):
        s = m.group(0)
        out.append((s, s[0] + " " + s[1],
                    "中文与英文/数字之间留一个空格（盘古之白）"))
    for m in re.finditer(r"[A-Za-z]\d[\u4e00-\u9fff]", t):
        s = m.group(0)  # CO2培养箱 -> CO2 培养箱
        out.append((s, s[:2] + " " + s[2],
                    "英文/化学式与中文之间留一个空格"))
    return out


@rule("R11", "warn", "中英文标点混用 (full/half-width punctuation)")
def r11(t):
    out = []
    if re.search(r"[\u4e00-\u9fff]", t):
        out += _find(r"[\u4e00-\u9fff][,;:?!]", t,
                     lambda m: (m.group(0)[0] +
                                {",": "，", ";": "；", ":": "：",
                                 "?": "？", "!": "！"}[m.group(0)[1]],
                                "中文语境用全角标点"))
        out += _find(r"\([^)]*[\u4e00-\u9fff][^)]*\)", t,
                     lambda m: ("（" + m.group(0)[1:-1] + "）",
                                "中文括号用全角（）"))
        out += _find(r"[\u4e00-\u9fff]\([^)]*\)", t,
                     lambda m: (m.group(0)[0] + " (" + m.group(0)[2:],
                                "中文轴标单位括号前留空格：存活率 (%)"))
    else:
        out += _find(r"[，。；：？！（）]", t,
                     lambda m: ({"，": ",", "。": ".", "；": ";", "：": ":",
                                 "？": "?", "！": "!", "（": "(",
                                 "）": ")"}[m.group(0)],
                                "英文语境用半角标点"))
    return out


@rule("R12", "info", "多余空格 (extra whitespace)")
def r12(t):
    out = []
    if t != t.strip():
        out.append((repr(t), t.strip(), "去除首尾空格"))
    out += _find(r" {2,}", t, lambda m: (" ", "多个空格合并为一个"))
    return out


@rule("R13", "info", "显著性标注需图注定义 (significance stars)")
def r13(t):
    return _find(r"\*{1,4}|\bns\b", t,
                 lambda m: (None,
                            "星号/ns 须在图注中定义阈值（如 *p < 0.05），"
                            "且全文一致；勿自行改动星号个数"))


@rule("R14", "warn", "± 两侧空格 (plus-minus spacing)")
def r14(t):
    return _find(r"\d±\d", t,
                 lambda m: (m.group(0).replace("±", " ± "),
                            "均值 ± 标准差两侧留空格：5.2 ± 0.3"))


@rule("R18", "error", "微符号误写为字母 u (u for micro sign)")
def r18(t):
    out = []
    out += _find(r"\d\s*u(m|L|l|mol|g)\b", t,
                 lambda m: (m.group(0).replace("u", "µ", 1),
                            "微用 µ：µm、µL，不写 um、uL"))
    return out


@rule("R19", "warn", "摄氏度符号 (degree Celsius)")
def r19(t):
    return _find(r"℃", t,
                 lambda m: ("°C", "用 °C（度号+大写 C），不用合字 ℃"))


@rule("R20", "warn", "近似/比较符号平写 (ASCII math symbols)")
def r20(t):
    fixes = [(r">=", "≥"), (r"<=", "≤"), (r"\+/-", "±"), (r"~(?=\d)", "≈ ")]
    out = []
    for pat, sug in fixes:
        out += _find(pat, t,
                     lambda m, s=sug: (s, f"用数学符号 {s.strip()}，不用 ASCII 平写"))
    return out


@rule("R21", "info", "斜体变量/正体单位提示 (italic variables)")
def r21(t):
    # flag-only: single latin letters used as variables next to = or numbers
    return _find(r"(?<![A-Za-z])[A-Za-z]\s*=", t,
                 lambda m: (None,
                            "变量斜体（p、n、t、F、r…），单位与函数名正体；"
                            "排版时确认，勿把单位也斜体"))


def detect_text(text):
    issues = []
    for r in RULES:
        for matched, suggestion, reason in r["finder"](text):
            issues.append({"rule": r["id"], "severity": r["severity"],
                           "desc": r["desc"], "matched": matched,
                           "suggestion": suggestion, "reason": reason})
    return issues


def load_labels(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return {"labels": data}
    return data


def apply_safe_fixes(text, issues):
    """Apply suggestion replacements (longest match first). Flag-only
    issues (suggestion None) are never applied."""
    fixed = text
    applied = []
    for iss in sorted([i for i in issues if i["suggestion"] is not None],
                      key=lambda i: -len(i["matched"])):
        matched = iss["matched"]
        if matched.startswith("'") and matched.endswith("'"):
            continue  # repr() of whitespace issue; handled by strip below
        if matched in fixed:
            fixed = fixed.replace(matched, iss["suggestion"], 1)
            applied.append(iss)
    fixed = re.sub(r" {2,}", " ", fixed).strip()
    return fixed, applied


def cmd_detect(args):
    if args.text:
        with open(args.text, encoding="utf-8") as f:
            labels = [{"id": f"L{i+1}", "original_text": line.strip()}
                      for i, line in enumerate(f) if line.strip()]
        data = {"labels": labels}
    else:
        data = load_labels(args.labels)
    report = {"case_id": data.get("case_id"),
              "target_language": data.get("target_language"),
              "labels": []}
    total = 0
    for lab in data["labels"]:
        text = lab.get("original_text", "")
        issues = detect_text(text)
        total += len(issues)
        report["labels"].append({"id": lab.get("id"),
                                 "role": lab.get("role"),
                                 "original_text": text,
                                 "issue_count": len(issues),
                                 "issues": issues})
    report["total_issues"] = total
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    if args.md:
        lines = ["# 文字问题检测报告", "",
                 f"共 {len(report['labels'])} 个标签，{total} 处问题。", ""]
        for entry in report["labels"]:
            lines.append(f"## {entry['id']}（{entry.get('role') or '-'}）"
                         f"：{entry['original_text']}")
            if not entry["issues"]:
                lines.append("- 无问题")
            for i in entry["issues"]:
                sug = f" → `{i['suggestion']}`" if i["suggestion"] else "（仅提示）"
                lines.append(f"- [{i['rule']}/{i['severity']}] "
                             f"`{i['matched']}`{sug}：{i['reason']}")
            lines.append("")
        with open(args.md, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    print(f"detect: {len(report['labels'])} labels, {total} issues "
          f"-> {args.out}")
    return 0


def cmd_fix(args):
    data = load_labels(args.labels)
    corrected = {"case_id": data.get("case_id"),
                 "target_language": data.get("target_language"),
                 "labels": []}
    changelog = ["# 改动清单（原文 → 改后 → 理由）", "",
                 "原则：给定 exact_text 原样采用；无给定文本时才用规则库"
                 "安全修正。任何改动不改变数据含义。", ""]
    all_issues = []
    for lab in data["labels"]:
        original = lab.get("original_text", "")
        issues = detect_text(original)
        all_issues.append({"id": lab.get("id"), "issues": issues})
        entry = dict(lab)
        exact = lab.get("exact_text")
        if exact is not None:
            final = exact
            source = "given_exact_text"
            reasons = ["采用题目给定的准确文字，原样使用"]
            reasons += [f"[{i['rule']}] {i['reason']}" for i in issues]
        elif lab.get("exact_text_zh") or lab.get("exact_text_en"):
            final = original  # bilingual assembly is bilingual.py's job
            source = "given_bilingual_pair"
            reasons = ["中英对照已给定，由 bilingual.py 组装，不在此改写"]
        else:
            final, applied = apply_safe_fixes(original, issues)
            source = "rule_fix" if applied else "unchanged"
            reasons = [f"[{i['rule']}] {i['reason']}" for i in applied]
            flag_only = [i for i in issues if i["suggestion"] is None]
            reasons += [f"[{i['rule']}]（仅提示，未改）{i['reason']}"
                        for i in flag_only]
        entry["corrected_text"] = final
        entry["correction_source"] = source
        entry["issues_found"] = [i["rule"] for i in issues]
        corrected["labels"].append(entry)
        changelog.append(f"## {lab.get('id')}（{lab.get('role') or '-'}）")
        changelog.append(f"- 原文：{original}")
        changelog.append(f"- 改后：{final}")
        changelog.append(f"- 来源：{source}")
        for r in reasons:
            changelog.append(f"- 理由：{r}")
        changelog.append("")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(corrected, f, ensure_ascii=False, indent=2)
    with open(args.changelog, "w", encoding="utf-8") as f:
        f.write("\n".join(changelog))
    if args.issues:
        with open(args.issues, "w", encoding="utf-8") as f:
            json.dump({"labels": all_issues}, f, ensure_ascii=False, indent=2)
    changed = sum(1 for e in corrected["labels"]
                  if e["corrected_text"] != e.get("original_text"))
    print(f"fix: {len(corrected['labels'])} labels, {changed} changed "
          f"-> {args.out}, {args.changelog}")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect")
    d.add_argument("--labels")
    d.add_argument("--text")
    d.add_argument("--out", required=True)
    d.add_argument("--md")
    d.set_defaults(fn=cmd_detect)
    fx = sub.add_parser("fix")
    fx.add_argument("--labels", required=True)
    fx.add_argument("--out", required=True)
    fx.add_argument("--changelog", required=True)
    fx.add_argument("--issues")
    fx.set_defaults(fn=cmd_fix)
    args = p.parse_args()
    if args.cmd == "detect" and not (args.labels or args.text):
        p.error("detect needs --labels or --text")
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
