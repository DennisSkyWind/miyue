#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图版自动质检：越界、空图、节点过少、类别分布"""
import re, glob, os, json, collections

BASE = "miyue/AI落地/项目管理变革/"
OUT = BASE + "图版/"
cards = json.load(open(OUT + "_index.json", encoding="utf-8"))
issues = collections.defaultdict(list)
stats = collections.Counter()

for c in cards:
    p = OUT + c["file"]
    s = open(p, encoding="utf-8").read()
    stats[c["kind"]] += 1
    if "待作者补充" in s:
        issues["空图（图题未给出结构）"].append(c["num"])
    texts = re.findall(r'<text x="([\d.]+)"[^>]*>([^<]*)</text>', s)
    n_text = len(texts)
    if n_text <= 1:
        issues["文本过少（疑似空图）"].append(f'{c["num"]}({n_text})')
    for x, t in texts:
        xf = float(x)
        if xf < 0 or xf > 900:
            issues["文本越界"].append(f'{c["num"]}:{t[:16]}')
    # 盒子数量
    nb = s.count("<rect")
    if nb <= 1:
        issues["无节点框"].append(c["num"])
    # 节点数（rect 减背景板）
    stats["节点框总数"] += nb - 1

print("=" * 62)
print("图版质检：", len(cards), "张")
print("版式分布：", dict(stats))
print("=" * 62)
if not issues:
    print("✅ 未发现自动可检问题")
for k, v in issues.items():
    print(f"\n【{k}】{len(v)} 处")
    for x in v[:30]:
        print("   -", x)

# 列出节点最少的图，供人工补
print("\n--- 节点最少的 12 张（优先人工确认）---")
rows = []
for c in cards:
    s = open(OUT + c["file"], encoding="utf-8").read()
    rows.append((s.count("<rect") - 1, c["num"], c["cap"][:40]))
for n, num, cap in sorted(rows)[:12]:
    print(f"  {num}  节点{n:2d}  {cap}")
