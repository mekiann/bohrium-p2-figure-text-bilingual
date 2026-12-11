#!/usr/bin/env python3
"""Preflight a submission package before submitting / before use.

Checks (from the challenge's Harbor conventions):
- only text files: .md .txt .json .yaml .yml .toml .csv .tex .py .sh
  .js .html .css .svg and extension-less LICENSE (no .log/.pdf/.png…)
- at most 50 files, single file <= 500 KB, total <= 2 MB, no symlinks
- SKILL.md at root with name/description YAML frontmatter
- SUBMISSION.md at root with 好任务 / 好作品 / 好效果 sections
- GITHUB_URL.txt first line is a URL (if present)
- no obvious credential strings

Usage: python3 preflight.py [--root submission-dir]
Exit 0 = PASS, 1 = FAIL.
"""
import argparse
import os
import re
import sys

ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv",
           ".tex", ".py", ".sh", ".js", ".html", ".css", ".svg"}
SECRET_RE = re.compile(
    r"(PLAYGROUND_TOKEN\s*=|api[_-]?key\s*[:=]\s*\S+|"
    r"password\s*[:=]\s*\S+|Bearer\s+[A-Za-z0-9._-]{16,})", re.IGNORECASE)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", default=".")
    args = p.parse_args()
    root = args.root
    problems, files, total = [], [], 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in ("__pycache__", ".git")]
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            if os.path.islink(path):
                problems.append(f"符号链接不允许：{rel}")
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext not in ALLOWED and name != "LICENSE":
                problems.append(f"不允许的文件类型：{rel}")
            size = os.path.getsize(path)
            total += size
            if size > 500 * 1024:
                problems.append(f"单文件超 500 KB：{rel} ({size} B)")
            files.append(rel)
            if ext in ALLOWED or name == "LICENSE":
                try:
                    with open(path, encoding="utf-8") as f:
                        if SECRET_RE.search(f.read()):
                            problems.append(f"疑似凭证字符串：{rel}")
                except (UnicodeDecodeError, OSError):
                    problems.append(f"非 UTF-8 文本：{rel}")
    if len(files) > 50:
        problems.append(f"文件数 {len(files)} > 50")
    if total > 2 * 1024 * 1024:
        problems.append(f"总大小 {total} B > 2 MB")

    skill = os.path.join(root, "SKILL.md")
    if not os.path.exists(skill):
        problems.append("缺根目录 SKILL.md")
    else:
        head = open(skill, encoding="utf-8").read(2000)
        if not head.startswith("---") or "name:" not in head \
                or "description:" not in head:
            problems.append("SKILL.md 缺 name/description frontmatter")
    sub = os.path.join(root, "SUBMISSION.md")
    if not os.path.exists(sub):
        problems.append("缺根目录 SUBMISSION.md")
    else:
        body = open(sub, encoding="utf-8").read()
        for section in ("好任务", "好作品", "好效果"):
            if section not in body:
                problems.append(f"SUBMISSION.md 缺「{section}」部分")
    gh = os.path.join(root, "GITHUB_URL.txt")
    if os.path.exists(gh):
        first = open(gh, encoding="utf-8").readline().strip()
        if not first.startswith("http"):
            problems.append("GITHUB_URL.txt 第一行不是 URL")

    print(f"preflight: {len(files)} files, {total} bytes")
    for f in sorted(files):
        print(f"  {f}")
    if problems:
        print("FAIL:")
        for prob in problems:
            print(f"  - {prob}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
