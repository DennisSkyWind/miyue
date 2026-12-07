#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并 18 个分章正文 → 完整版 Markdown（作者审阅稿）

与出版版的分工：
- 本稿**保留全部溯源信息**（每节末尾「素材来源」行、行内访谈与素材编号），供作者审阅与批注；
- 出版版（HTML / EPUB / PDF）由 build_book.py 生成，已剔除这些作者工作稿痕迹。
"""
import re, os

ROOT = "/home/ubuntu/miyue/AI落地/新书/AI原生企业应用架构与体系建设"
SRC = os.path.join(ROOT, "正文")
OUT = os.path.join(ROOT, "AI原生企业应用架构与体系建设_完整版.md")

ORDER = [
    ("引言_企业要建的不是一堆AI应用.md", "引言", None),
    ("第01章_起点_AI应用雨后春笋怎么管.md", "第 01 章", "第一编　起点"),
    ("第02章_框架_公司级AI原生应用架构长什么样.md", "第 02 章", "第二编　框架"),
    ("第03章_接入_存量系统怎么接进公司级框架.md", "第 03 章", "第二编　框架"),
    ("第04章_自建_业务部门自建AI原生应用.md", "第 04 章", "第二编　框架"),
    ("第05章_应用_注册发现与复用.md", "第 05 章", "第二编　框架"),
    ("第06章_身份_统一身份权限与上下文穿透.md", "第 06 章", "第二编　框架"),
    ("第07章_统一能力底座.md", "第 07 章", "第二编　框架"),
    ("第08章_数据与知识底座.md", "第 08 章", "第二编　框架"),
    ("第09章_评测_可观测与回滚.md", "第 09 章", "第二编　框架"),
    ("第10章_治理_管理体系.md", "第 10 章", "第三编　体系"),
    ("第11章_分工_人机分工与责任交接面.md", "第 11 章", "第三编　体系"),
    ("第12章_需求_需求体系.md", "第 12 章", "第三编　体系"),
    ("第13章_算账_度量与算账.md", "第 13 章", "第三编　体系"),
    ("第14章_演进_演进路线.md", "第 14 章", "第三编　体系"),
    ("附录_参考架构与准入模板与自检清单.md", "附录", None),
]

HEAD = """# AI原生企业应用架构与体系建设

> **完整版 Markdown（作者审阅稿）· 2026-12-03**
>
> 本文件是《AI原生企业应用架构与体系建设》正文的完整合订版，用于作者审阅与批注。
>
> - **与出版版的关系**：本稿**保留全部溯源信息**（每节末尾的「素材来源」行、行内访谈与素材编号），出版版（HTML / EPUB / PDF）已将这些作者工作稿痕迹剔除。
> - **图示**：正文中的 `📊 图 X-Y` 为图示占位，含图题与图元清单；**84 张图示已建索引**，其中 80 张为 CSS 渲染、4 张待人工绘制，绘制依据见 `图示索引.json`。
> - **配套文件**：`审阅清单_成书版_2026-11-30.md`（审阅入口）、`待核实清单_成书版_2026-11-29.md`、`写作台账.md`。
> - **统计**：18 个文件 · 84 个写作单元 · 79 个小节 · 约 22.4 万字 · 84 张图示 · 86 条金句。
>
> ---

"""


def read_chapter(fn):
    s = open(os.path.join(SRC, fn), encoding='utf-8').read().strip()
    if s.startswith('---'):
        seg = s.split('---', 2)
        s = seg[2].strip() if len(seg) > 2 else s
    return s


def build():
    toc, body = [], []
    for fn, chap, part in ORDER:
        md = read_chapter(fn)
        title = re.search(r'^#\s+(.+)$', md, re.M).group(1).strip()
        toc.append(("- **%s**　%s" % (part, title)) if part else ("- **%s**" % title))
        body.append(md)
    full = (HEAD + "## 目录\n\n" + "\n".join(toc) + "\n\n---\n\n"
            + "\n\n".join(body) + "\n\n---\n\n*—— 全书完 ——*\n")
    open(OUT, 'w', encoding='utf-8').write(full)

    cn = len(re.findall(r'[\u4e00-\u9fff]', full))
    # ★统计口径（2026-12-04 校正）：
    #   小节 = 正文中形如「## N.M 标题」的编号小节标题，去重。
    #     不能用 full.count('^## ')，那会把 18 个章标题与目录项也算进去（虚高 86）。
    #   图示 = 唯一图号「📊 图 X-Y」去重（正文无重复号，等价于计数，但去重更保险）。
    secs = len(set(re.findall(r'^##\s+(\d+\.\d+)\s', full, re.M)))
    figs = len(set(re.findall(r'📊\s*图\s*([0-9]+-[0-9]+)', full)))
    quotes = full.count('**金句**')
    srcs = full.count('**素材来源**')
    pend = full.count('【待核实') + full.count('〔待确认')

    # 完整性核验：源文件每一行都必须出现在合并稿里
    missing = 0
    for fn, _, _ in ORDER:
        for ln in read_chapter(fn).split('\n'):
            ln = ln.strip()
            if len(ln) >= 8 and ln not in full:
                missing += 1

    print("  完整版 MD  %dKB  %d 中文字  %d 小节  %d 图示  %d 金句  %d 素材来源  缺失行 %d  待核实残留 %d"
          % (os.path.getsize(OUT) // 1024, cn, secs, figs, quotes, srcs, missing, pend))
    if missing:
        raise SystemExit("❌ 合并存在缺失行，未通过完整性核验")
    return OUT


if __name__ == '__main__':
    build()
