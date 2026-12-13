#!/usr/bin/env python3
"""Assemble /app/output/result.json honoring the case output_contract.

Reads /input/case.json (or --case), extracts case_id and the output
contract fields, merges values the agent actually produced (--values
JSON), and reports any mandatory contract field still missing instead
of inventing it.

Usage:
  python3 assemble_result.py --case /input/case.json \
      --values /app/work/result_values.json --out /app/output/result.json
  python3 assemble_result.py --case case.json --out result.json \
      --status completed --image output.png \
      --verification verification_report.json

Contract shapes handled: output_contract as list of field names, list
of {"name":..., "required":bool}, or dict {field: {...}}; also
required_outputs / outputs. Unknown shapes: fields are taken from
--values and the gap is reported in limitations.
"""
import argparse
import json
import os
import sys


def contract_fields(case):
    contract = case.get("output_contract") or case.get("required_outputs") \
        or case.get("outputs")
    fields = []
    if isinstance(contract, list):
        for item in contract:
            if isinstance(item, str):
                fields.append((item, True))
            elif isinstance(item, dict):
                name = item.get("name") or item.get("field") or item.get("id")
                if name:
                    fields.append((name, bool(item.get("required", True))))
    elif isinstance(contract, dict):
        nested = contract.get("required_fields") or contract.get("fields") \
            or contract.get("properties") or contract.get("required")
        if nested is not None and not isinstance(nested, (str, bool)):
            return contract_fields({"output_contract": nested})
        for name, spec in contract.items():
            required = True
            if isinstance(spec, dict):
                required = bool(spec.get("required", True))
            fields.append((name, required))
    return fields


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case", required=True)
    p.add_argument("--values", help="JSON object of produced values")
    p.add_argument("--out", required=True)
    p.add_argument("--status", default="completed")
    p.add_argument("--image", help="path/name of corrected figure")
    p.add_argument("--verification", help="verification report path")
    p.add_argument("--language", help="zh|en|bilingual actually produced")
    p.add_argument("--allow-missing", action="store_true",
                   help="exit 0 even if contract fields are missing "
                        "(they are still listed in limitations)")
    args = p.parse_args()

    with open(args.case, encoding="utf-8") as f:
        case = json.load(f)
    case_id = case.get("case_id") or case.get("id") \
        or os.path.splitext(os.path.basename(args.case))[0]
    values = {}
    if args.values and os.path.exists(args.values):
        with open(args.values, encoding="utf-8") as f:
            values = json.load(f)

    result = {"case_id": case_id, "status": args.status}
    if args.language:
        result["language_version"] = args.language
    if args.image:
        result["output_image"] = args.image
    if args.verification:
        result["label_verification"] = args.verification
    result.update(values)
    result["case_id"] = case_id  # never let values overwrite the id
    # Fill common contract-name aliases from the values actually produced,
    # so e.g. a contract asking for image_file is satisfied by --image.
    aliases = {
        "output_image": ("image_file", "image", "output_image_file",
                         "corrected_image", "figure", "output_figure"),
        "language_version": ("language", "target_language",
                             "output_language"),
        "label_verification": ("verification", "verification_file",
                               "verification_report",
                               "label_verification_file"),
        "status": ("result_status",),
    }
    contract_names = {name for name, _ in contract_fields(case)}
    for canonical, names in aliases.items():
        if canonical in result:
            for name in names:
                if name in contract_names:
                    result.setdefault(name, result[canonical])

    fields = contract_fields(case)
    missing = [name for name, req in fields
               if req and name not in result]
    if missing:
        result.setdefault("limitations", []).append(
            "output_contract 必填字段尚未产出：" + ", ".join(missing))
    if not fields:
        result.setdefault("limitations", []).append(
            "case.json 未解析出 output_contract 字段清单，"
            "result.json 按通用字段组装，提交前人工核对 task.md")
    result.setdefault("sources", ["input case materials as given"])
    result.setdefault("uncertainty", [])
    result.setdefault("limitations", [])

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"result: case_id={case_id}, contract fields={len(fields)}, "
          f"missing={missing} -> {args.out}")
    return 0 if (not missing or args.allow_missing) else 1


if __name__ == "__main__":
    sys.exit(main())
