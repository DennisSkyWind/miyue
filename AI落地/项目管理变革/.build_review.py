#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布前脱敏收口 + 合并全书 md"""
import glob, os, re, shutil

BASE = "miyue/AI落地/项目管理变革/"
BODY = BASE + "正文/"

def patch(fn, pairs):
    p = BODY + fn
    t = open(p, encoding="utf-8").read()
    for o, n in pairs:
        if o not in t:
            print("  miss:", fn, o[:40]); continue
        t = t.replace(o, n)
    open(p, "w", encoding="utf-8").write(t)
    print("  ok:", fn)

patch("第06章_需求怎么进来.md", [
    ("（★ 作者 2026-11-16 确认的模糊口径，此前口述的 157 作废，不必纠结精确值）",
     "（★ 作者 2026-11-16 确认的模糊口径，此前口述的 157 作废，不必纠结精确值）"),
    ('**IT 部门（作者所在企业内部称之为“某技术数据团队”，⚠️ 该指代待确认，疑为某技术/数据域团队）评技术**',
     '**IT 部门（★ 原为作者所在企业的内部代称，此处已泛化；具体指向待确认，疑为某技术/数据域团队）评技术**'),
    ("R2-Q8（某技术数据团队＝IT 部门及其团队，作者 2026-11-16 确认）",
     "R2-Q8（该部门＝IT 部门及其团队，作者 2026-11-16 确认；原内部代称已脱敏）"),
])

# 引言加"案例命名说明"
p = BODY + "引言_AI项目没有结束所以管理方式必须先变.md"
t = open(p, encoding="utf-8").read()
old = "> 依据："
if old in t:
    idx = t.find(old)
    note = ("> **★ 案例命名说明**：书中出现的系统与角色名称（如\"营销助手\"\"日报系统\"\"PMO项目管理小助手\"）"
            "均为**泛化命名或占位写法**，不指向任何真实企业、部门、人名、项目代号与系统产品名。\n")
    t = t[:idx] + note + t[idx:]
    open(p, "w", encoding="utf-8").write(t)
    print("  ok: 引言案例命名说明")
else:
    print("  miss: 引言 依据行")

# ---- 合并全书 ----
order = ["引言_AI项目没有结束所以管理方式必须先变.md"]
order += [f"第{i:02d}章_{n}.md" for i, n in [
    (1, "AI项目没有结束"), (2, "三个快与两条轨"), (3, "增益型与门槛型"),
    (4, "业务部门的能力阶梯"), (5, "编排会过时底座不会"), (6, "需求怎么进来"),
    (7, "基建合并场景不合并"), (8, "评价指标也会过期"), (9, "人人皆软件"),
    (10, "统一底座不等于统一界面"), (11, "核心要素与最小要素集"), (12, "面向Agent的说明书"),
    (13, "多层智能体与逐级汇总"), (14, "从制度到关键指标"), (15, "选一个阻力最小的战场"),
    (16, "项目不背培训"), (17, "永续治理"), (18, "失误清单_回归复现与假逾期")]]
order += ["附录A_与既有管理框架的对照.md", "附录B_需求评估表模板.md",
          "附录C_核心要素集与最小要素契约模板.md", "附录D_指标说明书模板.md",
          "附录E_落地自检20条.md", "附录F_术语表.md"]

parts = []
for fn in order:
    p = BODY + fn
    if not os.path.exists(p):
        print("  缺文件:", fn); continue
    body = open(p, encoding="utf-8").read()
    # 去掉文件内的 H1（合并后由脚本统一编号）
    body = re.sub(r"^#\s+.+\n", "", body, count=1, flags=re.M)
    body = body.replace("../图版/", "图版/")
    parts.append((fn, body))

out = []
out.append("# 《大模型时代的项目管理变革》\n")
out.append("> **合订审阅本** ｜ v2026-11-19（第二遍通读校订后）\n")
out.append("> 内部审阅版（署名待定）｜ 正文 25 篇 · 约 9.4 万汉字 · 图示占位 61 处\n")
out.append("> ⚠️ 本稿仍含 **8 条待作者拍板事项**（见文末《待确认与勘误》），以及 **60 张待绘制的图示占位**。\n")
out.append("> ★ **案例命名说明**：书中出现的系统与角色名称（如“营销助手”“日报系统”“PMO项目管理小助手”）均为**泛化命名或占位写法**，不指向任何真实企业、部门、人名、项目代号与系统产品名。\n")
out.append("\n---\n")
out.append("\n## 目录\n")
for i, (fn, _) in enumerate(parts, 1):
    t = open(BODY + fn, encoding="utf-8").read()
    h1 = re.search(r"^#\s+(.+)$", t, re.M).group(1)
    out.append(f"{i}. {h1}")
out.append(f"{len(parts)+1}. 待确认与勘误（Q16~Q23 + 附录 A 原 Q1~Q15）")
out.append("\n---\n")

for i, (fn, body) in enumerate(parts, 1):
    t = open(BODY + fn, encoding="utf-8").read()
    h1 = re.search(r"^#\s+(.+)$", t, re.M).group(1)
    out.append(f"\n\n<!-- ===== {fn} ===== -->\n")
    out.append(f"# {h1}\n")
    out.append(body.strip())
    out.append("\n\n---\n")

qc = BASE + "待确认与勘误_2026-11-19.md"
if os.path.exists(qc):
    out.append("\n# 待确认与勘误（Q16~Q23）\n")
    out.append(open(qc, encoding="utf-8").read())
    out.append("\n---\n")

dst = BASE + "《大模型时代的项目管理变革》_合订审阅本_v2026-11-19.md"
open(dst, "w", encoding="utf-8").write("\n".join(out))
size = os.path.getsize(dst) / 1024
n = len(re.findall(r"[\u4e00-\u9fff]", open(dst, encoding="utf-8").read()))
print(f"生成 {dst}\n  {size:.0f} KB，中文字 {n}")
