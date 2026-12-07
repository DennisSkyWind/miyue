#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整书 v1.0 构建：Markdown → HTML（内嵌图版）→ PDF
用法：python3 .build_final.py
"""
import re, os, glob, html, base64, json

BASE = "miyue/AI落地/项目管理变革/"
BODY = BASE + "正文/"
FIG = BASE + "图版/"
BUILD = BASE + "构建产物/"
os.makedirs(BUILD, exist_ok=True)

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


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def fig_img(num):
    p = FIG + f"fig_{num}.svg"
    if os.path.exists(p):
        return (f'<div class="figwrap"><img src="../图版/fig_{num}.svg" alt="图 {num}">'
                f'<div class="figcap">图 {num}</div></div>')
    return ""


def md_to_html(md):
    lines = md.split("\n")
    out, i = [], 0
    in_ul = False
    while i < len(lines):
        ln = lines[i]
        st = ln.strip()
        # 图示占位
        m = re.match(r"^>\s*📊\s*图\s*([0-9]+-[0-9]+)：(.+)$", st)
        if m:
            num, desc = m.group(1), m.group(2)
            desc = re.sub(r"（后续统一用 HTML/CSS 绘制）", "", desc).strip()
            img = fig_img(num)
            out.append(f'<div class="figure">{img}<div class="figdesc">{inline(desc)}</div></div>')
            i += 1
            continue
        if st.startswith("|"):
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl.append(lines[i].strip()); i += 1
            rows = [r for r in tbl if not re.match(r"^\|[\s:\-|]+\|$", r)]
            if rows:
                cells = [c.strip() for c in rows[0].strip("|").split("|")]
                out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells) + "</tr></thead><tbody>")
                for r in rows[1:]:
                    cs = [c.strip() for c in r.strip("|").split("|")]
                    out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cs) + "</tr>")
                out.append("</tbody></table>")
            continue
        if st.startswith("### "):
            out.append(f"<h4>{inline(st[4:])}</h4>"); i += 1; continue
        if st.startswith("## "):
            out.append(f"<h3>{inline(st[3:])}</h3>"); i += 1; continue
        if st.startswith("# "):
            out.append(f"<h2>{inline(st[2:])}</h2>"); i += 1; continue
        if st.startswith(">"):
            if st.startswith("> ![图"):
                i += 1; continue
            if in_ul:
                out.append("</ul>"); in_ul = False
            out.append(f'<blockquote>{inline(st.lstrip("> "))}</blockquote>'); i += 1; continue
        if re.match(r"^[-*] ", st):
            if not in_ul:
                out.append("<ul>"); in_ul = True
            out.append(f"<li>{inline(st[2:])}</li>"); i += 1; continue
        if in_ul:
            out.append("</ul>"); in_ul = False
        if st in ("---", "***", "___"):
            out.append("<hr>"); i += 1; continue
        if not st:
            i += 1; continue
        out.append(f"<p>{inline(st)}</p>"); i += 1
    if in_ul:
        out.append("</ul>")
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 20mm 18mm 18mm 18mm; }
body { font-family: "PingFang SC","Microsoft YaHei",serif; color:#222; line-height:1.85; font-size:11.2pt; margin:0 auto; max-width:900px; }
h2{font-size:20pt;margin:36px 0 14px;padding-bottom:8px;border-bottom:2px solid #667eea;color:#333;page-break-after:avoid}
h3{font-size:14.5pt;margin:26px 0 10px;color:#3a4a9a;page-break-after:avoid}
h4{font-size:12.5pt;margin:20px 0 8px;color:#4a4a4a;page-break-after:avoid}
p{margin:9px 0;text-align:justify}
ul{margin:8px 0 8px 22px;padding:0} li{margin:4px 0}
blockquote{margin:10px 0;padding:8px 14px;background:#f7f8fc;border-left:4px solid #667eea;color:#444;border-radius:0 5px 5px 0;font-size:10.6pt}
table{border-collapse:collapse;width:100%;margin:12px 0;font-size:9.8pt;page-break-inside:avoid}
th{background:#667eea;color:#fff;padding:7px 9px;text-align:left;font-weight:600;border:1px solid #5a6fd8}
td{padding:6px 9px;border:1px solid #e0e0e0;vertical-align:top}
tr:nth-child(even) td{background:#fafbfd}
hr{border:0;border-top:1px solid #e8e8e8;margin:22px 0}
.figure{page-break-inside:avoid;margin:16px 0;text-align:center}
.figure img{width:100%;max-width:860px;border:1px solid #e8e8e8;border-radius:6px;background:#fff}
.figcap{font-size:9.5pt;color:#888;margin-top:5px}
.figdesc{font-size:9.8pt;color:#666;margin-top:4px;text-align:left}
code{background:#f2f3f7;padding:1px 4px;border-radius:3px;font-size:9.6pt}
.cover{text-align:center;margin:24px 0 30px;page-break-after:always}
.cover img{width:100%;border-radius:8px;border:1px solid #eee}
.toc{page-break-after:always}
.toc a{color:#333;text-decoration:none}
.toc li{margin:3px 0}
.toc .l1{font-weight:700;margin-top:10px;color:#3a4a9a}
.toc .l2{color:#555;margin-left:18px;font-size:10.6pt}
.meta{color:#888;font-size:10pt;margin-bottom:20px}
"""


def build():
    # 目录
    toc = []
    for fn in ORDER:
        p = BODY + fn
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        h1 = re.search(r"^#\s+(.+)$", t, re.M).group(1)
        anchor = "ch" + re.sub(r"\W+", "-", fn)[:-3]
        toc.append(f'<div class="l1"><a href="#{anchor}">{html.escape(h1)}</a></div>')
        for s in re.findall(r"^##\s+(.+)$", t, re.M):
            toc.append(f'<div class="l2">· {html.escape(s)}</div>')

    body = []
    body.append('<div class="cover"><img src="../图版/cover_一张图看懂本书.png" alt="一张图看懂本书"></div>')
    body.append('<div class="cover"><img src="../图版/cover_三快两轨.png" alt="三快两轨"></div>')
    body.append('<h2 style="border:none">《AI 项目管理的变革》</h2>')
    body.append('<div class="meta">v1.0 定稿候选 · 2026-11-19 · 正文 25 篇 · 约 9.6 万汉字 · 图示 63 张</div>')
    body.append('<div class="toc"><h3 style="margin-top:0">目录</h3>' + "".join(toc) + "</div>")

    for fn in ORDER:
        p = BODY + fn
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        anchor = "ch" + re.sub(r"\W+", "-", fn)[:-3]
        body.append(f'<section id="{anchor}">' + md_to_html(t) + "</section>")

    doc = (f'<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
           f'<title>AI 项目管理的变革 v1.0</title><style>{CSS}</style></head><body>'
           + "\n".join(body) + "</body></html>")
    hp = BUILD + "全书_v1.0.html"
    open(hp, "w", encoding="utf-8").write(doc)
    print("HTML:", hp, len(doc) / 1024, "KB")
    return hp


if __name__ == "__main__":
    build()
