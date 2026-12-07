#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第二遍通读校订 · 全书结构级检查"""
import re, os, glob, json, collections

BASE = "miyue/AI落地/项目管理变革"
BODY = os.path.join(BASE, "正文")
files = sorted(glob.glob(os.path.join(BODY, "*.md")))
files = [f for f in files if "_空壳旧文件" not in f]

FIVE = ["现象", "为什么", "怎么识别自己在坑里", "正确做法"]
issues = collections.defaultdict(list)
all_figs = {}
all_sayings = []

for f in files:
    name = os.path.basename(f)
    t = open(f, encoding="utf-8").read()
    if "状态：撰写中" in t:
        issues["状态仍为撰写中"].append(name)
    # 小节切分
    secs = re.split(r"\n## ", t)
    head = secs[0]
    for s in secs[1:]:
        title = s.split("\n", 1)[0].strip()
        for k in FIVE:
            if f"**{k}**" not in s:
                issues[f"缺五段式·{k}"].append(f"{name} → {title}")
        if "金句" not in s:
            issues["缺金句"].append(f"{name} → {title}")
    # 金句长度
    for m in re.finditer(r">\s*\*\*金句\*\*[：:]\s*(.+)", t):
        s = m.group(1).strip()
        n = len(re.findall(r"[\u4e00-\u9fff]", s))
        all_sayings.append((name, s, n))
        if n > 25:
            issues[f"金句超25字({n})"].append(f"{name} → {s}")
    # 图示占位
    for m in re.finditer(r"📊\s*图\s*([0-9]+-[0-9]+)", t):
        all_figs.setdefault(m.group(1), []).append(name)
    # 待核实标记
    for m in re.finditer(r"【待核实[^\]】]{0,80}】", t):
        issues["待核实标记"].append(f"{name} → {m.group(0)[:60]}")

# 图号重复
for k, v in all_figs.items():
    if len(v) > 1:
        issues["图号重复"].append(f"{k}: {v}")

# 金句重复
def norm(s):
    return re.sub(r"[^\u4e00-\u9fff]", "", s)
seen = {}
for name, s, n in all_sayings:
    k = norm(s)
    if k in seen:
        issues["金句重复"].append(f"{seen[k]} == {name}: {s}")
    seen[k] = name

# 交叉引用章节有效性
chaps = set()
for f in files:
    n = os.path.basename(f)
    m = re.match(r"第(\d+)章", n)
    if m:
        chaps.add(int(m.group(1)))
refs = collections.Counter()
for f in files:
    t = open(f, encoding="utf-8").read()
    for m in re.finditer(r"第\s*([0-9]{1,2})\s*章", t):
        c = int(m.group(1))
        refs[c] += 1
        if c not in chaps and c <= 18:
            issues["章节引用失效"].append(f"{os.path.basename(f)} → 第{c}章")

print("=" * 70)
print(f"文件数 {len(files)}  图示占位 {len(all_figs)}  金句 {len(all_sayings)}")
print("=" * 70)
for k in sorted(issues, key=lambda x: -len(issues[x])):
    print(f"\n【{k}】共 {len(issues[k])} 处")
    for v in issues[k][:60]:
        print("   -", v)
json.dump({k: v for k, v in issues.items()}, open("/tmp/check_v2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
