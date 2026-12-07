#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建终稿 md：正文目录 → 按 ORDER 拼接 → 追加文末勘误段"""
import re, os, glob
B = "miyue/AI落地/项目管理变革/"
FINAL = B + "《大模型时代的项目管理变革》_终稿_v1.0_2026-11-20.md"
s = open(FINAL, encoding="utf-8").read()

# 拆分：head（扉页+目录）/ body(各篇) / tail(勘误)
i_tail = s.index("# 待确认与勘误（Q16~Q23）")
head, tail = s[:i_tail], s[i_tail:]

ORDER = ["引言_AI项目没有结束所以管理方式必须先变.md"] + [
    f"第{i:02d}章_{n}.md" for i, n in [
        (1, "AI项目没有结束"), (2, "三个快与两条轨"), (3, "增益型与门槛型"),
        (4, "业务部门的能力阶梯"), (5, "编排会过时底座不会"), (6, "需求怎么进来"),
        (7, "基建合并场景不合并"), (8, "评价指标也会过期"), (9, "人人皆软件"),
        (10, "统一底座不等于统一界面"), (11, "核心要素与最小要素集"), (12, "面向Agent的说明书"),
        (13, "多层智能体与逐级汇总"), (14, "从制度到关键指标"), (15, "选一个阻力最小的战场"),
        (16, "项目不背培训"), (17, "永续治理"), (18, "失误清单_回归复现与假逾期")]] + [
    "附录A_与既有管理框架的对照.md", "附录B_需求评估表模板.md",
    "附录C_核心要素集与最小要素契约模板.md", "附录D_指标说明书模板.md",
    "附录E_落地自检20条.md", "附录F_术语表.md"]

parts = []
for fn in ORDER:
    p = B + "正文/" + fn
    t = open(p, encoding="utf-8").read().rstrip() + "\n"
    parts.append(f"<!-- ===== {fn} ===== -->\n\n{t}\n\n---\n\n")

# 保留原 head 中到正文前的分隔
m = re.search(r"\n\n\n<!-- ===== 引言", head)
head = head[:m.start()] + "\n\n\n"
out = head + "\n".join(parts) + "\n" + tail
open(FINAL, "w", encoding="utf-8").write(out)
cn = len(re.findall(r'[\u4e00-\u9fff]', out))
print("重建完成:", os.path.getsize(FINAL)/1024, "KB,", cn, "中文字")
