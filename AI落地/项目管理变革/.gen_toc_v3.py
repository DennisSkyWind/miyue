#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按正文成稿反向生成《详细目录 v3.0（与正文同步）》
- 每章：章号 + 章标题（取正文 H1）+ 各小节标题（取正文 H2）+ 图示清单 + 金句 + 素材来源行
- 不改任何正文，只生成新目录
"""
import re, os, glob

B = "miyue/AI落地/项目管理变革/"
BODY = B + "正文/"

CH_ORDER = ["引言"] + [f"第{i:02d}章" for i in range(1, 19)]

def chap_key(fn):
    if fn.startswith("引言"):
        return ("引言", 0)
    m = re.match(r"第(\d+)章", fn)
    return ("第%02d章" % int(m.group(1)), int(m.group(1)))

def clean(s):
    return s.replace("**", "").strip()

out = []
out.append("# 《大模型时代的项目管理变革》· 详细目录 v3.0（与正文同步）\n")
out.append("> ★ 本目录由**正文成稿反向生成**（2026-11-19 第二遍通读校订时同步），与正文逐节一致；")
out.append("> 规划版 v2.0 保留在 `详细目录_v2.0.md`，其小节标题/图号/金句已与正文脱节，**以本文件为准**。\n")
out.append("\n---\n")

items = []
for f in sorted(glob.glob(BODY + "*.md")):
    fn = os.path.basename(f)
    if "_空壳旧文件" in fn:
        continue
    if fn.startswith("附录"):
        key = ("附录", 100 + int(re.search(r"附录([A-F])", fn).group(1).encode()[0] - 65))
    else:
        key = chap_key(fn)
    t = open(f, encoding="utf-8").read()
    h1 = clean(re.search(r"^#\s+(.+)$", t, re.M).group(1))
    secs = re.findall(r"^##\s+(.+)$", t, re.M)
    figs = re.findall(r"📊\s*图\s*([0-9]+-[0-9]+)：(.+?)(?:（后续统一用 HTML/CSS 绘制）)?\s*$", t, re.M)
    says = re.findall(r">\s*\*\*金句\*\*[：:]\s*(.+)", t)
    srcs = re.findall(r"\*素材来源[:：]\s*(.+?)\*", t)
    items.append((key, fn, h1, secs, figs, says, srcs))

items.sort(key=lambda x: x[0])

for key, fn, h1, secs, figs, says, srcs in items:
    out.append(f"\n## {h1}\n")
    for s in secs:
        out.append(f"- **{clean(s)}**")
    if figs:
        figline = " ｜ ".join(f"**图 {n}** {clean(d)}" for n, d in figs)
        out.append(f"- 图示：{figline}")
    if says:
        out.append("- 金句：\n" + "\n".join(f"  - {clean(s)}" for s in says))
    if srcs:
        out.append("- 素材来源（合并去重）：\n" + "\n".join(f"  - {clean(s)}" for s in srcs[:12]))
    out.append(f"- ★ 文件：`正文/{fn}`\n")

p = B + "详细目录_v3.0_与正文同步.md"
open(p, "w", encoding="utf-8").write("\n".join(out))
print("生成", p, "章节数", len(items))
