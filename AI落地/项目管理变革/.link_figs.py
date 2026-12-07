#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""正文图示占位 → 改为引用已完成的图版文件；随后重建合订本"""
import re, glob, os

BASE = "miyue/AI落地/项目管理变革/"
BODY = BASE + "正文/"
FIG = BASE + "图版/"

n = 0
for f in sorted(glob.glob(BODY + "*.md")):
    t = open(f, encoding="utf-8").read()
    orig = t

    def rep(m):
        global n
        num, desc = m.group(1), m.group(2)
        desc = desc.replace("（后续统一用 HTML/CSS 绘制）", "").strip()
        if not os.path.exists(FIG + f"fig_{num}.svg"):
            return m.group(0)
        n += 1
        return (f"> 📊 图 {num}：{desc}\n>\n"
                f"> ![图 {num}](../图版/fig_{num}.svg)")

    t = re.sub(r">\s*📊\s*图\s*([0-9]+-[0-9]+)：(.+)", rep, t)
    if t != orig:
        open(f, "w", encoding="utf-8").write(t)
print("正文图占位替换：", n, "处")

# 重建合订本
import subprocess
subprocess.run(["python3", BASE + ".build_review.py"], check=True)
